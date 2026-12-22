"""Elevation grid for the terrain view."""

from __future__ import annotations

import numpy as np
import pytest

from dharapulse.process.terrain import block_mean, pad_bbox, tile_names


def test_tile_names_use_the_south_west_corner_of_each_degree() -> None:
    assert tile_names((77.45, 12.88, 77.78, 13.02)) == [
        "Copernicus_DSM_COG_10_N12_00_E077_00_DEM",
        "Copernicus_DSM_COG_10_N13_00_E077_00_DEM",
    ]


def test_pad_bbox_grows_each_side_by_a_fraction_of_the_span() -> None:
    assert pad_bbox((73.0, 17.0, 74.0, 17.5), 0.1) == pytest.approx((72.9, 16.95, 74.1, 17.55))


def test_block_mean_averages_the_cells_that_fall_in_each_output_cell() -> None:
    a = np.arange(16, dtype=float).reshape(4, 4)
    assert block_mean(a, 2, 2).tolist() == [[2.5, 4.5], [10.5, 12.5]]


def test_block_mean_skips_missing_values() -> None:
    a = np.array([[1.0, np.nan], [3.0, np.nan]])
    out = block_mean(a, 2, 1)
    assert out[0, 0] == 2.0
    assert np.isnan(out[0, 1])
