"""Read-only HTTP API over corridors, their geometry and their alerts."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException

from dharapulse.alerts.analysis import FINDING
from dharapulse.corridors.config import (
    DEFAULT_DIR,
    Corridor,
    CorridorError,
    list_corridors,
    load_corridor,
)


def create_app(corridor_dir: Path = DEFAULT_DIR, data_dir: Path | None = None) -> FastAPI:
    data = data_dir or Path(os.environ.get("DHARAPULSE_DATA_DIR", "data"))
    app = FastAPI(title="DharaPulse", version="0.1.0")

    def corridor(corridor_id: str) -> Corridor:
        # Only ids that exist as committed corridor files are accepted, so an id
        # can never be used to reach another path.
        if corridor_id not in list_corridors(corridor_dir):
            raise HTTPException(status_code=404, detail="unknown corridor")
        try:
            return load_corridor(corridor_id, corridor_dir)
        except CorridorError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/corridors")
    def corridors() -> list[dict[str, Any]]:
        out = []
        for cid in list_corridors(corridor_dir):
            c = load_corridor(cid, corridor_dir)
            out.append(
                {
                    "id": c.id,
                    "name": c.name,
                    "type": c.type,
                    "buffer_m": c.buffer_m,
                    "segment_length_m": c.segment_length_m,
                    "region_bbox": list(c.region_bbox),
                }
            )
        return out

    @app.get("/corridors/{corridor_id}")
    def corridor_detail(corridor_id: str) -> dict[str, Any]:
        c = corridor(corridor_id)
        return {
            "id": c.id,
            "name": c.name,
            "type": c.type,
            "buffer_m": c.buffer_m,
            "segment_length_m": c.segment_length_m,
            "region_bbox": list(c.region_bbox),
            "notes": c.notes,
            "known_events": [
                {"date": e.date.isoformat(), "description": e.description, "source": e.source}
                for e in c.known_events
            ],
        }

    @app.get("/corridors/{corridor_id}/geometry")
    def geometry(corridor_id: str) -> Any:
        c = corridor(corridor_id)
        path = corridor_dir / f"{c.id}.geojson"
        if not path.is_file():
            raise HTTPException(status_code=404, detail="no geometry committed yet")
        return json.loads(path.read_text(encoding="utf-8"))

    @app.get("/corridors/{corridor_id}/alerts")
    def alerts(corridor_id: str) -> dict[str, Any]:
        c = corridor(corridor_id)
        path = data / "alerts" / f"{c.id}.json"
        if not path.is_file():
            return {"corridor": c.id, "analysed": False, "alerts": [], "finding": FINDING}
        doc: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return {**doc, "analysed": True, "finding": FINDING}

    return app
