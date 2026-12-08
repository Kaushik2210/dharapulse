"""HDF5 dataset paths inside a NISAR L2 GUNW product.

Verified on 2026-12-08 against MintPy's NISAR reader
(insarlab/MintPy, src/mintpy/prep_nisar.py on main). See docs/data-sources.md.
Only layers DharaPulse actually uses are listed. Anything not listed here is
unverified and must be checked before it is added.
"""

from __future__ import annotations

from typing import Final

GUNW_ROOT: Final = "/science/LSAR/GUNW"
IDENTIFICATION: Final = "/science/LSAR/identification"

#: GUNW is only generated for frequency A (docs: nisar-docs.asf.alaska.edu/gunw).
DEFAULT_FREQUENCY: Final = "frequencyA"

#: Layers that live under .../unwrappedInterferogram/<POL>/
POL_LAYERS: Final = {
    "unwrappedPhase",
    "coherenceMagnitude",
    "connectedComponents",
    "ionospherePhaseScreen",
    "xCoordinates",
    "yCoordinates",
    "projection",
    "xCoordinateSpacing",
    "yCoordinateSpacing",
}

#: Raster layers DharaPulse subsets by default (the coordinate vectors are read separately).
DEFAULT_RASTER_LAYERS: Final = (
    "unwrappedPhase",
    "coherenceMagnitude",
    "connectedComponents",
    "ionospherePhaseScreen",
)

#: Identification fields used for provenance.
IDENTIFICATION_FIELDS: Final = {
    "orbit_direction": f"{IDENTIFICATION}/orbitPassDirection",
    "mission": f"{IDENTIFICATION}/missionId",
    "reference_start": f"{IDENTIFICATION}/referenceZeroDopplerStartTime",
    "reference_end": f"{IDENTIFICATION}/referenceZeroDopplerEndTime",
}


def unwrapped_root(frequency: str = DEFAULT_FREQUENCY) -> str:
    return f"{GUNW_ROOT}/grids/{frequency}/unwrappedInterferogram"


def polarizations_path(frequency: str = DEFAULT_FREQUENCY) -> str:
    return f"{GUNW_ROOT}/grids/{frequency}/listOfPolarizations"


def mask_path(frequency: str = DEFAULT_FREQUENCY) -> str:
    """Product-level mask (water / subswath bits), shared by all polarizations."""
    return f"{unwrapped_root(frequency)}/mask"


def layer_path(layer: str, pol: str, frequency: str = DEFAULT_FREQUENCY) -> str:
    """Full HDF5 path of a per-polarization layer.

    Raises ``KeyError`` for layers that have not been verified.
    """
    if layer not in POL_LAYERS:
        raise KeyError(f"unverified GUNW layer {layer!r}; see docs/data-sources.md")
    if pol not in {"HH", "VV"}:
        raise ValueError(f"GUNW is co-pol only (HH or VV), got {pol!r}")
    return f"{unwrapped_root(frequency)}/{pol}/{layer}"
