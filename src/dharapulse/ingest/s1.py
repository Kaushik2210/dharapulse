"""Sentinel-1 scenes for the C-band baseline, matched to NISAR pair dates.

The baseline is only useful as a comparison if it covers the same 12 days as
the NISAR pair it sits next to. Sentinel-1 never flies on the same day, so
each NISAR date gets the nearest Sentinel-1 acquisition on one track (same
relative orbit, direction and frame) within a tolerance. Tracks are never
mixed: an interferogram needs both scenes from the same geometry.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

SearchFn = Callable[..., Iterable[Any]]


@dataclass(frozen=True)
class S1Scene:
    granule: str
    start: datetime
    path: int
    flight_direction: str
    frame: int

    @property
    def track(self) -> tuple[int, str, int]:
        return (self.path, self.flight_direction, self.frame)


@dataclass(frozen=True)
class S1Pair:
    reference: S1Scene
    secondary: S1Scene
    nisar_reference: date
    nisar_secondary: date

    @property
    def path(self) -> int:
        return self.reference.path

    @property
    def max_offset_days(self) -> int:
        return max(
            abs((self.reference.start.date() - self.nisar_reference).days),
            abs((self.secondary.start.date() - self.nisar_secondary).days),
        )


def scene_from_properties(props: Mapping[str, Any]) -> S1Scene:
    start = datetime.fromisoformat(str(props["startTime"]).replace("Z", "+00:00"))
    return S1Scene(
        granule=str(props["sceneName"]),
        start=start.replace(tzinfo=None),
        path=int(props["pathNumber"]),
        flight_direction=str(props["flightDirection"]).upper(),
        frame=int(props["frameNumber"]),
    )


def _nearest(scenes: Sequence[S1Scene], target: date, tol: int) -> S1Scene | None:
    best: S1Scene | None = None
    best_gap = tol + 1
    for s in scenes:
        gap = abs((s.start.date() - target).days)
        if gap < best_gap:
            best, best_gap = s, gap
    return best


def match_pairs(
    nisar_pairs: Iterable[tuple[date, date]],
    scenes: Iterable[S1Scene],
    max_offset_days: int = 3,
) -> list[S1Pair]:
    # ASF can list the same acquisition twice (reprocessed products). Keep one
    # per track and day: the highest product id, which is the newer one.
    per_day: dict[tuple[tuple[int, str, int], date], S1Scene] = {}
    for s in scenes:
        day_key = (s.track, s.start.date())
        if day_key not in per_day or s.granule > per_day[day_key].granule:
            per_day[day_key] = s
    by_track: dict[tuple[int, str, int], list[S1Scene]] = defaultdict(list)
    for s in per_day.values():
        by_track[s.track].append(s)

    # Several NISAR pairs can land on the same Sentinel-1 pair; keep the
    # closest one so a job is never requested twice.
    best: dict[tuple[str, str], S1Pair] = {}
    for ref_day, sec_day in nisar_pairs:
        for track in sorted(by_track):
            group = by_track[track]
            ref = _nearest(group, ref_day, max_offset_days)
            sec = _nearest(group, sec_day, max_offset_days)
            if ref is None or sec is None or ref.start >= sec.start:
                continue
            pair = S1Pair(ref, sec, ref_day, sec_day)
            pair_key = (ref.granule, sec.granule)
            if pair_key not in best or pair.max_offset_days < best[pair_key].max_offset_days:
                best[pair_key] = pair
    return sorted(best.values(), key=lambda p: (p.reference.start, p.path))


def search_s1_slc(
    wkt: str,
    start: date,
    end: date,
    search_fn: SearchFn | None = None,
    max_results: int = 500,
) -> list[S1Scene]:
    """IW SLC scenes over an area. Needs network, no login."""
    if search_fn is None:
        import asf_search as asf

        search_fn = asf.search
    results = search_fn(
        platform=["SENTINEL-1"],
        processingLevel="SLC",
        beamMode="IW",
        intersectsWith=wkt,
        start=start.isoformat(),
        end=end.isoformat(),
        maxResults=max_results,
    )
    return [scene_from_properties(r.properties) for r in results]
