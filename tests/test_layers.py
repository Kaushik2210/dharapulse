from __future__ import annotations

from datetime import date

import pytest

from dharapulse.ingest.archive import clamp_to_validated, overlaps_permanent_gap
from dharapulse.ingest.layers import layer_path


def test_layer_path_matches_verified_layout() -> None:
    assert (
        layer_path("unwrappedPhase", "HH")
        == "/science/LSAR/GUNW/grids/frequencyA/unwrappedInterferogram/HH/unwrappedPhase"
    )


def test_unverified_layer_is_refused() -> None:
    with pytest.raises(KeyError, match="unverified"):
        layer_path("madeUpLayer", "HH")


def test_cross_pol_is_refused() -> None:
    with pytest.raises(ValueError, match="co-pol"):
        layer_path("unwrappedPhase", "HV")


def test_clamp_and_gap() -> None:
    assert clamp_to_validated(date(2026, 1, 1)) == (date(2026, 10, 21), True)
    assert clamp_to_validated(date(2026, 11, 1)) == (date(2026, 11, 1), False)
    assert overlaps_permanent_gap(date(2026, 7, 20), date(2026, 8, 1))
    assert not overlaps_permanent_gap(date(2026, 10, 21), date(2026, 11, 2))
