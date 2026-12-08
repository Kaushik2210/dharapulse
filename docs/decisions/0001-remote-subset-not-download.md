# 0001: Subset remote granules instead of downloading them

Date: 2026-12-08. Status: accepted.

## Context

Each NISAR GUNW `.h5` is about 2.3 GB (measured from the ASF catalogue).
A corridor window is a few hundred pixels of an 80 m grid. Three tracks
cover Bengaluru, each with a new pair every 12 days.

## Decision

Open granules with `earthaccess.open` (authenticated HTTPS, fsspec file
objects) and read the window with h5py slicing. Write each layer as a
deflate COG, tagged with its provenance.

## Consequences

- Bandwidth scales with corridor size, not granule size.
- Reads depend on the HDF5 chunk layout; if chunks are large, a small
  window can still pull a lot. To be measured on the first real fetch.
- Running in AWS us-west-2 could use direct S3 later; not needed now.
