"""Exploratory: how small a sinking can the gate see, and how often does it cry wolf?

No corridor has a known event with a citable source yet, so this is not a backtest
against real events. It injects a synthetic sinking into the measured per-segment
steps of the real pairs (so the noise is real) and counts detections. The
per-segment uncertainty band is not tested: the saved output has no MAD, so it is
set to zero here.

Usage: uv run python scripts/inject_test.py
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import numpy as np

from dharapulse.alerts.gate import GateParams, find_alerts
from dharapulse.process.series import SegmentSeries

SIZES_CM = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0)
TRIALS = 300
SETTINGS = {
    "placeholder (floor 1.0, z 4)": GateParams(),
    "floor 0.5, z 3": GateParams(abs_floor_cm=0.5, z=3.0),
    "floor 1.5, z 4": GateParams(abs_floor_cm=1.5),
}


def load(corridor: str) -> SegmentSeries:
    doc = json.loads(Path(f"data/alerts/{corridor}.json").read_text(encoding="utf-8"))
    step = np.array([[np.nan if v is None else v for v in s["step_cm"]] for s in doc["segments"]]).T
    n_valid = np.array([s["n_valid"] for s in doc["segments"]]).T
    dates = tuple(
        (date.fromisoformat(d["reference"]), date.fromisoformat(d["secondary"]))
        for d in doc["pair_dates"]
    )
    return SegmentSeries(
        tuple(s["segment"] for s in doc["segments"]),
        dates,
        step,
        np.zeros_like(step),
        n_valid.astype(np.int64),
    )


def run(series: SegmentSeries, size: float, params: GateParams, rng: np.random.Generator) -> bool:
    measured = np.flatnonzero(np.isfinite(series.step_cm).all(axis=0))
    j = int(rng.choice(measured))
    step = series.step_cm.copy()
    step[1:, j] -= size  # sinks in every pair after the first
    hits = find_alerts(replace(series, step_cm=step), params)
    return any(a.segment == series.segments[j] and a.sign == -1 for a in hits)


def main() -> None:
    for corridor in ("bengaluru-metro-purple-line", "konkan-railway-chiplun-ratnagiri"):
        series = load(corridor)
        n_pairs = series.step_cm.shape[0]
        print(f"\n{corridor}: {n_pairs} pairs, {len(series.segments)} segments")
        print(
            f"{'setting':32s} false alerts as measured | detection by injected sinking per pair (cm)"
        )
        print(f"{'':32s}{'':25s}" + "".join(f"{s:>7}" for s in SIZES_CM))
        for name, params in SETTINGS.items():
            rng = np.random.default_rng(0)
            false = len(find_alerts(series, params))
            rates = [
                np.mean([run(series, s, params, rng) for _ in range(TRIALS)]) for s in SIZES_CM
            ]
            print(f"{name:32s}{false:>10d}{'':15s}" + "".join(f"{r:>7.0%}" for r in rates))


if __name__ == "__main__":
    main()
