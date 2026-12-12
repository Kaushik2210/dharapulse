from __future__ import annotations

from datetime import date

import numpy as np

from dharapulse.alerts.corroborate import corroborate
from dharapulse.alerts.gate import Alert, GateParams
from dharapulse.process.series import SegmentSeries

SEGMENTS = tuple(range(1, 13))
TARGET = 5  # the alerting segment
WINDOW = ((date(2026, 11, 10), date(2026, 11, 22)), (date(2026, 11, 22), date(2026, 12, 4)))
ALERT = Alert(segment=TARGET, first_pair=0, last_pair=1, sign=-1, total_cm=-5.0, pair_dates=WINDOW)


def s1_series(*pairs: tuple[date, date, float | None]) -> SegmentSeries:
    """Quiet scene, with the given step on the target segment of each pair."""
    rng = np.random.default_rng(1)
    steps = rng.normal(0.0, 0.1, (len(pairs), len(SEGMENTS)))
    for i, (_, _, value) in enumerate(pairs):
        steps[i, TARGET - 1] = np.nan if value is None else value
    return SegmentSeries(
        segments=SEGMENTS,
        pair_dates=tuple((r, s) for r, s, _ in pairs),
        step_cm=steps,
        mad_cm=np.zeros_like(steps),
        n_valid=np.full(steps.shape, 20, dtype=np.int64),
    )


def test_same_sign_flag_in_the_window_corroborates() -> None:
    s1 = s1_series((date(2026, 11, 12), date(2026, 11, 24), -2.5))
    c = corroborate(ALERT, s1, GateParams())
    assert c.status == "corroborated"
    assert c.pairs == ((date(2026, 11, 12), date(2026, 11, 24)),)
    assert c.steps_cm == (-2.5,)


def test_opposite_sign_flag_contradicts() -> None:
    s1 = s1_series((date(2026, 11, 12), date(2026, 11, 24), 2.5))
    assert corroborate(ALERT, s1, GateParams()).status == "contradicted"


def test_a_disagreeing_pair_outweighs_an_agreeing_one() -> None:
    s1 = s1_series(
        (date(2026, 11, 12), date(2026, 11, 24), -2.5),
        (date(2026, 11, 24), date(2026, 12, 6), 2.5),
    )
    assert corroborate(ALERT, s1, GateParams()).status == "contradicted"


def test_measured_but_quiet_is_not_seen() -> None:
    s1 = s1_series((date(2026, 11, 12), date(2026, 11, 24), 0.1))
    c = corroborate(ALERT, s1, GateParams())
    assert c.status == "not_seen"
    assert c.steps_cm == (0.1,)


def test_no_pair_in_the_window_is_no_coverage() -> None:
    s1 = s1_series((date(2026, 10, 1), date(2026, 10, 13), -2.5))
    c = corroborate(ALERT, s1, GateParams())
    assert c.status == "no_coverage" and c.pairs == ()


def test_unmeasured_segment_is_no_coverage() -> None:
    s1 = s1_series((date(2026, 11, 12), date(2026, 11, 24), None))
    assert corroborate(ALERT, s1, GateParams()).status == "no_coverage"


def test_a_pair_counts_only_if_at_least_half_of_it_lies_in_the_window() -> None:
    half = s1_series((date(2026, 11, 4), date(2026, 11, 16), -2.5))  # 6 of 12 days inside
    assert corroborate(ALERT, half, GateParams()).status == "corroborated"
    less = s1_series((date(2026, 11, 1), date(2026, 11, 13), -2.5))  # 3 of 12 days inside
    assert corroborate(ALERT, less, GateParams()).status == "no_coverage"


def test_no_sentinel1_data_is_not_checked() -> None:
    c = corroborate(ALERT, None, GateParams())
    assert c.status == "not_checked" and c.pairs == () and c.steps_cm == ()
