"""Provenance helpers. Every product and alert records where it came from."""

from __future__ import annotations

import subprocess
from functools import cache
from pathlib import Path

from dharapulse import __version__


@cache
def git_hash() -> str:
    """Short commit hash of the running code, with ``-dirty`` for uncommitted changes."""
    root = Path(__file__).resolve().parent
    try:
        out = subprocess.run(
            ["git", "describe", "--always", "--dirty", "--abbrev=12"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return out.stdout.strip() or "unknown"


def code_version() -> str:
    return f"{__version__}+{git_hash()}"
