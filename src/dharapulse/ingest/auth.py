"""Earthdata Login credentials, kept behind a small interface.

Nothing here reads or prints secret values. It only reports *whether* a
usable credential source exists, and which one, so the CLI can fail early
with instructions instead of halfway through a download.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

SIGNUP_HELP = (
    "NASA Earthdata Login is required to read NISAR data.\n"
    "  1. Register at https://urs.earthdata.nasa.gov/users/new\n"
    "  2. Generate a token under 'Generate Token' on your profile, and put it in .env as\n"
    "     EARTHDATA_TOKEN=..., or set EARTHDATA_USERNAME and EARTHDATA_PASSWORD,\n"
    "     or add a 'machine urs.earthdata.nasa.gov' entry to ~/.netrc (_netrc on Windows).\n"
    "  See docs/data-sources.md for details."
)


class CredentialsMissing(RuntimeError):
    def __init__(self) -> None:
        super().__init__(SIGNUP_HELP)


@dataclass(frozen=True)
class CredentialSource:
    kind: str  # "token" | "env" | "netrc"

    @property
    def earthaccess_strategy(self) -> str:
        return "netrc" if self.kind == "netrc" else "environment"


class CredentialProvider(Protocol):
    def find(self) -> CredentialSource | None: ...


class EnvOrNetrcCredentials:
    """Looks for a token, then username/password, then a netrc file."""

    def __init__(self, env: Mapping[str, str] | None = None, home: Path | None = None) -> None:
        self._env = os.environ if env is None else env
        self._home = Path.home() if home is None else home

    def find(self) -> CredentialSource | None:
        if self._env.get("EARTHDATA_TOKEN"):
            return CredentialSource("token")
        if self._env.get("EARTHDATA_USERNAME") and self._env.get("EARTHDATA_PASSWORD"):
            return CredentialSource("env")
        for name in (".netrc", "_netrc"):
            path = self._home / name
            if path.is_file() and "urs.earthdata.nasa.gov" in path.read_text(errors="ignore"):
                return CredentialSource("netrc")
        return None


def require_credentials(provider: CredentialProvider | None = None) -> CredentialSource:
    source = (provider or EnvOrNetrcCredentials()).find()
    if source is None:
        raise CredentialsMissing()
    return source
