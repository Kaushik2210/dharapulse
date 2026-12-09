"""Per-segment, per-pair displacement steps along a corridor.

Steps 1 to 4 of docs/alert-logic.md applied to every pair: subtract the
ionosphere screen, convert to LOS, mask, reference to pixels outside the
corridor buffer, then take the median per segment.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

import numpy as np
from numpy.typing import NDArray

from dharapulse.process.pair import (
    correct_ionosphere,
    los_displacement_cm,
    reference_to_stable,
    valid_mask,
)
from dharapulse.process.segments import segment_stats

Grid = NDArray[np.floating]


@dataclass(frozen=True)
class PairArrays:
    reference: date
    secondary: date
    phase: Grid
    iono: Grid
    coherence: Grid
    components: NDArray[np.integer]


@dataclass(frozen=True)
class SegmentSeries:
    segments: tuple[int, ...]
    pair_dates: tuple[tuple[date, date], ...]
    step_cm: NDArray[np.float64]  # (n_pairs, n_segments), NaN where too few pixels
    mad_cm: NDArray[np.float64]
    n_valid: NDArray[np.int64]


def segment_steps(
    pairs: Sequence[PairArrays],
    labels: NDArray[np.integer],
    *,
    coherence_floor: float = 0.3,
    min_pixels: int = 5,
    min_reference: int = 50,
) -> SegmentSeries:
    ordered = sorted(pairs, key=lambda p: p.reference)
    segments = tuple(int(s) for s in np.unique(labels[labels > 0]))
    shape = (len(ordered), len(segments))
    step = np.full(shape, np.nan)
    mad = np.full(shape, np.nan)
    n_valid = np.zeros(shape, dtype=np.int64)
    outside = np.asarray(labels) == 0
    for i, p in enumerate(ordered):
        valid = valid_mask(p.coherence, p.components, coherence_floor)
        los = los_displacement_cm(correct_ionosphere(p.phase, p.iono))
        ref, _ = reference_to_stable(los, valid, outside, min_reference)
        for stat in segment_stats(ref, valid, labels):
            j = segments.index(stat.segment)
            n_valid[i, j] = stat.n_valid
            if stat.n_valid >= min_pixels:
                step[i, j] = stat.median_cm
                mad[i, j] = stat.mad_cm
    return SegmentSeries(
        segments, tuple((p.reference, p.secondary) for p in ordered), step, mad, n_valid
    )
