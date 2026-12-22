"""Write a coarse elevation grid for each analysed corridor to the web app.

Reads only the corridor window of the public Copernicus DEM GLO-30 tiles.

Usage: python scripts/export_terrain.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import rasterio
from rasterio.merge import merge

from dharapulse.process.terrain import block_mean, pad_bbox, tile_names

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "public" / "data"
BUCKET = "https://copernicus-dem-30m.s3.amazonaws.com"
ATTRIBUTION = (
    "Copernicus DEM GLO-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, "
    "provided under COPERNICUS by the European Union and ESA"
)
LONG_SIDE = 240  # cells along the longer side of the box


def main() -> None:
    for web in sorted(OUT.glob("*.json")):
        if web.name.startswith("terrain-"):
            continue
        line = json.loads(web.read_text(encoding="utf-8"))["line"]
        lons, lats = [p[0] for p in line], [p[1] for p in line]
        bbox = pad_bbox((min(lons), min(lats), max(lons), max(lats)), 0.15)
        sources = [rasterio.open(f"/vsicurl/{BUCKET}/{n}/{n}.tif") for n in tile_names(bbox)]
        try:
            mosaic, _ = merge(sources, bounds=bbox, dtype="float64", nodata=np.nan)
        finally:
            for s in sources:
                s.close()
        # Square cells on the ground: a degree of longitude is shorter than one of latitude.
        width = (bbox[2] - bbox[0]) * math.cos(math.radians((bbox[1] + bbox[3]) / 2))
        height = bbox[3] - bbox[1]
        cell = max(width, height) / LONG_SIDE
        nx, ny = max(2, round(width / cell)), max(2, round(height / cell))
        grid = block_mean(mosaic[0], nx, ny)
        if not np.isfinite(grid).all():
            raise SystemExit(f"{web.stem}: elevation has gaps; nothing written")
        doc = {
            "bbox": [round(v, 6) for v in bbox],
            "nx": nx,
            "ny": ny,
            "heights_m": [round(float(v)) for v in grid.ravel()],  # row 0 is north
            "attribution": ATTRIBUTION,
        }
        target = OUT / f"terrain-{web.stem}.json"
        target.write_text(json.dumps(doc, separators=(",", ":")) + "\n", encoding="utf-8")
        print(
            f"{target.name}: {nx}x{ny}, {grid.min():.0f} to {grid.max():.0f} m, "
            f"{target.stat().st_size // 1024} kB"
        )


if __name__ == "__main__":
    main()
