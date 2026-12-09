from __future__ import annotations

import math
from datetime import date

import numpy as np

from dharapulse.process.pair import PHASE_SIGN, WAVELENGTH_CM
from dharapulse.process.series import PairArrays, segment_steps

SHAPE = (20, 20)
LABELS = np.zeros(SHAPE, dtype=np.int32)
LABELS[8:12, 0:10] = 1
LABELS[8:12, 10:20] = 2


def phase_for(cm: np.ndarray | float) -> np.ndarray | float:
    return cm / (PHASE_SIGN * WAVELENGTH_CM / (4 * math.pi))


def _pair(los_cm: np.ndarray, *, offset_cm: float = 0.0, iono: float = 0.0) -> PairArrays:
    return PairArrays(
        reference=date(2026, 11, 10),
        secondary=date(2026, 11, 22),
        phase=np.asarray(phase_for(los_cm + offset_cm)) + iono,
        iono=np.full(SHAPE, iono),
        coherence=np.full(SHAPE, 0.9),
        components=np.ones(SHAPE, dtype=np.uint16),
    )


def _field() -> np.ndarray:
    los = np.zeros(SHAPE)
    los[LABELS == 2] = 2.0
    return los


def test_segment_median_recovers_the_injected_motion() -> None:
    s = segment_steps([_pair(_field())], LABELS)
    assert s.segments == (1, 2)
    assert np.allclose(s.step_cm[0], [0.0, 2.0], atol=1e-6)
    assert s.n_valid[0].tolist() == [40, 40]


def test_ionosphere_screen_and_uniform_offset_do_not_change_the_result() -> None:
    clean = segment_steps([_pair(_field())], LABELS)
    messy = segment_steps([_pair(_field(), offset_cm=7.0, iono=-41.0)], LABELS)
    assert np.allclose(clean.step_cm, messy.step_cm, atol=1e-6)


def test_reference_comes_from_outside_the_buffer() -> None:
    los = _field() - 3.0  # whole scene sinks; only the outside is "stable"
    s = segment_steps([_pair(los)], LABELS)
    assert np.allclose(s.step_cm[0], [0.0, 2.0], atol=1e-6)


def test_segments_with_too_few_valid_pixels_are_nan() -> None:
    pair = _pair(_field())
    coh = pair.coherence.copy()
    coh[LABELS == 1] = 0.0
    coh[8, 0:3] = 0.9  # three usable pixels, fewer than min_pixels
    pair = PairArrays(**{**pair.__dict__, "coherence": coh})
    s = segment_steps([pair], LABELS, min_pixels=5)
    assert np.isnan(s.step_cm[0, 0]) and s.n_valid[0, 0] == 3
    assert s.step_cm[0, 1] == s.step_cm[0, 1]  # segment 2 is fine


def test_pair_dates_are_kept_in_order() -> None:
    a = _pair(_field())
    b = PairArrays(
        **{**a.__dict__, "reference": date(2026, 11, 22), "secondary": date(2026, 12, 4)}
    )
    s = segment_steps([b, a], LABELS)
    assert s.pair_dates == (
        (date(2026, 11, 10), date(2026, 11, 22)),
        (date(2026, 11, 22), date(2026, 12, 4)),
    )
