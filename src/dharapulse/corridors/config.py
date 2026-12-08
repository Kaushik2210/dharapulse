"""Load and validate corridor definitions from ``corridors/*.yaml``."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any, Literal

import jsonschema
import yaml

CorridorType = Literal["rail", "metro", "highway", "dam"]

DEFAULT_DIR = Path(__file__).resolve().parents[3] / "corridors"


class CorridorError(ValueError):
    pass


@dataclass(frozen=True)
class KnownEvent:
    date: date
    description: str
    source: str
    location: tuple[float, float] | None = None


@dataclass(frozen=True)
class Corridor:
    id: str
    name: str
    type: CorridorType
    buffer_m: float
    segment_length_m: float
    region_bbox: tuple[float, float, float, float]
    osm_query: str | None = None
    geometry_file: str | None = None
    notes: str = ""
    known_events: tuple[KnownEvent, ...] = field(default_factory=tuple)

    def overpass_body(self) -> str:
        """The OSM query with ``{{bbox}}`` filled in Overpass order (S, W, N, E)."""
        if self.osm_query is None:
            raise CorridorError(f"{self.id} has no osm_query")
        w, s, e, n = self.region_bbox
        return self.osm_query.replace("{{bbox}}", f"{s},{w},{n},{e}")


@cache
def _schema(corridor_dir: Path) -> dict[str, Any]:
    return json.loads((corridor_dir / "_schema.json").read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def _validate(doc: Any, path: Path, corridor_dir: Path) -> None:
    validator = jsonschema.Draft202012Validator(
        _schema(corridor_dir), format_checker=jsonschema.FormatChecker()
    )
    errors = sorted(validator.iter_errors(doc), key=lambda e: list(e.path))
    if errors:
        lines = [f"  {'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in errors]
        raise CorridorError(f"{path.name} is invalid:\n" + "\n".join(lines))
    w, s, e, n = doc["region_bbox"]
    if not (-180 <= w < e <= 180 and -90 <= s < n <= 90):
        raise CorridorError(
            f"{path.name}: region_bbox must be [min_lon, min_lat, max_lon, max_lat]"
        )
    if doc["id"] != path.stem:
        raise CorridorError(f"{path.name}: id {doc['id']!r} must match the file name")


def load_corridor_file(path: Path, corridor_dir: Path | None = None) -> Corridor:
    corridor_dir = corridor_dir or path.parent
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    if isinstance(doc, dict):
        # YAML turns bare dates into date objects; the schema expects strings.
        for ev in doc.get("known_events") or []:
            if isinstance(ev.get("date"), date):
                ev["date"] = ev["date"].isoformat()
    _validate(doc, path, corridor_dir)
    events = tuple(
        KnownEvent(
            date=date.fromisoformat(ev["date"]),
            description=ev["description"],
            source=ev["source"],
            location=tuple(ev["location"]) if "location" in ev else None,
        )
        for ev in doc.get("known_events", [])
    )
    return Corridor(
        id=doc["id"],
        name=doc["name"],
        type=doc["type"],
        buffer_m=float(doc["buffer_m"]),
        segment_length_m=float(doc["segment_length_m"]),
        region_bbox=tuple(doc["region_bbox"]),
        osm_query=doc.get("osm_query"),
        geometry_file=doc.get("geometry_file"),
        notes=doc.get("notes", "").strip(),
        known_events=events,
    )


def load_corridor(corridor_id: str, corridor_dir: Path = DEFAULT_DIR) -> Corridor:
    path = corridor_dir / f"{corridor_id}.yaml"
    if not path.is_file():
        known = ", ".join(list_corridors(corridor_dir)) or "none"
        raise CorridorError(f"unknown corridor {corridor_id!r} (known: {known})")
    return load_corridor_file(path, corridor_dir)


def list_corridors(corridor_dir: Path = DEFAULT_DIR) -> list[str]:
    return sorted(p.stem for p in corridor_dir.glob("*.yaml") if not p.stem.startswith("_"))
