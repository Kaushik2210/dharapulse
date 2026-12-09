"""Corridor centrelines from OpenStreetMap route relations (Overpass ``out geom``).

A route relation lists its ways in travel order, but each way may be stored in
either direction. ``route_line`` flips ways as needed and joins them into one
lon/lat polyline; any break larger than ``max_gap_m`` is an error rather than a
silent jump across the city.
"""

from __future__ import annotations

import itertools
import json
import math
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from typing import Any

OSM_ATTRIBUTION = (
    "© OpenStreetMap contributors, available under the ODbL (openstreetmap.org/copyright)"
)
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
USER_AGENT = "dharapulse (github.com/Kaushik2210/dharapulse)"

LonLat = tuple[float, float]
PostFn = Callable[[str, str], bytes]


class RouteGeometryError(ValueError):
    """The OSM data does not describe one continuous route."""


def _metres(a: LonLat, b: LonLat) -> float:
    lat = math.radians((a[1] + b[1]) / 2)
    dx = math.radians(b[0] - a[0]) * math.cos(lat)
    dy = math.radians(b[1] - a[1])
    return 6_371_008.8 * math.hypot(dx, dy)


def pick_route(doc: Mapping[str, Any]) -> Mapping[str, Any]:
    """The route relation to use. Each direction is its own relation; take the lowest id."""
    rels = [e for e in doc.get("elements", []) if e.get("type") == "relation"]
    if not rels:
        raise RouteGeometryError("Overpass returned no route relation")
    return min(rels, key=lambda e: int(e["id"]))


def _ways(rel: Mapping[str, Any]) -> list[list[LonLat]]:
    return [
        [(float(p["lon"]), float(p["lat"])) for p in m["geometry"]]
        for m in rel.get("members", [])
        if m.get("type") == "way" and m.get("role", "") in ("", "route") and m.get("geometry")
    ]


def route_line(rel: Mapping[str, Any], max_gap_m: float = 50.0) -> list[LonLat]:
    ways = _ways(rel)
    if not ways:
        raise RouteGeometryError("route relation has no way geometry")
    if len(ways) > 1:
        nxt = ways[1]
        head, tail = ways[0][0], ways[0][-1]
        if min(_metres(head, nxt[0]), _metres(head, nxt[-1])) < min(
            _metres(tail, nxt[0]), _metres(tail, nxt[-1])
        ):
            ways[0] = ways[0][::-1]
    line = list(ways[0])
    for i, way in enumerate(ways[1:], start=1):
        end = line[-1]
        if _metres(end, way[-1]) < _metres(end, way[0]):
            way = way[::-1]
        gap = _metres(end, way[0])
        if gap > max_gap_m:
            raise RouteGeometryError(f"gap of {gap:.0f} m before way {i} of the route")
        line.extend(way[1:] if gap == 0 else way)
    return line


def route_stops(rel: Mapping[str, Any]) -> list[tuple[str, float, float]]:
    return [
        (str(m.get("tags", {}).get("name", "")), float(m["lon"]), float(m["lat"]))
        for m in rel.get("members", [])
        if m.get("type") == "node" and str(m.get("role", "")).startswith("stop") and "lon" in m
    ]


def _key(p: LonLat) -> tuple[float, float]:
    return (round(p[0], 6), round(p[1], 6))  # OSM ways share nodes, so ends match exactly


def line_from_ways(doc: Mapping[str, Any]) -> list[LonLat]:
    """One line from loose, unordered ways (a long railway). Branches and breaks are errors."""
    ways = [
        [(float(p["lon"]), float(p["lat"])) for p in e["geometry"]]
        for e in doc.get("elements", [])
        if e.get("type") == "way" and len(e.get("geometry") or []) >= 2
    ]
    if not ways:
        raise RouteGeometryError("Overpass returned no ways")
    at: dict[tuple[float, float], list[int]] = {}
    for i, w in enumerate(ways):
        for end in (w[0], w[-1]):
            at.setdefault(_key(end), []).append(i)
    fork = next((k for k, v in at.items() if len(v) > 2), None)
    if fork is not None:
        raise RouteGeometryError(f"branch at {fork[0]:.5f}, {fork[1]:.5f}: more than two ways meet")
    starts = [k for k, v in at.items() if len(v) == 1]
    if not starts:
        raise RouteGeometryError("the ways form a closed loop")
    cur = starts[0]
    used: set[int] = set()
    line: list[LonLat] = []
    nxt: int | None = at[cur][0]
    while nxt is not None and nxt not in used:
        used.add(nxt)
        w = ways[nxt]
        if _key(w[0]) != cur:
            w = w[::-1]
        line.extend(w if not line else w[1:])
        cur = _key(w[-1])
        nxt = next((j for j in at[cur] if j not in used), None)
    if len(used) != len(ways):
        raise RouteGeometryError(f"disconnected: reached {len(used)} of {len(ways)} ways")
    return line


def line_to_geojson(
    line: Sequence[LonLat], corridor_id: str, props: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    return {
        "type": "FeatureCollection",
        "attribution": OSM_ATTRIBUTION,
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": [list(p) for p in line]},
                "properties": {"corridor": corridor_id, **(props or {})},
            }
        ],
    }


def to_geojson(rel: Mapping[str, Any], corridor_id: str) -> dict[str, Any]:
    tags = rel.get("tags", {})
    gj = line_to_geojson(
        route_line(rel),
        corridor_id,
        {"osm_relation": int(rel["id"]), "from": tags.get("from"), "to": tags.get("to")},
    )
    gj["features"] += [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {"stop": name},
        }
        for name, lon, lat in route_stops(rel)
    ]
    return gj


def _post(url: str, body: str) -> bytes:
    data = urllib.parse.urlencode({"data": body}).encode()
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp:
        payload: bytes = resp.read()
    return payload


def query_overpass(body: str, url: str = OVERPASS_URL, post_fn: PostFn | None = None) -> Any:
    query = f"[out:json][timeout:90];\n{body.strip()}\nout geom;"
    return json.loads((post_fn or _post)(url, query).decode("utf-8"))


def line_length_m(line: Sequence[LonLat]) -> float:
    return sum(_metres(a, b) for a, b in itertools.pairwise(line))
