"""Write per-segment Sentinel-1 steps to the web app, for the side-by-side view.

Usage: python scripts/export_compare.py <corridor id> <HyP3 product folder>
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from dharapulse.alerts.analysis import load_s1_series
from dharapulse.corridors.config import load_corridor

ROOT = Path(__file__).resolve().parents[1]


def main(corridor_id: str, products_dir: str) -> None:
    corridor = load_corridor(corridor_id)
    nisar = json.loads((ROOT / "data" / "alerts" / f"{corridor_id}.json").read_text("utf-8"))
    segments = [s["segment"] for s in nisar["segments"]]
    series, products = load_s1_series(
        Path(products_dir),
        ROOT / "corridors" / f"{corridor_id}.geojson",
        segments,
        corridor.segment_length_m,
        corridor.buffer_m,
    )
    if len(series.pair_dates) != 1:
        raise SystemExit("expected exactly one Sentinel-1 pair")
    reference, secondary = series.pair_dates[0]
    doc = {
        "reference": reference.isoformat(),
        "secondary": secondary.isoformat(),
        "segments": segments,
        "steps_cm": [None if math.isnan(v) else round(float(v), 2) for v in series.step_cm[0]],
        "product": products[0],
    }
    target = ROOT / "web" / "public" / "data" / f"compare-{corridor_id}.json"
    target.write_text(json.dumps(doc, separators=(",", ":")) + "\n", encoding="utf-8")
    measured = sum(v is not None for v in doc["steps_cm"])
    print(f"{target.name}: {reference} to {secondary}, {measured} of {len(segments)} segments")


if __name__ == "__main__":
    main(*sys.argv[1:])
