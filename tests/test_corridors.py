from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from dharapulse.corridors.config import CorridorError, list_corridors, load_corridor

from .conftest import REPO

CORRIDORS = REPO / "corridors"


@pytest.mark.parametrize("corridor_id", list_corridors(CORRIDORS))
def test_every_committed_corridor_is_valid(corridor_id: str) -> None:
    c = load_corridor(corridor_id, CORRIDORS)
    assert c.id == corridor_id


def test_purple_line_overpass_body_uses_south_west_north_east() -> None:
    c = load_corridor("bengaluru-metro-purple-line", CORRIDORS)
    assert c.type == "metro"
    assert "(12.88,77.45,13.02,77.78)" in c.overpass_body()


def _scratch(tmp_path: Path, name: str, body: str) -> Path:
    shutil.copy(CORRIDORS / "_schema.json", tmp_path / "_schema.json")
    (tmp_path / f"{name}.yaml").write_text(body, encoding="utf-8")
    return tmp_path


def test_buffer_below_one_pixel_is_rejected(tmp_path: Path) -> None:
    d = _scratch(
        tmp_path,
        "tiny",
        "id: tiny\nname: Tiny line\ntype: rail\nosm_query: way[railway=rail];\n"
        "buffer_m: 10\nsegment_length_m: 500\nregion_bbox: [77, 12, 78, 13]\n",
    )
    with pytest.raises(CorridorError, match="buffer_m"):
        load_corridor("tiny", d)


def test_id_must_match_file_name(tmp_path: Path) -> None:
    d = _scratch(
        tmp_path,
        "a-b",
        "id: other\nname: Mismatch\ntype: dam\nosm_query: way[waterway=dam];\n"
        "buffer_m: 200\nsegment_length_m: 500\nregion_bbox: [77, 12, 78, 13]\n",
    )
    with pytest.raises(CorridorError, match="must match"):
        load_corridor("a-b", d)


def test_unknown_corridor_lists_known_ones() -> None:
    with pytest.raises(CorridorError, match="bengaluru-metro-purple-line"):
        load_corridor("nope", CORRIDORS)
