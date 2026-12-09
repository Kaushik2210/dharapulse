from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.warp import transform_bounds

from dharapulse.ingest.subset import compute_window, subset_gunw


def test_compute_window_handles_descending_y() -> None:
    x = np.arange(0, 1000, 100.0)
    y = np.arange(900, -100, -100.0)
    win = compute_window(x, y, (150, 250, 450, 650))
    assert (win.col0, win.col1) == (2, 5)
    assert (win.row0, win.row1) == (3, 7)


def test_compute_window_rejects_disjoint_bbox() -> None:
    with pytest.raises(ValueError, match="does not intersect"):
        compute_window(np.arange(10.0), np.arange(10.0), (100, 100, 200, 200))


def test_subset_writes_one_cog_per_layer_with_provenance(
    synthetic_gunw: Path, tmp_path: Path
) -> None:
    # A box of roughly 10 x 10 pixels well inside the synthetic grid.
    w, s, e, n = transform_bounds("EPSG:32643", "EPSG:4326", 760_800, 1_441_800, 761_600, 1_442_600)
    result = subset_gunw(synthetic_gunw, (w, s, e, n), tmp_path / "out", "TEST_GRANULE")

    assert result.polarization == "HH"
    assert result.epsg == 32643
    assert set(result.files) == {
        "unwrappedPhase",
        "coherenceMagnitude",
        "connectedComponents",
        "ionospherePhaseScreen",
    }
    rows, cols = result.window.shape
    assert 8 <= rows <= 13 and 8 <= cols <= 13

    with rasterio.open(result.files["unwrappedPhase"]) as src:
        assert src.crs.to_epsg() == 32643
        assert src.res == (80.0, 80.0)
        tags = src.tags()
        assert tags["granule_id"] == "TEST_GRANULE"
        assert tags["hdf5_path"].endswith("/HH/unwrappedPhase")
        assert "dharapulse_version" in tags
        assert tags["product_version"] == "1.0.20"
        assert tags["product_specification_version"] == "1.6.0"
        data = src.read(1)
        # Values encode the source index: col + 100 * row.
        assert data[0, 0] == result.window.col0 + 100 * result.window.row0
        assert src.overviews(1) is not None


def test_cog_corner_is_half_a_pixel_outside_the_first_centre(
    synthetic_gunw: Path, tmp_path: Path
) -> None:
    # GUNW xCoordinates/yCoordinates are pixel centres (JPL D-102272, CF dimension
    # scales). The COG transform must put the top-left corner 40 m west and north.
    w, s, e, n = transform_bounds("EPSG:32643", "EPSG:4326", 760_800, 1_441_800, 761_600, 1_442_600)
    result = subset_gunw(synthetic_gunw, (w, s, e, n), tmp_path / "out", "TEST_GRANULE")
    import h5py

    from dharapulse.ingest.layers import layer_path

    with h5py.File(synthetic_gunw, "r") as h5:
        x_centre = float(h5[layer_path("xCoordinates", "HH")][result.window.col0])
        y_centre = float(h5[layer_path("yCoordinates", "HH")][result.window.row0])
    with rasterio.open(result.files["unwrappedPhase"]) as src:
        assert src.transform.c == x_centre - 40.0
        assert src.transform.f == y_centre + 40.0
        assert src.xy(0, 0) == (x_centre, y_centre)
