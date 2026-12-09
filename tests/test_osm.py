from __future__ import annotations

from typing import Any

import pytest

from dharapulse.corridors.osm import (
    OSM_ATTRIBUTION,
    RouteGeometryError,
    line_from_ways,
    line_to_geojson,
    pick_route,
    route_line,
    route_stops,
    to_geojson,
)


def _way(*pts: tuple[float, float]) -> dict[str, Any]:
    return {"type": "way", "role": "", "geometry": [{"lon": x, "lat": y} for x, y in pts]}


def _stop(name: str, lon: float, lat: float) -> dict[str, Any]:
    return {"type": "node", "role": "stop", "lon": lon, "lat": lat, "tags": {"name": name}}


def _relation(rid: int, members: list[dict[str, Any]]) -> dict[str, Any]:
    return {"type": "relation", "id": rid, "tags": {"ref": "Purple"}, "members": members}


def test_ways_are_chained_and_flipped_into_one_line() -> None:
    rel = _relation(
        1,
        [
            _way((77.00, 12.90), (77.01, 12.90)),
            _way((77.02, 12.90), (77.01, 12.90)),  # stored backwards
            _way((77.02, 12.90), (77.03, 12.91)),
        ],
    )
    assert route_line(rel) == [(77.00, 12.90), (77.01, 12.90), (77.02, 12.90), (77.03, 12.91)]


def test_first_way_is_flipped_when_it_points_away_from_the_second() -> None:
    rel = _relation(1, [_way((77.01, 12.90), (77.00, 12.90)), _way((77.00, 12.90), (77.00, 12.91))])
    assert route_line(rel)[0] == (77.01, 12.90)


def test_a_gap_between_ways_is_an_error() -> None:
    rel = _relation(1, [_way((77.00, 12.90), (77.01, 12.90)), _way((77.05, 12.90), (77.06, 12.90))])
    with pytest.raises(RouteGeometryError, match="gap"):
        route_line(rel)


def test_stops_keep_relation_order_and_names() -> None:
    rel = _relation(
        1, [_stop("A", 77.0, 12.9), _way((77.0, 12.9), (77.1, 12.9)), _stop("B", 77.1, 12.9)]
    )
    assert route_stops(rel) == [("A", 77.0, 12.9), ("B", 77.1, 12.9)]


def test_pick_route_takes_the_lowest_id_direction() -> None:
    doc = {"elements": [_relation(9, []), _relation(3, []), {"type": "way", "id": 1}]}
    assert pick_route(doc)["id"] == 3


def test_pick_route_without_relation_is_an_error() -> None:
    with pytest.raises(RouteGeometryError, match="no route relation"):
        pick_route({"elements": []})


def test_geojson_carries_line_stops_and_odbl_attribution() -> None:
    rel = _relation(42, [_stop("A", 77.0, 12.9), _way((77.0, 12.9), (77.1, 12.9))])
    gj = to_geojson(rel, "test-corridor")
    kinds = [f["geometry"]["type"] for f in gj["features"]]
    assert kinds == ["LineString", "Point"]
    assert gj["features"][0]["properties"]["osm_relation"] == 42
    assert gj["attribution"] == OSM_ATTRIBUTION
    assert "OpenStreetMap" in OSM_ATTRIBUTION and "ODbL" in OSM_ATTRIBUTION


def _w(*pts: tuple[float, float]) -> dict[str, Any]:
    return {"type": "way", "geometry": [{"lon": x, "lat": y} for x, y in pts]}


def test_unordered_ways_are_walked_end_to_end() -> None:
    doc = {
        "elements": [
            _w((77.02, 12.90), (77.03, 12.91)),
            _w((77.01, 12.90), (77.00, 12.90)),  # backwards
            _w((77.01, 12.90), (77.02, 12.90)),
        ]
    }
    line = line_from_ways(doc)
    assert line in (
        [(77.00, 12.90), (77.01, 12.90), (77.02, 12.90), (77.03, 12.91)],
        [(77.03, 12.91), (77.02, 12.90), (77.01, 12.90), (77.00, 12.90)],
    )


def test_a_branch_is_an_error_not_a_guess() -> None:
    doc = {
        "elements": [
            _w((77.00, 12.90), (77.01, 12.90)),
            _w((77.01, 12.90), (77.02, 12.90)),
            _w((77.01, 12.90), (77.01, 12.91)),
        ]
    }
    with pytest.raises(RouteGeometryError, match="branch"):
        line_from_ways(doc)


def test_two_separate_pieces_are_an_error() -> None:
    doc = {"elements": [_w((77.00, 12.90), (77.01, 12.90)), _w((77.20, 12.90), (77.21, 12.90))]}
    with pytest.raises(RouteGeometryError, match="disconnected"):
        line_from_ways(doc)


def test_geojson_from_a_plain_line_keeps_attribution() -> None:
    gj = line_to_geojson([(77.0, 12.9), (77.1, 12.9)], "konkan-x", {"osm_relation": 337228})
    assert gj["attribution"] == OSM_ATTRIBUTION
    assert gj["features"][0]["properties"]["corridor"] == "konkan-x"
