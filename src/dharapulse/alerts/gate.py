"""The consistency gate (step 5 and the gate in docs/alert-logic.md).

A segment-pair is flagged when its step differs from the rest of the scene by
more than a threshold and by more than its own uncertainty. A segment alerts
only when ``min_consecutive`` pairs in a row are flagged with the same sign.
Thresholds are placeholders until the Phase 3 backtests.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
from numpy.typing import NDArray

from dharapulse.process.series import SegmentSeries

MAD_TO_SIGMA = 1.4826


@dataclass(frozen=True)
class GateParams:
    abs_floor_cm: float = 1.0  # never flag below this, however quiet the scene
    z: float = 4.0  # robust sigmas of the scene-wide spread
    band_k: float = 2.0  # standard errors of the segment's own median
    min_consecutive: int = 2


@dataclass(frozen=True)
class Alert:
    segment: int
    first_pair: int
    last_pair: int
    sign: int  # -1 away from the satellite, +1 toward it
    total_cm: float  # sum of the raw steps over the run
    pair_dates: tuple[tuple[date, date], ...]


def flag_steps(series: SegmentSeries, params: GateParams = GateParams()) -> NDArray[np.int8]:
    """-1, 0 or +1 per (pair, segment)."""
    step = series.step_cm
    flags = np.zeros(step.shape, dtype=np.int8)
    for i in range(step.shape[0]):
        row = step[i]
        if not np.isfinite(row).any():
            continue
        dev = row - np.nanmedian(row)
        sigma = MAD_TO_SIGMA * np.nanmedian(np.abs(dev - np.nanmedian(dev)))
        threshold = max(params.abs_floor_cm, params.z * sigma)
        n = np.maximum(series.n_valid[i], 1)
        band = params.band_k * MAD_TO_SIGMA * series.mad_cm[i] / np.sqrt(n)
        with np.errstate(invalid="ignore"):
            hit = (np.abs(dev) > threshold) & (np.abs(dev) > band)
        flags[i] = np.where(hit, np.sign(dev), 0).astype(np.int8)
    return flags


def find_alerts(series: SegmentSeries, params: GateParams = GateParams()) -> list[Alert]:
    flags = flag_steps(series, params)
    alerts: list[Alert] = []
    for j, segment in enumerate(series.segments):
        i = 0
        n_pairs = flags.shape[0]
        while i < n_pairs:
            sign = int(flags[i, j])
            if sign == 0:
                i += 1
                continue
            k = i
            while k + 1 < n_pairs and int(flags[k + 1, j]) == sign:
                k += 1
            if k - i + 1 >= params.min_consecutive:
                alerts.append(
                    Alert(
                        segment=segment,
                        first_pair=i,
                        last_pair=k,
                        sign=sign,
                        total_cm=float(np.nansum(series.step_cm[i : k + 1, j])),
                        pair_dates=series.pair_dates[i : k + 1],
                    )
                )
            i = k + 1
    return alerts
