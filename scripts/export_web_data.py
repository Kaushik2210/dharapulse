"""Bundle each analysed corridor's centreline and segment results for the web app.

Usage: python scripts/export_web_data.py  (run after ``dharapulse analyze``)
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "public" / "data"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for result in sorted((ROOT / "data" / "alerts").glob("*.json")):
        doc = json.loads(result.read_text(encoding="utf-8"))
        geo_path = ROOT / "corridors" / f"{result.stem}.geojson"
        geo = json.loads(geo_path.read_text(encoding="utf-8"))
        line = geo["features"][0]["geometry"]["coordinates"]
        bundle = {
            "corridor": doc["corridor"],
            "track": doc["track"],
            "attribution": geo.get("attribution", ""),
            "pair_dates": doc["pair_dates"],
            "thresholds": doc["thresholds"],
            "n_alerts": len(doc["alerts"]),
            "n_flagged_segment_pairs": doc["n_flagged_segment_pairs"],
            "alerts": doc["alerts"],
            "line": [[round(x, 6), round(y, 6)] for x, y in line],
            "segments": doc["segments"],
        }
        target = OUT / f"{result.stem}.json"
        target.write_text(json.dumps(bundle, separators=(",", ":")) + "\n", encoding="utf-8")
        print(
            f"{target.name}: {len(bundle['segments'])} segments, {target.stat().st_size // 1024} kB"
        )


if __name__ == "__main__":
    main()
