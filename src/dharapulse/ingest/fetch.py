"""Open remote GUNW granules lazily and subset them for a corridor.

``earthaccess.open`` returns fsspec file objects backed by authenticated
HTTPS range requests, so h5py only pulls the chunks a window touches
instead of the whole ~2.3 GB file.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import IO, Any

from dharapulse.ingest.auth import CredentialProvider, require_credentials
from dharapulse.ingest.layers import DEFAULT_RASTER_LAYERS
from dharapulse.ingest.search import GunwGranule
from dharapulse.ingest.subset import BBox, SubsetResult, subset_gunw

Opener = Callable[[GunwGranule], Any]


@contextmanager
def earthaccess_opener(provider: CredentialProvider | None = None) -> Iterator[Opener]:
    source = require_credentials(provider)
    import earthaccess

    earthaccess.login(strategy=source.earthaccess_strategy)

    def _open(granule: GunwGranule) -> IO[bytes]:
        (handle,) = earthaccess.open([granule.url], show_progress=False)
        return handle  # type: ignore[no-any-return]

    yield _open


def fetch_subsets(
    granules: Sequence[GunwGranule],
    bbox_lonlat: BBox,
    out_dir: Path,
    opener: Opener,
    *,
    layers: Sequence[str] = DEFAULT_RASTER_LAYERS,
) -> list[SubsetResult]:
    results = []
    for g in granules:
        handle = opener(g)
        try:
            results.append(
                subset_gunw(
                    handle, bbox_lonlat, out_dir / g.scene_name, g.scene_name, layers=layers
                )
            )
        finally:
            close = getattr(handle, "close", None)
            if close is not None:
                close()
    return results
