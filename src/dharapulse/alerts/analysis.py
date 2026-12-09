"""Load processed COGs for one track, run the gate, and write the evidence.

Evidence per alert (docs/alert-logic.md): granule ids, processing stream,
product version, thresholds, code versions and COG paths. The wording is fixed:
a finding about displacement, never a judgement about a structure.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.warp import transform as warp

from dharapulse.alerts.gate import Alert, GateParams, find_alerts, flag_steps
from dharapulse.process.segments import segment_labels
from dharapulse.process.series import PairArrays, SegmentSeries, segment_steps
from dharapulse.provenance import code_version

FINDING = "anomalous displacement detected, needs expert review"
_SCENE = re.compile(
    r"GUNW_\d+_(?P<path>\d+)_[AD]_\d+_\d+_\d+_[A-Z]{2}_(?P<ref>\d{8})T\d+_\d+T?\d*_(?P<sec>\d{8})T"
)
_STREAM = re.compile(r"^NISAR_L2_(?P<stream>[A-Z]{2})_GUNW_")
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
        phase, transform, tags, crs = arrays["unwrappedPhase"]
        shape = phase.shape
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
) -> dict[str, Any]:
    out_alerts = []
    for a in alerts:
        rows = meta[a.first_pair : a.last_pair + 1]
        out_alerts.append(
            {
                "segment": a.segment,
                "along_track_m": [(a.segment - 1) * segment_length_m, a.segment * segment_length_m],
                "sign": a.sign,
                "sign_meaning": "away from the satellite" if a.sign < 0 else "toward the satellite",
                "total_los_cm": round(a.total_cm, 2),
                "finding": FINDING,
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


def analyze(
    root: Path,
    geometry: Path,
    corridor_id: str,
    track: int,
    buffer_m: float,
    segment_length_m: float,
    params: GateParams,
) -> dict[str, Any]:
    pairs, meta, transform, crs, shape = load_pairs(root, track)
    labels = segment_labels(
        line_in_crs(geometry, crs), transform, shape, segment_length_m, buffer_m
    )
    series = segment_steps(pairs, labels)
    alerts = find_alerts(series, params)
    n_flagged = int(np.count_nonzero(flag_steps(series, params)))
    return evidence(corridor_id, track, series, meta, alerts, params, segment_length_m, n_flagged)
