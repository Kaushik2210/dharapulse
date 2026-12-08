from datetime import date, datetime
from pathlib import Path
from typing import Any

import pytest

from dharapulse.ingest.auth import CredentialsMissing
from dharapulse.ingest.hyp3 import (
    INSAR_OPTIONS,
    connect_hyp3,
    job_name,
    submit_baseline,
)
from dharapulse.ingest.s1 import S1Pair, S1Scene


def _scene(day: str) -> S1Scene:
    stamp = day.replace("-", "")
    return S1Scene(
        granule=f"S1A_IW_SLC__1SDV_{stamp}T005000_X",
        start=datetime.fromisoformat(f"{day}T00:50:00"),
        path=63,
        flight_direction="ASCENDING",
        frame=50,
    )


PAIR = S1Pair(
    reference=_scene("2026-10-30"),
    secondary=_scene("2026-11-11"),
    nisar_reference=date(2026, 10, 29),
    nisar_secondary=date(2026, 11, 10),
)


class FakeClient:
    def __init__(self, existing: set[str] | None = None) -> None:
        self.existing = existing or set()
        self.submitted: list[dict[str, Any]] = []

    def find_jobs(self, name: str | None = None, **_: Any) -> list[str]:
        return [name] if name in self.existing else []

    def submit_insar_job(self, granule1: str, granule2: str, name: str, **kw: Any) -> str:
        self.submitted.append({"granule1": granule1, "granule2": granule2, "name": name, **kw})
        return name


def test_job_name_is_stable_and_short() -> None:
    name = job_name("bengaluru-metro-purple-line", PAIR)
    assert name == job_name("bengaluru-metro-purple-line", PAIR)
    assert "20261030" in name and "20261111" in name and "p63" in name
    assert len(name) <= 100


def test_submit_sends_reference_then_secondary_with_fixed_options() -> None:
    client = FakeClient()
    result = submit_baseline(client, [PAIR], "purple", dry_run=False)
    assert len(client.submitted) == 1
    job = client.submitted[0]
    assert job["granule1"] == PAIR.reference.granule
    assert job["granule2"] == PAIR.secondary.granule
    for key, value in INSAR_OPTIONS.items():
        assert job[key] == value
    assert result[0].status == "submitted"


def test_existing_job_is_not_submitted_again() -> None:
    name = job_name("purple", PAIR)
    client = FakeClient(existing={name})
    result = submit_baseline(client, [PAIR], "purple", dry_run=False)
    assert client.submitted == []
    assert result[0].status == "exists"


def test_dry_run_submits_nothing() -> None:
    client = FakeClient()
    result = submit_baseline(client, [PAIR], "purple", dry_run=True)
    assert client.submitted == []
    assert result[0].status == "dry-run"


def _factory(seen: dict[str, Any]) -> Any:
    def factory(**kw: Any) -> str:
        seen.update(kw)
        return "client"

    return factory


def test_connect_without_credentials_fails_with_help(tmp_path: Path) -> None:
    with pytest.raises(CredentialsMissing):
        connect_hyp3(env={}, home=tmp_path)


def test_connect_passes_token(tmp_path: Path) -> None:
    seen: dict[str, Any] = {}
    client = connect_hyp3(env={"EARTHDATA_TOKEN": "t0k"}, home=tmp_path, factory=_factory(seen))
    assert client == "client"
    assert seen == {"token": "t0k"}


def test_connect_passes_username_and_password(tmp_path: Path) -> None:
    seen: dict[str, Any] = {}
    env = {"EARTHDATA_USERNAME": "u", "EARTHDATA_PASSWORD": "p"}
    connect_hyp3(env=env, home=tmp_path, factory=_factory(seen))
    assert seen == {"username": "u", "password": "p"}


def test_connect_with_netrc_lets_the_sdk_read_it(tmp_path: Path) -> None:
    (tmp_path / ".netrc").write_text("machine urs.earthdata.nasa.gov login u password p\n")
    seen: dict[str, Any] = {}
    connect_hyp3(env={}, home=tmp_path, factory=_factory(seen))
    assert seen == {}
