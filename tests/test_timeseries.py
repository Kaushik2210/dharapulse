from __future__ import annotations

from datetime import date

import numpy as np
import pytest

from dharapulse.process.timeseries import ChainError, chain_pairs

D = [date(2026, 10, 29), date(2026, 11, 10), date(2026, 11, 22), date(2026, 12, 4)]


def test_sequential_pairs_sum_into_a_series_starting_at_zero() -> None:
    pairs = [(D[0], D[1], np.array([1.0, 2.0])), (D[1], D[2], np.array([0.5, -1.0]))]
    series = chain_pairs(pairs)
    assert series.dates == (D[0], D[1], D[2])
    assert np.allclose(series.values, [[0.0, 0.0], [1.0, 2.0], [1.5, 1.0]])


def test_pairs_are_sorted_before_chaining() -> None:
    pairs = [(D[1], D[2], np.array([0.5])), (D[0], D[1], np.array([1.0]))]
    assert np.allclose(chain_pairs(pairs).values[:, 0], [0.0, 1.0, 1.5])


def test_a_missing_pair_breaks_the_chain() -> None:
    pairs = [(D[0], D[1], np.zeros(2)), (D[2], D[3], np.zeros(2))]
    with pytest.raises(ChainError, match="2026-11-10"):
        chain_pairs(pairs)


def test_nan_in_any_pair_makes_later_epochs_nan_for_that_pixel() -> None:
    pairs = [
        (D[0], D[1], np.array([1.0, np.nan])),
        (D[1], D[2], np.array([1.0, 1.0])),
    ]
    values = chain_pairs(pairs).values
    assert values[2, 0] == 2.0
    assert values[0, 1] == 0.0
    assert np.isnan(values[1, 1]) and np.isnan(values[2, 1])


def test_grids_must_match() -> None:
    with pytest.raises(ValueError, match="grid"):
        chain_pairs([(D[0], D[1], np.zeros(2)), (D[1], D[2], np.zeros(3))])
