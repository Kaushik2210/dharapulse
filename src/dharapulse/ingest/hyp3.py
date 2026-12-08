"""Sentinel-1 baseline interferograms through ASF HyP3.

HyP3 runs the processing on ASF's side; this module only decides what to
ask for and makes sure the same request is never paid for twice. The client
sits behind a small Protocol so tests (and dry runs) never touch the service.
Credentials come from the same Earthdata sources as the NISAR fetch; nothing
here prints them.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable, Mapping, Sized
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Protocol

from dharapulse.ingest.auth import CredentialsMissing, EnvOrNetrcCredentials
from dharapulse.ingest.s1 import S1Pair

#: Fixed so every baseline is processed the same way. 20x4 looks is about
#: 80 m, matching the NISAR GUNW posting. Displacement maps and look
#: vectors are needed to compare against NISAR's different viewing geometry.
INSAR_OPTIONS: dict[str, Any] = {
    "looks": "20x4",
    "include_displacement_maps": True,
    "include_look_vectors": True,
    "include_inc_map": True,
    "apply_water_mask": True,
}

Status = Literal["submitted", "exists", "dry-run"]


class Hyp3Client(Protocol):
    def find_jobs(self, *, name: str | None = None) -> Sized: ...

    def submit_insar_job(self, granule1: str, granule2: str, name: str, **kw: Any) -> Any: ...


@dataclass(frozen=True)
class Submission:
    name: str
    pair: S1Pair
    status: Status
    job: Any = None


def job_name(corridor_id: str, pair: S1Pair) -> str:
    """Stable name, so a rerun finds the job it already submitted."""
    ref = pair.reference.start.strftime("%Y%m%d")
    sec = pair.secondary.start.strftime("%Y%m%d")
    return f"dp-{corridor_id[:48]}-p{pair.path}-{ref}-{sec}"


def submit_baseline(
    client: Hyp3Client,
    pairs: Iterable[S1Pair],
    corridor_id: str,
    *,
    dry_run: bool,
) -> list[Submission]:
    out: list[Submission] = []
    for pair in pairs:
        name = job_name(corridor_id, pair)
        if dry_run:
            out.append(Submission(name, pair, "dry-run"))
            continue
        if len(client.find_jobs(name=name)) > 0:
            out.append(Submission(name, pair, "exists"))
            continue
        job = client.submit_insar_job(
            pair.reference.granule, pair.secondary.granule, name=name, **INSAR_OPTIONS
        )
        out.append(Submission(name, pair, "submitted", job))
    return out


def connect_hyp3(
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
    factory: Callable[..., Any] | None = None,
) -> Any:
    """A HyP3 client using Earthdata credentials (token, then user/pass, then netrc)."""
    creds = EnvOrNetrcCredentials(env=env, home=home)
    source = creds.find()
    if source is None:
        raise CredentialsMissing()
    if factory is None:
        from hyp3_sdk import HyP3

        factory = HyP3
    values = os.environ if env is None else env
    if source.kind == "token":
        return factory(token=values["EARTHDATA_TOKEN"])
    if source.kind == "env":
        return factory(username=values["EARTHDATA_USERNAME"], password=values["EARTHDATA_PASSWORD"])
    return factory()  # the SDK reads ~/.netrc itself
