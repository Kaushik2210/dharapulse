from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import h5py
import numpy as np
import pytest

from dharapulse.ingest.layers import layer_path, mask_path, polarizations_path

FIXTURES = Path(__file__).parent / "fixtures"
REPO = Path(__file__).resolve().parents[1]


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if os.environ.get("DHARAPULSE_NETWORK_TESTS") == "1":
        return
    skip = pytest.mark.skip(reason="set DHARAPULSE_NETWORK_TESTS=1 to run live-service tests")
    for item in items:
        if "network" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def asf_geojson() -> dict[str, Any]:
    """A real asf_search response (Bengaluru bbox, recorded 2026-12-08)."""
    doc: dict[str, Any] = json.loads(
        (FIXTURES / "asf_nisar_gunw_bengaluru.geojson").read_text(encoding="utf-8")
    )
    return doc


@pytest.fixture
def recorded_search(asf_geojson: dict[str, Any]) -> Any:
    """Stand-in for ``asf_search.search`` that replays the recorded response."""
    calls: list[dict[str, Any]] = []

    def _search(**kwargs: Any) -> list[SimpleNamespace]:
        calls.append(kwargs)
        return [SimpleNamespace(properties=f["properties"]) for f in asf_geojson["features"]]

    _search.calls = calls  # type: ignore[attr-defined]
    return _search


@pytest.fixture
def synthetic_gunw(tmp_path: Path) -> Path:
    """A tiny HDF5 file laid out like a GUNW product (UTM 43N, 80 m, north-up)."""
    path = tmp_path / "synthetic_gunw.h5"
    nx, ny = 60, 50
    x0, y0 = 760_000.0, 1_445_000.0  # around 77.4E, 13.07N in EPSG:32643
    x = x0 + 80.0 * np.arange(nx)
    y = y0 - 80.0 * np.arange(ny)
    yy, xx = np.meshgrid(np.arange(ny), np.arange(nx), indexing="ij")
    with h5py.File(path, "w") as h5:
        h5[polarizations_path()] = np.array([b"HH"])
        h5[layer_path("projection", "HH")] = np.int32(32643)
        h5[layer_path("xCoordinates", "HH")] = x
        h5[layer_path("yCoordinates", "HH")] = y
        h5[layer_path("xCoordinateSpacing", "HH")] = 80.0
        h5[layer_path("yCoordinateSpacing", "HH")] = -80.0
        unw = h5.create_dataset(
            layer_path("unwrappedPhase", "HH"), data=(xx + 100 * yy).astype("f4")
        )
        unw.attrs["_FillValue"] = np.float32(np.nan)
        h5[layer_path("coherenceMagnitude", "HH")] = np.full((ny, nx), 0.7, "f4")
        h5[layer_path("connectedComponents", "HH")] = np.ones((ny, nx), "u2")
        h5[layer_path("ionospherePhaseScreen", "HH")] = np.zeros((ny, nx), "f4")
        h5[mask_path()] = np.zeros((ny, nx), "u1")
        h5["/science/LSAR/identification/productVersion"] = np.bytes_(b"1.0.20")
        h5["/science/LSAR/identification/productSpecificationVersion"] = np.bytes_(b"1.6.0")
    return path
