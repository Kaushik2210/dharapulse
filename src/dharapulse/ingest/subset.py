"""Cut a corridor window out of a GUNW HDF5 product and write it as COGs.

The input can be a local path or any file-like object h5py accepts (for
example what ``earthaccess.open`` returns), so a remote ~2 GB granule is read
with HTTP range requests and only the window's chunks are transferred.

Geotransform convention: like MintPy's NISAR reader, the first x coordinate
and the max y coordinate are taken as the grid origin. Whether GUNW
coordinates are pixel centres or edges is not yet confirmed against the
product specification (see docs/data-sources.md, "Not yet verified").
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Any

import h5py
import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform_bounds
from rio_cogeo.cogeo import cog_translate
from rio_cogeo.profiles import cog_profiles

from dharapulse.ingest.layers import (
    DEFAULT_FREQUENCY,
    DEFAULT_RASTER_LAYERS,
    layer_path,
    polarizations_path,
)
from dharapulse.provenance import code_version

BBox = tuple[float, float, float, float]


@dataclass(frozen=True)
class Window:
    row0: int
    row1: int
    col0: int
    col1: int

    @property
    def shape(self) -> tuple[int, int]:
        return (self.row1 - self.row0, self.col1 - self.col0)


@dataclass(frozen=True)
class SubsetResult:
    granule_id: str
    polarization: str
    epsg: int
    window: Window
    files: dict[str, Path]


def pick_polarization(h5: h5py.File, frequency: str = DEFAULT_FREQUENCY) -> str:
    raw = h5[polarizations_path(frequency)][()]
    pols = [p.decode() if isinstance(p, bytes) else str(p) for p in np.atleast_1d(raw)]
    for pol in ("VV", "HH"):
        if pol in pols:
            return pol
    raise ValueError(f"no co-pol layer in product, found {pols}")


def _index_range(coords: np.ndarray, lo: float, hi: float) -> tuple[int, int]:
    """Half-open index range of ``coords`` inside [lo, hi]; works for either sort order."""
    inside = np.flatnonzero((coords >= lo) & (coords <= hi))
    if inside.size == 0:
        raise ValueError("bbox does not intersect this granule")
    return int(inside.min()), int(inside.max()) + 1


def compute_window(x: np.ndarray, y: np.ndarray, bbox_native: BBox) -> Window:
    w, s, e, n = bbox_native
    c0, c1 = _index_range(x, w, e)
    r0, r1 = _index_range(y, s, n)
    return Window(r0, r1, c0, c1)


def _read_text(h5: h5py.File, path: str) -> str:
    if path not in h5:
        return ""
    raw = h5[path][()]
    return raw.decode() if isinstance(raw, bytes) else str(raw)


def subset_gunw(
    source: str | Path | IO[bytes],
    bbox_lonlat: BBox,
    out_dir: Path,
    granule_id: str,
    *,
    layers: Sequence[str] = DEFAULT_RASTER_LAYERS,
    polarization: str | None = None,
    frequency: str = DEFAULT_FREQUENCY,
) -> SubsetResult:
    """Write one COG per layer for the part of the granule inside ``bbox_lonlat``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with h5py.File(source, "r") as h5:
        pol = polarization or pick_polarization(h5, frequency)
        epsg = int(h5[layer_path("projection", pol, frequency)][()])
        x = h5[layer_path("xCoordinates", pol, frequency)][()]
        y = h5[layer_path("yCoordinates", pol, frequency)][()]
        dx = float(h5[layer_path("xCoordinateSpacing", pol, frequency)][()])
        dy = float(h5[layer_path("yCoordinateSpacing", pol, frequency)][()])

        bbox_native = transform_bounds("EPSG:4326", f"EPSG:{epsg}", *bbox_lonlat, densify_pts=21)
        win = compute_window(x, y, bbox_native)
        xs, ys = x[win.col0 : win.col1], y[win.row0 : win.row1]
        # x/y are pixel centres (D-102272, CF dimension scales); the COG wants the
        # outer corner of the top-left pixel.
        transform = from_origin(
            float(xs.min()) - abs(dx) / 2, float(ys.max()) + abs(dy) / 2, abs(dx), abs(dy)
        )
        flip_rows = dy > 0  # rasters are written north-up

        versions = {
            "product_version": _read_text(h5, "/science/LSAR/identification/productVersion"),
            "product_specification_version": _read_text(
                h5, "/science/LSAR/identification/productSpecificationVersion"
            ),
        }

        files: dict[str, Path] = {}
        for layer in layers:
            ds = h5[layer_path(layer, pol, frequency)]
            data = ds[win.row0 : win.row1, win.col0 : win.col1]
            if flip_rows:
                data = data[::-1]
            nodata = _nodata_for(ds, data)
            tags = {
                "granule_id": granule_id,
                "hdf5_path": ds.name,
                "polarization": pol,
                "dharapulse_version": code_version(),
                **{k: v for k, v in versions.items() if v},
            }
            path = out_dir / f"{granule_id}__{layer}.tif"
            _write_cog(path, data, epsg, transform, nodata, tags)
            files[layer] = path
    return SubsetResult(granule_id, pol, epsg, win, files)


def _nodata_for(ds: Any, data: np.ndarray) -> float | int | None:
    fill = ds.attrs.get("_FillValue")
    if fill is not None:
        return np.asarray(fill).item()  # type: ignore[no-any-return]
    if np.issubdtype(data.dtype, np.floating):
        return float("nan")
    return None


def _write_cog(
    path: Path,
    data: np.ndarray,
    epsg: int,
    transform: Any,
    nodata: float | int | None,
    tags: dict[str, str],
) -> None:
    tmp = path.with_suffix(".tmp.tif")
    profile = {
        "driver": "GTiff",
        "height": data.shape[0],
        "width": data.shape[1],
        "count": 1,
        "dtype": data.dtype.name,
        "crs": f"EPSG:{epsg}",
        "transform": transform,
        "nodata": nodata,
    }
    with rasterio.open(tmp, "w", **profile) as dst:
        dst.write(data, 1)
        dst.update_tags(**tags)
    profile_cog = cog_profiles.get("deflate")  # type: ignore[no-untyped-call]
    cog_translate(tmp, path, profile_cog, quiet=True, additional_cog_metadata=tags)
    tmp.unlink()
