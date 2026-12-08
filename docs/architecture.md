# Architecture

```
            asf_search (no login)            earthaccess (Earthdata Login)
                   |                                   |
 corridors/*.yaml -+-> ingest/search.py --granules--> ingest/fetch.py
                                                       |  HTTPS range reads
                                                       v
                                               ingest/subset.py --> COGs per layer
                                                       |              (tagged with granule id,
                                                       v               HDF5 path, code version)
                         process/ (Phase 2): phase -> LOS displacement, MintPy time series,
                                             HyP3 Sentinel-1 baseline
                                                       |
                         corridors/ (Phase 3): Overpass line -> buffered segments
                                                       |
                         alerts/ (Phase 3): per-segment stats -> consistency gate -> evidence
                                                       |
                         api/ (Phase 4): FastAPI  ----->  web/ (Next.js + react-three-fiber)
                         report/ (Phase 5): one-page PDF evidence sheet per segment
```

## Principles

- **Never download a whole granule.** GUNW files are ~2.3 GB. We open them
  remotely and read only the corridor window.
- **Corridor, not pixel.** The unit of alerting is an OSM segment of
  `segment_length_m`, buffered by `buffer_m`. A pixel is 80 m, so a segment
  is never shorter than three pixels.
- **Provenance travels with data.** Every COG carries its granule id, HDF5
  path and code version as GeoTIFF tags. Alerts will reference those files.
- **Constraints are code.** Archive dates, pair length and verified layer
  paths are constants with tests, not comments.
- **Interfaces at the edges.** Search takes an injectable `search_fn`,
  fetching takes an `opener`, credentials sit behind `CredentialProvider`, so
  tests replay recorded responses and never need secrets.

## Storage (Phase 2 onward)

PostgreSQL + PostGIS (see `docker-compose.yml`) for pairs, segments, samples
and alerts. Rasters stay as COGs on disk under `DHARAPULSE_DATA_DIR`.
