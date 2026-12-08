"""Read a ``.env`` file into the environment (standard library only).

Values already in the real environment win, and empty values are skipped so
the blank lines copied from ``.env.example`` never shadow a real setting.
Only key names are ever reported; values are never printed.
"""

from __future__ import annotations

import os
from collections.abc import MutableMapping
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def load_env_file(path: Path, environ: MutableMapping[str, str] | None = None) -> list[str]:
    """Set keys from ``path`` that are not already set. Returns the keys set."""
    env = os.environ if environ is None else environ
    if not path.is_file():
        return []
    loaded: list[str] = []
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :]
        key, _, value = line.partition("=")
        key, value = key.strip(), _unquote(value.strip())
        if not key or not value or key in env:
            continue
        env[key] = value
        loaded.append(key)
    return loaded


def load_project_env(environ: MutableMapping[str, str] | None = None) -> list[str]:
    """``.env`` in the current directory, then at the project root."""
    keys = load_env_file(Path.cwd() / ".env", environ)
    if Path.cwd().resolve() != PROJECT_ROOT:
        keys += load_env_file(PROJECT_ROOT / ".env", environ)
    return keys
