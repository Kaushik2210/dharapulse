from __future__ import annotations

from datetime import date

import numpy as np

from dharapulse.process.series import LosPair, los_segment_steps

SHAPE = (20, 20)
LABELS = np.zeros(SHAPE, dtype=np.int32)
LABELS[8:12, 0:10] = 1
LABELS[8:12, 10:20] = 2


def _pair(
    los_cm: np.ndarray, ref: date = date(2026, 11, 2), coherence: np.ndarray | None = None
) -> LosPair:
    return LosPair(
        reference=ref,
        secondary=date(ref.year, ref.month, ref.day + 12),
        los_cm=los_cm,
        coherence=np.full(SHAPE, 0.9) if coherence is None else coherence,
    )


def _field() -> np.ndarray:
    los = np.zeros(SHAPE)
    los[LABELS == 2] = 2.0
    return los


def test_segment_medians_are_referenced_to_ground_outside_the_buffer() -> None:
    s = los_segment_steps([(_pair(_field() - 3.0 + 7.0), LABELS)], (1, 2))
    assert s.segments == (1, 2)
    assert np.allclose(s.step_cm[0], [0.0, 2.0], atol=1e-9)
    assert s.n_valid[0].tolist() == [40, 40]


def test_segments_missing_from_a_grid_stay_nan_and_aligned() -> None:
    s = los_segment_steps([(_pair(_field()), LABELS)], (1, 2, 3))
    assert s.segments == (1, 2, 3)
    assert np.isnan(s.step_cm[0, 2]) and s.n_valid[0, 2] == 0


def test_low_coherence_pixels_are_dropped() -> None:
    coherence = np.where(LABELS == 1, 0.1, 0.9)
    s = los_segment_steps([(_pair(_field(), coherence=coherence), LABELS)], (1, 2))
    assert np.isnan(s.step_cm[0, 0]) and s.step_cm[0, 1] == 2.0


def test_pairs_are_sorted_by_date() -> None:
    late = _pair(_field(), date(2026, 11, 14))
    early = _pair(_field() * 0.0, date(2026, 11, 2))
    s = los_segment_steps([(late, LABELS), (early, LABELS)], (1, 2))
    assert [d[0] for d in s.pair_dates] == [date(2026, 11, 2), date(2026, 11, 14)]
    assert np.allclose(s.step_cm[0], [0.0, 0.0]) and np.allclose(s.step_cm[1], [0.0, 2.0])
