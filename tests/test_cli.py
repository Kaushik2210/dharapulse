from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

from dharapulse.cli import run
from dharapulse.ingest.auth import CredentialsMissing, EnvOrNetrcCredentials, require_credentials

ARGS = ["--corridor", "bengaluru-metro-purple-line", "--start", "2026-10-21", "--end", "2026-12-08"]


def test_search_prints_pairs(recorded_search: Any, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["search", *ARGS], search_fn=recorded_search) == 0
    out = capsys.readouterr().out
    assert out.startswith("6 GUNW pair(s) over Bengaluru")
    assert "NISAR_L2_PR_GUNW_" in out


def test_search_json_is_parseable(recorded_search: Any, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["search", *ARGS, "--json"], search_fn=recorded_search) == 0
    rows = json.loads(capsys.readouterr().out)
    assert {"scene_name", "url", "reference_start"} <= set(rows[0])


def test_fetch_dry_run_reports_size_without_credentials(
    recorded_search: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(["fetch", *ARGS, "--dry-run", "--limit", "2"], search_fn=recorded_search) == 0
    assert "2 granule(s); full HDF5 size" in capsys.readouterr().out


def test_fetch_track_keeps_only_that_path(
    recorded_search: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["fetch", *ARGS, "--dry-run", "--limit", "9", "--track", "77"]
    assert run(argv, search_fn=recorded_search) == 0
    rows = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("  ")]
    assert rows
    assert all(" path 77 " in ln for ln in rows)


def test_unknown_corridor_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["search", "--corridor", "nope"]) == 2
    assert "unknown corridor" in capsys.readouterr().err


def test_credentials_found_in_order(tmp_path: Path) -> None:
    assert EnvOrNetrcCredentials({"EARTHDATA_TOKEN": "x"}, tmp_path).find().kind == "token"  # type: ignore[union-attr]
    env = {"EARTHDATA_USERNAME": "u", "EARTHDATA_PASSWORD": "p"}
    assert EnvOrNetrcCredentials(env, tmp_path).find().kind == "env"  # type: ignore[union-attr]
    (tmp_path / ".netrc").write_text("machine urs.earthdata.nasa.gov login u password p\n")
    assert EnvOrNetrcCredentials({}, tmp_path).find().kind == "netrc"  # type: ignore[union-attr]


def test_missing_credentials_explain_signup(tmp_path: Path) -> None:
    with pytest.raises(CredentialsMissing, match=r"urs\.earthdata\.nasa\.gov/users/new"):
        require_credentials(EnvOrNetrcCredentials({}, tmp_path))


class _Result:
    def __init__(self, day: date) -> None:
        stamp = day.strftime("%Y%m%d")
        self.properties = {
            "sceneName": f"S1A_IW_SLC__1SDV_{stamp}T005000_{stamp}T005027_X",
            "startTime": f"{day.isoformat()}T00:50:00Z",
            "pathNumber": 63,
            "flightDirection": "ASCENDING",
            "frameNumber": 50,
        }


def _fake_s1_search(**_: Any) -> list[_Result]:
    # A scene every 6 days, so every NISAR date has one within 3 days.
    first = date(2026, 10, 15)
    return [_Result(first + timedelta(days=6 * i)) for i in range(12)]


def test_baseline_dry_run_lists_matched_s1_pairs(
    recorded_search: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    code = run(["baseline", *ARGS], search_fn=recorded_search, s1_search_fn=_fake_s1_search)
    assert code == 0
    out = capsys.readouterr().out
    assert "Sentinel-1 pair(s) matched" in out
    assert "dry-run" in out
    assert "dp-bengaluru-metro-purple-line-p63-" in out


def test_baseline_submit_without_credentials_exits_3(
    recorded_search: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    def no_creds() -> Any:
        raise CredentialsMissing()

    code = run(
        ["baseline", *ARGS, "--submit"],
        search_fn=recorded_search,
        s1_search_fn=_fake_s1_search,
        hyp3_connect=no_creds,
    )
    assert code == 3
    assert "urs.earthdata.nasa.gov" in capsys.readouterr().err


def _fake_overpass(_url: str, query: str) -> bytes:
    assert "out geom" in query
    rel = {
        "type": "relation",
        "id": 5,
        "tags": {"from": "A", "to": "B"},
        "members": [
            {"type": "node", "role": "stop", "lon": 77.50, "lat": 12.95, "tags": {"name": "A"}},
            {
                "type": "way",
                "role": "",
                "geometry": [{"lon": 77.50, "lat": 12.95}, {"lon": 77.51, "lat": 12.95}],
            },
        ],
    }
    return json.dumps({"elements": [rel]}).encode()


def test_geometry_writes_geojson_without_searching_nisar(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def no_search(**_: Any) -> Any:
        raise AssertionError("geometry must not search NISAR")

    out = tmp_path / "line.geojson"
    argv = ["geometry", "--corridor", "bengaluru-metro-purple-line", "--out", str(out)]
    assert run(argv, search_fn=no_search, osm_post_fn=_fake_overpass) == 0
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert doc["features"][0]["properties"]["osm_relation"] == 5
    assert "1.1 km, 1 stop(s)" in capsys.readouterr().out


def _fake_overpass_ways(_url: str, _query: str) -> bytes:
    ways = [
        {"type": "way", "geometry": [{"lon": 77.51, "lat": 12.95}, {"lon": 77.52, "lat": 12.95}]},
        {"type": "way", "geometry": [{"lon": 77.50, "lat": 12.95}, {"lon": 77.51, "lat": 12.95}]},
    ]
    return json.dumps({"elements": ways}).encode()


def test_geometry_accepts_loose_ways_for_long_railways(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "line.geojson"
    argv = ["geometry", "--corridor", "bengaluru-metro-purple-line", "--out", str(out)]
    assert run(argv, osm_post_fn=_fake_overpass_ways) == 0
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert len(doc["features"]) == 1
    assert "2 way(s)" in capsys.readouterr().out
