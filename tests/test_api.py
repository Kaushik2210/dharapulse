from __future__ import annotations

import json
from pathlib import Path

import pytest

from dharapulse.api.app import create_app
from dharapulse.corridors.config import DEFAULT_DIR
from tests.asgi import get


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    (tmp_path / "alerts").mkdir()
    return tmp_path


@pytest.fixture
def app(data_dir: Path):  # type: ignore[no-untyped-def]
    return create_app(corridor_dir=DEFAULT_DIR, data_dir=data_dir)


def test_health(app) -> None:  # type: ignore[no-untyped-def]
    assert get(app, "/health") == (200, {"status": "ok"})


def test_lists_committed_corridors(app) -> None:  # type: ignore[no-untyped-def]
    status, body = get(app, "/corridors")
    assert status == 200
    ids = {c["id"] for c in body}
    assert {"bengaluru-metro-purple-line", "konkan-railway-chiplun-ratnagiri"} <= ids
    assert all({"id", "name", "type", "buffer_m", "segment_length_m"} <= c.keys() for c in body)


def test_unknown_corridor_is_404(app) -> None:  # type: ignore[no-untyped-def]
    assert get(app, "/corridors/nope")[0] == 404
    assert get(app, "/corridors/nope/alerts")[0] == 404


def test_corridor_id_cannot_escape_the_data_dir(app) -> None:  # type: ignore[no-untyped-def]
    assert get(app, "/corridors/..%2F..%2Fpyproject/alerts")[0] == 404


def test_geometry_is_served_with_attribution(app) -> None:  # type: ignore[no-untyped-def]
    status, body = get(app, "/corridors/bengaluru-metro-purple-line/geometry")
    assert status == 200
    assert body["type"] == "FeatureCollection"
    assert "OpenStreetMap" in body["attribution"]


def test_alerts_before_any_analysis_says_not_analysed(app) -> None:  # type: ignore[no-untyped-def]
    status, body = get(app, "/corridors/bengaluru-metro-purple-line/alerts")
    assert status == 200
    assert body["analysed"] is False
    assert body["alerts"] == []


def test_alerts_after_analysis_carry_the_cautious_wording(app, data_dir: Path) -> None:  # type: ignore[no-untyped-def]
    doc = {"corridor": "bengaluru-metro-purple-line", "track": 77, "n_pairs": 3, "alerts": []}
    (data_dir / "alerts" / "bengaluru-metro-purple-line.json").write_text(
        json.dumps(doc), encoding="utf-8"
    )
    status, body = get(app, "/corridors/bengaluru-metro-purple-line/alerts")
    assert status == 200
    assert body["analysed"] is True
    assert body["n_pairs"] == 3
    assert "needs expert review" in body["finding"]
    text = json.dumps(body).lower()
    assert "unsafe" not in text
    assert "ground failure" not in text
