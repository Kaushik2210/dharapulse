from __future__ import annotations

import json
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
