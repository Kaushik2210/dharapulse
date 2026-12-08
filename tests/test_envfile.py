from pathlib import Path

from dharapulse.envfile import load_env_file


def test_sets_missing_keys(tmp_path: Path) -> None:
    f = tmp_path / ".env"
    f.write_text("# comment\nEARTHDATA_TOKEN=abc\n\nDHARAPULSE_DATA_DIR=./data\n")
    env: dict[str, str] = {}
    loaded = load_env_file(f, env)
    assert env == {"EARTHDATA_TOKEN": "abc", "DHARAPULSE_DATA_DIR": "./data"}
    assert loaded == ["EARTHDATA_TOKEN", "DHARAPULSE_DATA_DIR"]


def test_real_environment_wins(tmp_path: Path) -> None:
    f = tmp_path / ".env"
    f.write_text("EARTHDATA_TOKEN=from-file\n")
    env = {"EARTHDATA_TOKEN": "from-shell"}
    load_env_file(f, env)
    assert env["EARTHDATA_TOKEN"] == "from-shell"


def test_empty_values_are_skipped(tmp_path: Path) -> None:
    f = tmp_path / ".env"
    f.write_text("EARTHDATA_USERNAME=\nEARTHDATA_PASSWORD=  \n")
    env: dict[str, str] = {}
    assert load_env_file(f, env) == []
    assert env == {}


def test_quotes_export_and_spaces(tmp_path: Path) -> None:
    f = tmp_path / ".env"
    f.write_text("export A = \"x y\"\nB='z'\nC=has=equals\n")
    env: dict[str, str] = {}
    load_env_file(f, env)
    assert env == {"A": "x y", "B": "z", "C": "has=equals"}


def test_missing_file_is_fine(tmp_path: Path) -> None:
    env: dict[str, str] = {}
    assert load_env_file(tmp_path / "nope.env", env) == []


def test_utf8_bom_is_ignored(tmp_path: Path) -> None:
    f = tmp_path / ".env"
    f.write_bytes("﻿EARTHDATA_TOKEN=abc\n".encode())
    env: dict[str, str] = {}
    load_env_file(f, env)
    assert env == {"EARTHDATA_TOKEN": "abc"}
