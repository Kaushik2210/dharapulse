"""Exploratory: compare one HyP3 Sentinel-1 pair with the NISAR pairs, segment by segment.

Not a tested module. It needs the HyP3 product extracted under ``data/s1/extracted``
and the output of ``dharapulse analyze``. Both sensors are descending and
right-looking here, so line-of-sight motion is compared directly, with no projection.

Usage: uv run python scripts/crosscheck_s1.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import from_bounds

from dharapulse.alerts.analysis import line_in_crs
from dharapulse.process.pair import reference_to_stable
from dharapulse.process.segments import segment_labels

CORRIDOR = "bengaluru-metro-purple-line"
PRODUCT = "data/s1/extracted/S1DD_20261102T003931_20261114T003931_VVP012_INT80_G_weF_A628"
MARGIN_M = 3000


def mad_spread(values: np.ndarray) -> float:
    return float(1.4826 * np.nanmedian(np.abs(values - np.nanmedian(values))))


def main() -> None:
    with (
        rasterio.open(f"{PRODUCT}_los_disp.tif") as los,
        rasterio.open(f"{PRODUCT}_corr.tif") as coh,
    ):
        line = line_in_crs(Path(f"corridors/{CORRIDOR}.geojson"), los.crs)
        window = (
            from_bounds(
                line[:, 0].min() - MARGIN_M,
                line[:, 1].min() - MARGIN_M,
                line[:, 0].max() + MARGIN_M,
                line[:, 1].max() + MARGIN_M,
                los.transform,
            )
            .round_offsets()
            .round_lengths()
        )
        cm = los.read(1, window=window).astype(float) * 100
        coherence = coh.read(1, window=window).astype(float)
        transform = los.window_transform(window)

    valid = np.isfinite(cm) & (cm != 0) & (coherence >= 0.3)
    labels = segment_labels(line, transform, cm.shape, 500.0, 200.0)
    referenced, offset = reference_to_stable(
        np.where(valid, cm, np.nan), valid, (labels == 0) & valid, 50
    )

    result = json.loads(Path(f"data/alerts/{CORRIDOR}.json").read_text(encoding="utf-8"))
    n_segments = len(result["segments"])
    s1 = np.full(n_segments, np.nan)
    for i in range(n_segments):
        pixels = (labels == i + 1) & valid
        if pixels.sum() >= 5:
            s1[i] = np.median(referenced[pixels])
    nisar = np.array(
        [[np.nan if v is None else v for v in s["step_cm"]] for s in result["segments"]]
    )

    print(f"stable-area offset removed: {offset:.2f} cm")
    print(f"S1: {np.isfinite(s1).sum()} of {n_segments} segments, spread {mad_spread(s1):.2f} cm")
    for k, dates in enumerate(result["pair_dates"]):
        n = nisar[:, k]
        both = np.isfinite(s1) & np.isfinite(n)
        corr = np.corrcoef(s1[both], n[both])[0, 1]
        rms = np.sqrt(np.mean((s1[both] - n[both]) ** 2))
        print(
            f"NISAR {dates['reference']} to {dates['secondary']}: n={both.sum()} "
            f"corr={corr:.2f} rms_diff={rms:.2f} cm spread={mad_spread(n):.2f} cm"
        )
    print("segments 85-88, S1:", np.round(s1[84:88], 2))
    for k in range(2):
        print(f"segments 85-88, NISAR pair {k + 1}:", np.round(nisar[84:88, k], 2))


if __name__ == "__main__":
    main()
