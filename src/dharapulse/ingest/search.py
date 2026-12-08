"""Find NISAR L2 GUNW granules over an area and date range.

Uses ``asf_search`` with ``dataset=NISAR`` and ``processingLevel="GUNW"``,
both confirmed against asf_search 14.1.1 and a live query on 2026-12-08.
Search needs no Earthdata login; downloading does.
"""

from __future__ import annotations

import re
import warnings
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from dharapulse.ingest.archive import (
    NOMINAL_PAIR_DAYS,
    VALIDATED_ARCHIVE_START,
    clamp_to_validated,
)

#: Four timestamps in a GUNW scene name: reference start/stop, secondary start/stop.
_STAMP = r"(\d{8}T\d{6})"
_TIMES_RE = re.compile(rf"_{_STAMP}_{_STAMP}_{_STAMP}_{_STAMP}_")
_TIME_FMT = "%Y%m%dT%H%M%S"
#: Processing stream after "NISAR_L2_": PR = production, UR = urgent response.
_STREAM_RE = re.compile(r"^NISAR_L2_([A-Z]{2})_GUNW_")
#: Lower is preferred when the same pair exists in several streams.
_STREAM_RANK = {"PR": 0, "UR": 1}

SearchFn = Callable[..., Iterable[Any]]


@dataclass(frozen=True)
class GunwGranule:
    """One NISAR GUNW interferogram (a reference/secondary pair)."""

    scene_name: str
    url: str
    reference_start: datetime
    secondary_start: datetime
    path_number: int | None
    frame_number: int | None
    flight_direction: str | None
    h5_bytes: int | None
    pge_version: str | None
    processing_date: str | None

    @property
    def temporal_baseline_days(self) -> int:
        return (self.secondary_start.date() - self.reference_start.date()).days

    @property
    def is_nominal_pair(self) -> bool:
        return self.temporal_baseline_days == NOMINAL_PAIR_DAYS

    @property
    def product_stream(self) -> str:
        m = _STREAM_RE.match(self.scene_name)
        return m.group(1) if m else "??"

    @property
    def pair_key(self) -> tuple[object, ...]:
        """Identity of the interferometric pair, independent of processing stream."""
        return (*self.track_key, self.reference_start, self.secondary_start)

    @property
    def track_key(self) -> tuple[int | None, int | None, str | None]:
        """Pairs are only comparable within the same path, frame and direction."""
        return (self.path_number, self.frame_number, self.flight_direction)


def parse_pair_times(scene_name: str) -> tuple[datetime, datetime]:
    """Reference and secondary start times encoded in a GUNW scene name."""
    m = _TIMES_RE.search(scene_name)
    if m is None:
        raise ValueError(f"not a GUNW scene name: {scene_name!r}")
    ref_start, _ref_stop, sec_start, _sec_stop = m.groups()
    return datetime.strptime(ref_start, _TIME_FMT), datetime.strptime(sec_start, _TIME_FMT)


def _h5_size(props: Mapping[str, Any]) -> int | None:
    files = props.get("bytes") or {}
    for name, info in files.items():
        if name.endswith(".h5") and "QA_STATS" not in name:
            size = info.get("bytes") if isinstance(info, Mapping) else None
            return int(size) if size is not None else None
    return None


def granule_from_properties(props: Mapping[str, Any]) -> GunwGranule:
    """Build a granule from an asf_search product's ``properties`` dict."""
    name = str(props["sceneName"])
    ref, sec = parse_pair_times(name)
    return GunwGranule(
        scene_name=name,
        url=str(props["url"]),
        reference_start=ref,
        secondary_start=sec,
        path_number=props.get("pathNumber"),
        frame_number=props.get("frameNumber"),
        flight_direction=props.get("flightDirection"),
        h5_bytes=_h5_size(props),
        pge_version=props.get("pgeVersion"),
        processing_date=props.get("processingDate"),
    )


def granules_from_geojson(collection: Mapping[str, Any]) -> list[GunwGranule]:
    """Parse a FeatureCollection as returned by ``ASFSearchResults.geojson()``."""
    return sorted(
        (granule_from_properties(f["properties"]) for f in collection["features"]),
        key=_sort_key,
    )


def _sort_key(g: GunwGranule) -> tuple[object, ...]:
    return (g.track_key[0] or 0, g.track_key[1] or 0, g.reference_start)


def prefer_production(granules: Iterable[GunwGranule]) -> list[GunwGranule]:
    """Keep one granule per pair, preferring the production stream over urgent response."""
    best: dict[tuple[object, ...], GunwGranule] = {}
    for g in granules:
        current = best.get(g.pair_key)
        rank = _STREAM_RANK.get(g.product_stream, 9)
        if current is None or rank < _STREAM_RANK.get(current.product_stream, 9):
            best[g.pair_key] = g
    return sorted(best.values(), key=_sort_key)


def bbox_to_wkt(bbox: tuple[float, float, float, float]) -> str:
    """(min_lon, min_lat, max_lon, max_lat) to a closed WKT polygon."""
    w, s, e, n = bbox
    if not (w < e and s < n):
        raise ValueError(f"bbox must be (min_lon, min_lat, max_lon, max_lat), got {bbox}")
    return f"POLYGON(({w} {s},{e} {s},{e} {n},{w} {n},{w} {s}))"


def search_gunw(
    bbox: tuple[float, float, float, float],
    start: date,
    end: date,
    *,
    max_results: int = 250,
    search_fn: SearchFn | None = None,
) -> list[GunwGranule]:
    """Search ASF for GUNW granules intersecting ``bbox`` between ``start`` and ``end``.

    Dates before the validated archive start are clamped, with a warning, because
    pre-validation products are not science quality.
    """
    start, moved = clamp_to_validated(start)
    if moved:
        warnings.warn(
            f"start moved to {start.isoformat()}: earlier NISAR data is not validated",
            stacklevel=2,
        )
    if end < start:
        return []
    if search_fn is None:
        import asf_search as asf

        search_fn = asf.search
        dataset = asf.DATASET.NISAR
    else:
        dataset = "NISAR"
    results = search_fn(
        dataset=dataset,
        processingLevel="GUNW",
        intersectsWith=bbox_to_wkt(bbox),
        start=start.isoformat(),
        end=end.isoformat(),
        maxResults=max_results,
    )
    granules = [granule_from_properties(r.properties) for r in results]
    # ASF matches on acquisition overlap, so pairs whose reference date predates the
    # validated archive still come back. Drop them rather than mix data quality.
    validated = [g for g in granules if g.reference_start.date() >= VALIDATED_ARCHIVE_START]
    return prefer_production(validated)
