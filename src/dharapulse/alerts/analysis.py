"""Load processed COGs for one track, run the gate, and write the evidence.

Evidence per alert (docs/alert-logic.md): granule ids, processing stream,
product version, thresholds, code versions and COG paths. The wording is fixed:
a finding about displacement, never a judgement about a structure.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.warp import transform as warp
from rasterio.windows import Window, from_bounds

from dharapulse.alerts.corroborate import Corroboration, corroborate
from dharapulse.alerts.gate import Alert, GateParams, find_alerts, flag_steps
from dharapulse.process.pair import StableReferenceError
from dharapulse.process.segments import segment_labels
from dharapulse.process.series import (
    LosPair,
    PairArrays,
    SegmentSeries,
    los_segment_steps,
    segment_steps,
)
from dharapulse.provenance import code_version

FINDING = "anomalous displacement detected, needs expert review"
_SCENE = re.compile(
    r"GUNW_\d+_(?P<path>\d+)_[AD]_\d+_\d+_\d+_[A-Z]{2}_(?P<ref>\d{8})T\d+_\d+T?\d*_(?P<sec>\d{8})T"
)
_STREAM = re.compile(r"^NISAR_L2_(?P<stream>[A-Z]{2})_GUNW_")
_S1_DATES = re.compile(r"_(?P<ref>\d{8})T\d{6}_(?P<sec>\d{8})T\d{6}_")
S1_MARGIN_M = 3000.0
LAYERS = ("unwrappedPhase", "ionospherePhaseScreen", "coherenceMagnitude", "connectedComponents")


class AnalysisError(RuntimeError):
    pass


def _path_of(scene: str) -> int | None:
    m = _SCENE.search(scene)
    return int(m.group("path")) if m else None


def _read(path: Path) -> tuple[np.ndarray, Any, dict[str, str], Any]:
    with rasterio.open(path) as src:
        return src.read(1).astype("float64"), src.transform, src.tags(), src.crs


def load_pairs(
    root: Path, track: int
) -> tuple[list[PairArrays], list[dict[str, Any]], Any, Any, tuple[int, int]]:
    scenes = sorted(d for d in root.iterdir() if d.is_dir() and _path_of(d.name) == track)
    if not scenes:
        raise AnalysisError(f"no pairs for track {track} under {root}")
    pairs: list[PairArrays] = []
    meta: list[dict[str, Any]] = []
    transform = crs = None
    shape: tuple[int, int] = (0, 0)
    for d in scenes:
        files = {n: d / f"{d.name}__{n}.tif" for n in LAYERS}
        arrays = {n: _read(f) for n, f in files.items()}
        phase, grid_transform, tags, grid_crs = arrays["unwrappedPhase"]
        if transform is not None and (grid_transform, grid_crs, phase.shape) != (
            transform,
            crs,
            shape,
        ):
            raise AnalysisError(
                f"track {track} holds pairs on different grids (more than one frame?): {d.name}"
            )
        transform, crs, shape = grid_transform, grid_crs, phase.shape
        m = _SCENE.search(d.name)
        assert m is not None
        ref = datetime.strptime(m.group("ref"), "%Y%m%d").date()
        sec = datetime.strptime(m.group("sec"), "%Y%m%d").date()
        pairs.append(
            PairArrays(
                reference=ref,
                secondary=sec,
                phase=phase,
                iono=arrays["ionospherePhaseScreen"][0],
                coherence=arrays["coherenceMagnitude"][0],
                components=arrays["connectedComponents"][0].astype("uint16"),
            )
        )
        stream = _STREAM.match(d.name)
        meta.append(
            {
                "reference": ref,
                "granule_id": d.name,
                "stream": stream.group("stream") if stream else "??",
                "product_version": tags.get("product_version", ""),
                "cog_code_version": tags.get("dharapulse_version", ""),
                "cog_paths": [str(f) for f in files.values()],
            }
        )
    meta.sort(key=lambda r: r["reference"])
    return pairs, meta, transform, crs, shape


def line_in_crs(geojson: Path, crs: Any) -> np.ndarray:
    doc = json.loads(geojson.read_text(encoding="utf-8"))
    coords = doc["features"][0]["geometry"]["coordinates"]
    lon, lat = zip(*coords, strict=True)
    xs, ys = warp("EPSG:4326", crs, list(lon), list(lat))
    return np.column_stack([xs, ys])


def evidence(
    corridor_id: str,
    track: int,
    series: SegmentSeries,
    meta: list[dict[str, Any]],
    alerts: list[Alert],
    params: GateParams,
    segment_length_m: float,
    n_flagged: int,
    corroborations: Sequence[Corroboration] | None = None,
) -> dict[str, Any]:
    out_alerts = []
    for n, a in enumerate(alerts):
        c = corroborations[n] if corroborations is not None else corroborate(a, None, params)
        rows = meta[a.first_pair : a.last_pair + 1]
        out_alerts.append(
            {
                "segment": a.segment,
                "along_track_m": [(a.segment - 1) * segment_length_m, a.segment * segment_length_m],
                "sign": a.sign,
                "sign_meaning": "away from the satellite" if a.sign < 0 else "toward the satellite",
                "total_los_cm": round(a.total_cm, 2),
                "finding": FINDING,
                "sentinel1": {
                    "status": c.status,
                    "pairs": [{"reference": str(r), "secondary": str(s)} for r, s in c.pairs],
                    "steps_cm": list(c.steps_cm),
                },
                "pairs": [{"reference": str(r), "secondary": str(s)} for r, s in a.pair_dates],
                "evidence": {
                    "granule_ids": [r["granule_id"] for r in rows],
                    "stream": rows[0]["stream"],
                    "product_version": rows[0]["product_version"],
                    "cog_code_version": rows[0]["cog_code_version"],
                    "code_version": code_version(),
                    "cog_paths": [p for r in rows for p in r["cog_paths"]],
                },
            }
        )
    segments = []
    for j, seg in enumerate(series.segments):
        steps = series.step_cm[:, j]
        done = not np.isnan(steps).any()
        segments.append(
            {
                "segment": seg,
                "along_track_m": [(seg - 1) * segment_length_m, seg * segment_length_m],
                "step_cm": [None if np.isnan(v) else round(float(v), 3) for v in steps],
                "n_valid": [int(v) for v in series.n_valid[:, j]],
                # None unless every pair has a measurement: a partial sum would mislead.
                "cumulative_cm": round(float(steps.sum()), 3) if done else None,
            }
        )
    return {
        "corridor": corridor_id,
        "track": track,
        "n_pairs": len(meta),
        "n_segments": len(series.segments),
        "n_flagged_segment_pairs": n_flagged,
        "thresholds": asdict(params),
        "pair_dates": [{"reference": str(r), "secondary": str(s)} for r, s in series.pair_dates],
        "segments": segments,
        "alerts": out_alerts,
    }


def load_s1_series(
    root: Path,
    geometry: Path,
    segments: Sequence[int],
    segment_length_m: float,
    buffer_m: float,
) -> tuple[SegmentSeries, list[str]]:
    """Segment steps from HyP3 Sentinel-1 products (``*_los_disp.tif`` in metres).

    Each product is cut to the corridor plus a margin and labelled on its own grid.
    A product with no usable stable ground is skipped, not fatal: Sentinel-1 only
    adds context to alerts the NISAR gate has already raised.
    """
    found = sorted(root.rglob("*_los_disp.tif"))
    loaded: list[tuple[LosPair, Any]] = []
    names: list[str] = []
    for los_path in found:
        stem = los_path.name.removesuffix("_los_disp.tif")
        corr_path = los_path.with_name(f"{stem}_corr.tif")
        dates = _S1_DATES.search(stem)
        if dates is None or not corr_path.exists():
            continue
        with rasterio.open(los_path) as los, rasterio.open(corr_path) as coh:
            line = line_in_crs(geometry, los.crs)
            window = (
                from_bounds(
                    line[:, 0].min() - S1_MARGIN_M,
                    line[:, 1].min() - S1_MARGIN_M,
                    line[:, 0].max() + S1_MARGIN_M,
                    line[:, 1].max() + S1_MARGIN_M,
                    los.transform,
                )
                .round_offsets()
                .round_lengths()
                .intersection(Window(0, 0, los.width, los.height))
            )
            metres = los.read(1, window=window).astype("float64")
            coherence = coh.read(1, window=window).astype("float64")
            transform = los.window_transform(window)
        labels = segment_labels(line, transform, metres.shape, segment_length_m, buffer_m)
        cm = np.where((metres != 0) & np.isfinite(metres), metres * 100.0, np.nan)  # 0 is no data
        pair = LosPair(
            reference=datetime.strptime(dates.group("ref"), "%Y%m%d").date(),
            secondary=datetime.strptime(dates.group("sec"), "%Y%m%d").date(),
            los_cm=cm,
            coherence=coherence,
        )
        loaded.append((pair, labels))
        names.append(stem)
    if not loaded:
        raise AnalysisError(f"no Sentinel-1 products (*_los_disp.tif with *_corr.tif) under {root}")
    usable: list[tuple[LosPair, Any]] = []
    for item in loaded:
        try:
            los_segment_steps([item], segments)
        except StableReferenceError:
            continue
        usable.append(item)
    if not usable:
        raise AnalysisError(f"no Sentinel-1 product under {root} has enough stable ground")
    return los_segment_steps(usable, segments), sorted(names)


def analyze(
    root: Path,
    geometry: Path,
    corridor_id: str,
    track: int,
    buffer_m: float,
    segment_length_m: float,
    params: GateParams,
    s1_dir: Path | None = None,
) -> dict[str, Any]:
    pairs, meta, transform, crs, shape = load_pairs(root, track)
    labels = segment_labels(
        line_in_crs(geometry, crs), transform, shape, segment_length_m, buffer_m
    )
    series = segment_steps(pairs, labels)
    alerts = find_alerts(series, params)
    n_flagged = int(np.count_nonzero(flag_steps(series, params)))
    s1: SegmentSeries | None = None
    products: list[str] = []
    if s1_dir is not None:
        s1, products = load_s1_series(s1_dir, geometry, series.segments, segment_length_m, buffer_m)
    corroborations = [corroborate(a, s1, params) for a in alerts]
    doc = evidence(
        corridor_id,
        track,
        series,
        meta,
        alerts,
        params,
        segment_length_m,
        n_flagged,
        corroborations,
    )
    doc["sentinel1_products"] = products
    return doc
