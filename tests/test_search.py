from __future__ import annotations

from datetime import date, datetime
from typing import Any

import pytest

from dharapulse.ingest.search import (
    bbox_to_wkt,
    granules_from_geojson,
    parse_pair_times,
    search_gunw,
)

NAME = (
    "NISAR_L2_PR_GUNW_036_077_D_082_037_4000_SH_20261122T131920_20261122T131955_"
    "20261204T131921_20261204T131955_P05036_N_F_J_001"
)
BLR = (77.45, 12.85, 77.75, 13.10)


def test_parse_pair_times_reads_reference_and_secondary_start() -> None:
    ref, sec = parse_pair_times(NAME)
    assert ref == datetime(2026, 11, 22, 13, 19, 20)
    assert sec == datetime(2026, 12, 4, 13, 19, 21)


def test_parse_pair_times_rejects_other_products() -> None:
    with pytest.raises(ValueError):
        parse_pair_times("S1A_IW_SLC__1SDV_20261122T000000")


def test_bbox_to_wkt_closes_ring_and_checks_order() -> None:
    assert bbox_to_wkt((1, 2, 3, 4)) == "POLYGON((1 2,3 2,3 4,1 4,1 2))"
    with pytest.raises(ValueError):
        bbox_to_wkt((3, 2, 1, 4))


def test_recorded_response_parses_into_twelve_day_pairs(asf_geojson: dict[str, Any]) -> None:
    granules = granules_from_geojson(asf_geojson)
    assert len(granules) == 6
    assert all(g.is_nominal_pair for g in granules)
    assert all(g.url.endswith(".h5") for g in granules)
    assert all((g.h5_bytes or 0) > 1_000_000_000 for g in granules)


def test_search_clamps_to_validated_archive(recorded_search: Any) -> None:
    with pytest.warns(UserWarning, match="not validated"):
        search_gunw(BLR, date(2026, 9, 1), date(2026, 12, 8), search_fn=recorded_search)
    assert recorded_search.calls[0]["start"] == "2026-10-21"
    assert recorded_search.calls[0]["processingLevel"] == "GUNW"


def test_search_returns_nothing_for_window_before_archive(recorded_search: Any) -> None:
    with pytest.warns(UserWarning):
        assert search_gunw(BLR, date(2026, 8, 1), date(2026, 9, 1), search_fn=recorded_search) == []
    assert recorded_search.calls == []


@pytest.mark.network
def test_live_asf_search_finds_bengaluru_pairs() -> None:
    granules = search_gunw(BLR, date(2026, 11, 1), date(2026, 12, 8), max_results=3)
    assert granules, "expected at least one GUNW over Bengaluru since Nov 2026"


def _props(name: str) -> dict[str, Any]:
    return {"sceneName": name, "url": f"https://x/{name}.h5", "pathNumber": 77, "frameNumber": 82}


PR = NAME
UR = NAME.replace("_L2_PR_", "_L2_UR_")
EARLY = NAME.replace(
    "20261122T131920_20261122T131955_20261204T131921",
    "20261013T131920_20261013T131955_20261025T131921",
)


def test_production_copy_wins_over_urgent_response(recorded_search: Any) -> None:
    def fake(**_: Any) -> list[Any]:
        from types import SimpleNamespace

        return [SimpleNamespace(properties=_props(UR)), SimpleNamespace(properties=_props(PR))]

    (only,) = search_gunw(BLR, date(2026, 11, 1), date(2026, 12, 8), search_fn=fake)
    assert only.scene_name == PR
    assert only.product_stream == "PR"


def test_pairs_referenced_before_validated_archive_are_dropped() -> None:
    def fake(**_: Any) -> list[Any]:
        from types import SimpleNamespace

        return [SimpleNamespace(properties=_props(EARLY)), SimpleNamespace(properties=_props(PR))]

    granules = search_gunw(BLR, date(2026, 10, 21), date(2026, 12, 8), search_fn=fake)
    assert [g.scene_name for g in granules] == [PR]
