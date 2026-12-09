from __future__ import annotations

from datetime import date, timedelta

import numpy as np

from dharapulse.alerts.gate import GateParams, find_alerts, flag_steps
from dharapulse.process.series import SegmentSeries

N_SEG = 40
START = date(2026, 10, 29)


def _series(step: np.ndarray, mad: float = 0.1, n: int = 30) -> SegmentSeries:
    n_pairs = step.shape[0]
    dates = tuple(
        (START + timedelta(days=12 * i), START + timedelta(days=12 * (i + 1)))
        for i in range(n_pairs)
    )
    return SegmentSeries(
        segments=tuple(range(1, step.shape[1] + 1)),
        pair_dates=dates,
        step_cm=step,
        mad_cm=np.full(step.shape, mad),
        n_valid=np.full(step.shape, n, dtype=np.int64),
    )


def _quiet(n_pairs: int = 4) -> np.ndarray:
    return np.random.default_rng(1).normal(0.0, 0.2, (n_pairs, N_SEG))


P = GateParams(abs_floor_cm=1.0, z=4.0, band_k=2.0, min_consecutive=2)


def test_quiet_scene_flags_nothing() -> None:
    assert not flag_steps(_series(_quiet()), P).any()
    assert find_alerts(_series(_quiet()), P) == []


def test_one_noisy_pair_is_flagged_but_never_alerts() -> None:
    step = _quiet()
    step[1, 7] = -3.0
    s = _series(step)
    assert flag_steps(s, P)[1, 7] == -1
    assert find_alerts(s, P) == []


def test_two_consecutive_pairs_with_the_same_sign_alert() -> None:
    step = _quiet()
    step[1:3, 7] = -2.5
    (alert,) = find_alerts(_series(step), P)
    assert alert.segment == 8
    assert (alert.first_pair, alert.last_pair, alert.sign) == (1, 2, -1)
    assert alert.pair_dates[0][0] == START + timedelta(days=12)
    assert alert.total_cm < -4.0


def test_opposite_signs_do_not_make_an_alert() -> None:
    step = _quiet()
    step[1, 7], step[2, 7] = -2.5, 2.5
    assert find_alerts(_series(step), P) == []


def test_a_longer_run_is_one_alert() -> None:
    step = _quiet()
    step[0:4, 3] = 2.0
    (alert,) = find_alerts(_series(step), P)
    assert (alert.first_pair, alert.last_pair) == (0, 3)


def test_a_missing_pair_breaks_the_run() -> None:
    step = _quiet()
    step[0:3, 3] = 2.0
    step[1, 3] = np.nan
    assert find_alerts(_series(step), P) == []


def test_a_uniform_shift_of_the_whole_scene_is_not_a_segment_anomaly() -> None:
    step = _quiet() + 3.0
    assert not flag_steps(_series(step), P).any()


def test_movement_under_the_absolute_floor_is_ignored() -> None:
    step = np.random.default_rng(2).normal(0.0, 0.02, (3, N_SEG))
    step[:, 5] = 0.6
    assert not flag_steps(_series(step), P).any()


def test_a_noisy_segment_needs_to_beat_its_own_uncertainty() -> None:
    step = _quiet()
    step[1, 7] = -2.0
    noisy = _series(step, mad=2.0, n=6)  # standard error about 1.2 cm
    assert flag_steps(noisy, P)[1, 7] == 0
