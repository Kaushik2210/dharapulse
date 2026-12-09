"""Cumulative LOS series from a chain of sequential 12-day pairs.

NISAR only produces nearest-neighbour pairs, so with no redundant pairs the
least-squares (SBAS) solution is exactly the running sum. This is the stand-in
until MintPy is pinned; it refuses gaps instead of bridging them, because a
missing pair means an unknown jump.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

import numpy as np
from numpy.typing import NDArray

Pair = tuple[date, date, NDArray[np.floating]]


class ChainError(ValueError):
    """The pairs do not form one unbroken chain of dates."""


@dataclass(frozen=True)
class Series:
    dates: tuple[date, ...]
    values: NDArray[np.float64]  # (n_dates, *grid), cm, zero at dates[0]


def chain_pairs(pairs: Iterable[Pair]) -> Series:
    ordered = sorted(pairs, key=lambda p: p[0])
    if not ordered:
        raise ChainError("no pairs to chain")
    shape = np.shape(ordered[0][2])
    for (_, sec, _), (ref, _, _) in itertools.pairwise(ordered):
        if sec != ref:
            raise ChainError(f"chain breaks after {sec.isoformat()}: next pair starts {ref}")
    steps = []
    for _, _, los in ordered:
        arr = np.asarray(los, dtype=np.float64)
        if arr.shape != shape:
            raise ValueError(f"pair grid {arr.shape} does not match first grid {shape}")
        steps.append(arr)
    values = np.concatenate([np.zeros((1, *shape)), np.cumsum(np.stack(steps), axis=0)])
    dates = (ordered[0][0], *(p[1] for p in ordered))
    return Series(dates, values)
