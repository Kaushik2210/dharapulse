"""Does Sentinel-1 see what NISAR flagged? (docs/alert-logic.md, Sentinel-1 agreement.)

An alert comes from the NISAR gate alone. This module only adds what Sentinel-1
says about the same segment in the same weeks. It never removes an alert: a
missing or quiet Sentinel-1 result is reported, not used to hide anything.

Sentinel-1 is judged with the same gate thresholds as NISAR, and its pairs are
not aligned with NISAR's, so a pair counts when at least half of it falls inside
the alert's date window.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

import numpy as np

from dharapulse.alerts.gate import Alert, GateParams, flag_steps
from dharapulse.process.series import SegmentSeries

Status = Literal["corroborated", "contradicted", "not_seen", "no_coverage", "not_checked"]


@dataclass(frozen=True)
class Corroboration:
    status: Status
    pairs: tuple[tuple[date, date], ...]
    steps_cm: tuple[float, ...]


def _overlap_days(a: tuple[date, date], b: tuple[date, date]) -> int:
    return max(0, (min(a[1], b[1]) - max(a[0], b[0])).days)


def corroborate(alert: Alert, s1: SegmentSeries | None, params: GateParams) -> Corroboration:
    if s1 is None:
        return Corroboration("not_checked", (), ())
    window = (alert.pair_dates[0][0], alert.pair_dates[-1][1])
    j = s1.segments.index(alert.segment) if alert.segment in s1.segments else None
    if j is None:
        return Corroboration("no_coverage", (), ())
    flags = flag_steps(s1, params)
    used: list[int] = []
    for i, dates in enumerate(s1.pair_dates):
        span = max(1, (dates[1] - dates[0]).days)
        if 2 * _overlap_days(dates, window) >= span and np.isfinite(s1.step_cm[i, j]):
            used.append(i)
    if not used:
        return Corroboration("no_coverage", (), ())
    seen = {int(flags[i, j]) for i in used}
    if -alert.sign in seen:
        status: Status = "contradicted"
    elif alert.sign in seen:
        status = "corroborated"
    else:
        status = "not_seen"
    return Corroboration(
        status,
        tuple(s1.pair_dates[i] for i in used),
        tuple(round(float(s1.step_cm[i, j]), 3) for i in used),
    )
