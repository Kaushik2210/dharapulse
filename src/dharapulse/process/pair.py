"""Per-pair processing: unwrapped phase to line-of-sight displacement, pixel
masking and referencing to a stable area. Steps 1 to 3 of docs/alert-logic.md.

All arrays are in the GUNW grid (80 m, UTM). Nothing here reads files.
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray

SPEED_OF_LIGHT_M_S = 299_792_458.0
L_BAND_CENTER_HZ = 1.2575e9  # NISAR L-band, frequencyA
WAVELENGTH_CM = SPEED_OF_LIGHT_M_S / L_BAND_CENTER_HZ * 100.0
CM_PER_FRINGE = WAVELENGTH_CM / 2.0

# d_los = PHASE_SIGN * wavelength / (4 pi) * phase, with positive d meaning
# motion toward the satellite. Checked in the ISCE3 source that makes NISAR
# products (signal/Crossmul.cpp): the interferogram is reference * conj(secondary)
# and flattening removes exp(-j 4 pi dr / wavelength), dr = secondary minus
# reference range, so phase grows with range and the sign is -1. The product
# spec does not state it. Not yet checked against known ground motion.
PHASE_SIGN = -1.0

FloatArray = NDArray[np.floating]
BoolArray = NDArray[np.bool_]


class StableReferenceError(ValueError):
    """Too few usable pixels in the stable reference area."""


def correct_ionosphere(
    unwrapped_phase: FloatArray, ionosphere_phase_screen: FloatArray
) -> NDArray[np.float64]:
    """Remove the GUNW ionosphere screen (radians, same grid) from the unwrapped phase.

    The product ships the screen but does not apply it. Subtraction was checked on a
    real Bengaluru pair: the two layers correlate at 0.98 and the 12-day LOS spread
    drops from about 15 cm to about 3 cm. A pixel missing either layer becomes NaN.
    """
    phase = np.asarray(unwrapped_phase, dtype=np.float64)
    iono = np.asarray(ionosphere_phase_screen, dtype=np.float64)
    if phase.shape != iono.shape:
        raise ValueError(f"ionosphere grid {iono.shape} does not match phase grid {phase.shape}")
    return phase - iono


def los_displacement_cm(
    unwrapped_phase: FloatArray,
    wavelength_cm: float = WAVELENGTH_CM,
    sign: float = PHASE_SIGN,
) -> NDArray[np.float64]:
    """Line-of-sight displacement in cm; NaN stays NaN."""
    phase = np.asarray(unwrapped_phase, dtype=np.float64)
    return sign * wavelength_cm / (4.0 * math.pi) * phase


def valid_mask(
    coherence: FloatArray,
    connected_components: NDArray[np.integer],
    coherence_floor: float,
) -> BoolArray:
    """Pixels coherent enough and inside the largest connected component.

    Component 0 means "not unwrapped" and is never kept. Unwrapping is only
    self-consistent inside one component, so the others are dropped rather
    than guessed at.
    """
    cc = np.asarray(connected_components)
    labels, counts = np.unique(cc[cc > 0], return_counts=True)
    if labels.size == 0:
        return np.zeros(cc.shape, dtype=bool)
    main = labels[np.argmax(counts)]
    coh = np.asarray(coherence, dtype=np.float64)
    with np.errstate(invalid="ignore"):
        coherent = np.isfinite(coh) & (coh >= coherence_floor)
    mask: BoolArray = coherent & (cc == main)
    return mask


def reference_to_stable(
    los_cm: FloatArray,
    valid: BoolArray,
    stable: BoolArray,
    min_pixels: int,
) -> tuple[NDArray[np.float64], float]:
    """Subtract the median of valid stable-area pixels.

    Returns the referenced field and the offset removed. Refuses to guess when
    the stable area has fewer than ``min_pixels`` usable pixels.
    """
    los = np.asarray(los_cm, dtype=np.float64)
    pick = np.asarray(valid) & np.asarray(stable) & np.isfinite(los)
    n = int(pick.sum())
    if n < min_pixels:
        raise StableReferenceError(
            f"only {n} usable stable-area pixels (need {min_pixels}); "
            "widen the reference area or lower the coherence floor"
        )
    offset = float(np.median(los[pick]))
    return los - offset, offset
