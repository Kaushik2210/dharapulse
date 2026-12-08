"""Corridor segments on the raster grid, and robust per-segment statistics.

The corridor centreline must already be in the raster's metric CRS (GUNW is
UTM). Each pixel within ``buffer_m`` of the line gets the number of the
segment its nearest point on the line falls in, counted along the track from
the first vertex: 1 for [0, L), 2 for [L, 2L), and so on. 0 means outside.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from affine import Affine
from numpy.typing import NDArray


@dataclass(frozen=True)
class SegmentStat:
    segment: int
    n_pixels: int
    n_valid: int
    median_cm: float
    mad_cm: float  # median absolute deviation, unscaled


def segment_labels(
    line_xy: NDArray[np.floating],
    transform: Affine,
    shape: tuple[int, int],
    segment_length_m: float,
    buffer_m: float,
) -> NDArray[np.int32]:
    pts = np.asarray(line_xy, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 2 or len(pts) < 2:
        raise ValueError("line_xy must be an (N, 2) array with N >= 2")
    if segment_length_m <= 0 or buffer_m < 0:
        raise ValueError("segment_length_m must be > 0 and buffer_m >= 0")

    rows, cols = shape
    cc, rr = np.meshgrid(np.arange(cols) + 0.5, np.arange(rows) + 0.5)
    px = transform.a * cc + transform.b * rr + transform.c
    py = transform.d * cc + transform.e * rr + transform.f
    p = np.stack([px.ravel(), py.ravel()], axis=1)  # (P, 2)

    a = pts[:-1]  # (S, 2) piece starts
    ab = pts[1:] - a
    piece_len = np.hypot(ab[:, 0], ab[:, 1])
    keep = piece_len > 0
    a, ab, piece_len = a[keep], ab[keep], piece_len[keep]
    if a.size == 0:
        raise ValueError("line_xy has no length")
    start_along = np.concatenate([[0.0], np.cumsum(piece_len)[:-1]])

    # Projection of every pixel onto every piece, clamped to the piece.
    ap = p[:, None, :] - a[None, :, :]  # (P, S, 2)
    t = np.clip((ap * ab[None]).sum(-1) / (piece_len**2)[None], 0.0, 1.0)
    nearest = a[None] + t[..., None] * ab[None]
    dist = np.hypot(*(p[:, None, :] - nearest).transpose(2, 0, 1))  # (P, S)
    best = np.argmin(dist, axis=1)
    idx = np.arange(len(p))
    d_best = dist[idx, best]
    along = start_along[best] + t[idx, best] * piece_len[best]

    labels = (np.floor(along / segment_length_m).astype(np.int64) + 1).astype(np.int32)
    labels[d_best > buffer_m] = 0
    out: NDArray[np.int32] = labels.reshape(shape)
    return out


def segment_stats(
    los_cm: NDArray[np.floating],
    valid: NDArray[np.bool_],
    labels: NDArray[np.integer],
) -> list[SegmentStat]:
    """Median and MAD of valid pixels per segment, in segment order."""
    los = np.asarray(los_cm, dtype=np.float64)
    ok = np.asarray(valid) & np.isfinite(los)
    lab = np.asarray(labels)
    out: list[SegmentStat] = []
    for seg in np.unique(lab[lab > 0]):
        inside = lab == seg
        vals = los[inside & ok]
        if vals.size:
            med = float(np.median(vals))
            mad = float(np.median(np.abs(vals - med)))
        else:
            med = mad = float("nan")
        out.append(
            SegmentStat(
                segment=int(seg),
                n_pixels=int(inside.sum()),
                n_valid=int(vals.size),
                median_cm=med,
                mad_cm=mad,
            )
        )
    return out
