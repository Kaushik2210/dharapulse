"""Elevation grid for the terrain view, from Copernicus DEM GLO-30 tiles."""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray

Bbox = tuple[float, float, float, float]  # west, south, east, north


def tile_names(bbox: Bbox) -> list[str]:
    """Names of the one-degree tiles that cover the box (north-east quadrant only)."""
    west, south, east, north = bbox
    if west < 0 or south < 0:
        raise ValueError("only north and east coordinates are supported")
    return [
        f"Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM"
        for lat in range(math.floor(south), math.floor(north) + 1)
        for lon in range(math.floor(west), math.floor(east) + 1)
    ]


def pad_bbox(bbox: Bbox, fraction: float) -> Bbox:
    west, south, east, north = bbox
    dx, dy = (east - west) * fraction, (north - south) * fraction
    return west - dx, south - dy, east + dx, north + dy


def block_mean(a: NDArray[np.float64], nx: int, ny: int) -> NDArray[np.float64]:
    """Downsample to (ny, nx) by averaging blocks, ignoring NaN."""
    rows = np.linspace(0, a.shape[0], ny + 1).astype(int)
    cols = np.linspace(0, a.shape[1], nx + 1).astype(int)
    out = np.full((ny, nx), np.nan)
    for j in range(ny):
        for i in range(nx):
            block = a[rows[j] : rows[j + 1], cols[i] : cols[i + 1]]
            good = block[np.isfinite(block)]
            if good.size:
                out[j, i] = good.mean()
    return out
