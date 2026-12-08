"""Re-record the asf_search fixture used by the tests.

    uv run python scripts/record_asf_fixture.py

Writes tests/fixtures/asf_nisar_gunw_bengaluru.geojson from a live query.
Search needs no login. Re-record only when ASF changes its response shape,
and say so in the commit message.
"""

from __future__ import annotations

import json
from pathlib import Path

import asf_search as asf

from dharapulse.ingest.search import bbox_to_wkt

BBOX = (77.45, 12.85, 77.75, 13.10)
OUT = (
    Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "asf_nisar_gunw_bengaluru.geojson"
)


def main() -> None:
    results = asf.search(
        dataset=asf.DATASET.NISAR,
        processingLevel="GUNW",
        intersectsWith=bbox_to_wkt(BBOX),
        start="2026-10-21",
        end="2026-12-08",
        maxResults=6,
    )
    OUT.write_text(json.dumps(results.geojson(), indent=1), encoding="utf-8")
    print(f"wrote {len(results)} features to {OUT}")


if __name__ == "__main__":
    main()
