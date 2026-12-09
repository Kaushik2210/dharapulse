import math

import numpy as np
import pytest

from dharapulse.process.pair import (
    CM_PER_FRINGE,
    WAVELENGTH_CM,
    StableReferenceError,
    correct_ionosphere,
    los_displacement_cm,
    reference_to_stable,
    valid_mask,
)


def test_l_band_wavelength_and_fringe() -> None:
    assert pytest.approx(23.84, abs=0.01) == WAVELENGTH_CM
    assert pytest.approx(11.92, abs=0.01) == CM_PER_FRINGE


def test_one_full_cycle_is_one_fringe_of_motion() -> None:
    phase = np.array([0.0, 2 * math.pi, -2 * math.pi], dtype=np.float32)
    los = los_displacement_cm(phase, sign=-1.0)
    assert los[0] == 0.0
    assert los[1] == pytest.approx(-CM_PER_FRINGE, rel=1e-5)
    assert los[2] == pytest.approx(CM_PER_FRINGE, rel=1e-5)


def test_sign_is_explicit() -> None:
    phase = np.array([math.pi], dtype=np.float32)
    assert los_displacement_cm(phase, sign=1.0)[0] == -los_displacement_cm(phase, sign=-1.0)[0]


def test_nan_survives_conversion() -> None:
    los = los_displacement_cm(np.array([np.nan, 1.0]), sign=-1.0)
    assert np.isnan(los[0]) and np.isfinite(los[1])


def test_valid_mask_keeps_coherent_pixels_of_largest_component() -> None:
    coherence = np.array([[0.9, 0.9, 0.2], [0.9, 0.8, 0.9]])
    conncomp = np.array([[1, 1, 1], [2, 1, 0]], dtype=np.uint16)
    mask = valid_mask(coherence, conncomp, coherence_floor=0.5)
    expected = np.array([[True, True, False], [False, True, False]])
    np.testing.assert_array_equal(mask, expected)


def test_valid_mask_rejects_nan_coherence() -> None:
    mask = valid_mask(np.array([np.nan, 0.9]), np.array([1, 1], dtype=np.uint16), 0.3)
    np.testing.assert_array_equal(mask, [False, True])


def test_valid_mask_with_no_components_is_empty() -> None:
    mask = valid_mask(np.full((2, 2), 0.9), np.zeros((2, 2), dtype=np.uint16), 0.3)
    assert not mask.any()


def test_reference_removes_stable_area_median() -> None:
    los = np.array([1.0, 2.0, 3.0, 10.0])
    valid = np.array([True, True, True, True])
    stable = np.array([True, True, True, False])
    out, offset = reference_to_stable(los, valid, stable, min_pixels=3)
    assert offset == pytest.approx(2.0)
    np.testing.assert_allclose(out, [-1.0, 0.0, 1.0, 8.0])


def test_reference_ignores_invalid_stable_pixels() -> None:
    los = np.array([1.0, 2.0, 100.0])
    valid = np.array([True, True, False])
    stable = np.array([True, True, True])
    _, offset = reference_to_stable(los, valid, stable, min_pixels=2)
    assert offset == pytest.approx(1.5)


def test_reference_refuses_too_few_stable_pixels() -> None:
    los = np.zeros(4)
    with pytest.raises(StableReferenceError, match="stable"):
        reference_to_stable(los, np.ones(4, bool), np.array([True, False, False, False]), 2)


def test_ionosphere_screen_is_subtracted() -> None:
    ground = np.array([[0.5, -1.0], [2.0, 0.0]])
    iono = np.array([[-40.0, -42.5], [-41.0, -39.0]])
    assert np.allclose(correct_ionosphere(ground + iono, iono), ground)


def test_ionosphere_gap_leaves_nan_not_raw_phase() -> None:
    phase = np.array([1.0, 2.0, np.nan])
    iono = np.array([0.5, np.nan, 0.5])
    out = correct_ionosphere(phase, iono)
    assert out[0] == 0.5
    assert np.isnan(out[1]) and np.isnan(out[2])


def test_ionosphere_shape_mismatch_raises() -> None:
    with pytest.raises(ValueError, match="grid"):
        correct_ionosphere(np.zeros((2, 3)), np.zeros((3, 2)))
