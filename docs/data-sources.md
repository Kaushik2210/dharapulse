# Data sources

What DharaPulse reads, how, and what I have actually checked. Anything not in
the "Verified" tables is an assumption and is treated as one in code.

Last full check: **2026-12-08**.

## NISAR L2 GUNW (primary)

Geocoded Unwrapped Interferogram, one product per 12-day nearest-neighbour pair.

### Verified

| Fact | Value | How it was checked |
|---|---|---|
| Product | GUNW, L2, geocoded to UTM / polar stereographic | [nisar-docs GUNW page](https://nisar-docs.asf.alaska.edu/gunw/) |
| Unwrapped phase posting | 80 m (wrapped interferogram 20 m) | same |
| Pairs | co-pol (HH or VV) nearest-neighbour 12-day only, frequency A only | same |
| Ionosphere | phase screen is *included* but **not applied**; I subtract it | same |
| Troposphere, solid Earth tide | look-up tables included, **not removed** | same |
| asf_search dataset | `asf_search.DATASET.NISAR` (`"NISAR"`), also `NISAR_SCIENCE_PRODUCTS` | asf_search 14.1.1 source, [DATASET.py](https://github.com/asfadmin/Discovery-asf_search/blob/master/asf_search/constants/DATASET.py) |
| asf_search product level | `processingLevel="GUNW"`; `PRODUCT_TYPE` also has `GUNW_STD`, `GUNW_UNW`, `GUNW_CON`, `GUNW_AMP` | asf_search 14.1.1 `PRODUCT_TYPE` |
| Search needs login | no | live query, Bengaluru bbox, 2026-12-08 |
| Granule size | ~2.28 to 2.36 GB per `.h5` | live query `bytes` field |
| Download host | `https://nisar.asf.earthdatacloud.nasa.gov/NISAR/L2_L_GUNW/...` | live query `url` field |
| Scene name | `NISAR_L2_<stream>_GUNW_<cycle>_<path>_<A/D>_<frame>_..._<refStart>_<refStop>_<secStart>_<secStop>_...` | live query |
| Streams | `PR` (production) and `UR` (urgent response) can both exist for one pair | live query (2026-10-17 pair, path 77) |
| Tracks over Bengaluru | path 12 frame 8 ASC, path 84 frame 8 ASC, path 77 frame 82 DESC | live query |
| Companion files | `_QA_REPORT.pdf`, `_QA_STATS.h5`, `_QA_SUMMARY.csv`, `.h5.iso.xml`, `.rc.yaml`, browse PNG/KML | live query `bytes` field |

### HDF5 layout (verified against MintPy's NISAR reader)

Source: [`insarlab/MintPy` `src/mintpy/prep_nisar.py`](https://github.com/insarlab/MintPy/blob/main/src/mintpy/prep_nisar.py)
on `main`, read 2026-12-08. Root for frequency A:
`/science/LSAR/GUNW/grids/frequencyA/unwrappedInterferogram`

| Layer | Path under root |
|---|---|
| unwrapped phase (rad) | `<POL>/unwrappedPhase` |
| coherence | `<POL>/coherenceMagnitude` |
| connected components | `<POL>/connectedComponents` |
| ionosphere phase screen | `<POL>/ionospherePhaseScreen` |
| x / y coordinates | `<POL>/xCoordinates`, `<POL>/yCoordinates` |
| EPSG code | `<POL>/projection` (integer scalar) |
| pixel spacing | `<POL>/xCoordinateSpacing`, `<POL>/yCoordinateSpacing` |
| product mask | `mask` (water and subswath bits, shared) |
| polarizations | `/science/LSAR/GUNW/grids/frequencyA/listOfPolarizations` |
| reference start time | `/science/LSAR/identification/referenceZeroDopplerStartTime` |
| pass direction | `/science/LSAR/identification/orbitPassDirection` |

These are the only paths in `src/dharapulse/ingest/layers.py`. Asking for
any other layer raises an error until it is verified and added here.

### Verified on 2026-12-09

- **Pixel registration.** `xCoordinates` / `yCoordinates` are pixel centres:
  the [L2 GUNW product specification](https://nisar.asf.earthdatacloud.nasa.gov/NISAR-SAMPLE-DATA/DOCS/NISAR_D-102272_RevE_NASA_SDS_Product_Specification_L2_GUNW_Nov8_2024_w-sigs.pdf)
  says each element is the grid location at the centre of the pixel. My COGs
  were 40 m off (corner placed at the first centre) until `9ca8cd1`; they now
  put the corner half a pixel west and north. Real granules have centres on
  multiples of 80 m, so corners land on 40 m offsets.
- **Phase sign.** The spec does not state it, so I read the ISCE3 source that
  produces the product (`cxx/isce3/signal/Crossmul.cpp`): the interferogram is
  reference times conj(secondary), and flattening removes
  exp(-j 4 pi dr / wavelength) with dr the secondary minus reference range.
  Phase therefore grows with range, and `PHASE_SIGN = -1` gives positive LOS
  toward the satellite. Still to do: confirm on a pair over a known
  subsidence area before any alert relies on it.

### Not yet verified


- **Centre frequency.** 1.2575 GHz is hard-coded. Read it from the granule
  metadata once the dataset path is confirmed.
- **Ionosphere uncertainty layer name.** The docs mention it; I have not
  confirmed its dataset name, so it is not read.
- **Range reads over HTTPS.** `earthaccess.open` + h5py should transfer only
  the chunks a window touches. Not measured yet (needs a login). Phase 1
  follow-up: log bytes transferred per subset.
- **MintPy release.** `prep_nisar.py` changed on `main` after the latest
  release (v1.6.4, 2026-07-25). Phase 2 must pin a commit or a newer release.

### Archive constraints (from the project brief, encoded in `ingest/archive.py`)

- Validated archive starts **2026-10-21**. Pairs whose *reference* date is
  earlier are dropped, because ASF returns any pair that overlaps the window.
- Permanent gap **2026-07-27 to 2026-08-10**.
- The backlog is still arriving through end of 2026, so time series are short.

## Earthdata Login (needed to read NISAR data, and for HyP3)

Not needed to search. Needed to read any `.h5`.

1. Register at <https://urs.earthdata.nasa.gov/users/new>.
2. Profile, "Generate Token". Put it in `.env` as `EARTHDATA_TOKEN=...`
   (earthaccess 0.17 reads this variable), or set `EARTHDATA_USERNAME` and
   `EARTHDATA_PASSWORD`, or add to `~/.netrc` (`_netrc` on Windows):
   `machine urs.earthdata.nasa.gov login <user> password <pass>`.
3. NISAR data on ASF needs no extra EULA as far as I can tell; if the first
   read returns 401 with a redirect to an application approval page, approve
   "ASF" / "NISAR" under Profile, Authorized Apps.

`dharapulse fetch` checks for one of these before doing any network work and
prints these steps if none is found. Secrets are never logged.

## Sentinel-1 baseline via ASF HyP3 (Phase 2)

`dharapulse baseline --corridor <id>` (code in `ingest/s1.py`,
`ingest/hyp3.py`, `hyp3_sdk` 7.7.8). It is a **dry run unless `--submit`**
is given, because HyP3 jobs spend monthly processing credits.

### Verified (live ASF search, 2026-12-08)

- Over the Purple Line bbox, Sentinel-1 has **one track**: S1D, relative
  orbit 165, descending, frame 549, every 12 days. Latest scene listed:
  2026-11-14.
- ASF can list the same acquisition twice (2026-11-02 appears with two
  product ids). Scenes are collapsed per track and day, keeping the higher
  product id.
- With a 3-day tolerance one of the nine NISAR pair dates gets a Sentinel-1
  partner; with 6 days, two. See [ADR 0005](decisions/0005-s1-baseline-matching.md).

### How a baseline job is defined

- Each NISAR pair date gets the nearest Sentinel-1 scene on one track within
  the tolerance. Tracks and frames are never mixed.
- When several NISAR pairs land on the same Sentinel-1 pair, only the closest
  is kept.
- Options are fixed (`INSAR_OPTIONS`): 20x4 looks (about 80 m, like GUNW),
  displacement maps, look vectors, incidence map, water mask.
- Job names are stable (`dp-<corridor>-p<path>-<ref>-<sec>`); a rerun finds
  the existing job and does not submit again.

### Not yet verified

- Credit cost per job and the account's remaining credits (`HyP3.costs()`,
  `check_credits()` need a login). The plan is to print both before any
  `--submit` run.
- Nothing has been submitted or downloaded yet.

## OpenStreetMap via Overpass (Phase 3)

Checked 2026-12-08: the Purple Line route relation is
[7841331](https://www.openstreetmap.org/relation/7841331) (Challaghatta to
Whitefield) with reverse 1798771; tags `route=subway`,
`network=Namma Metro`, `ref=Purple`. OSM data is ODbL; output that contains
OSM geometry must carry the attribution.

`dharapulse geometry --corridor <id>` runs the corridor's `osm_query`, takes the
lowest-id direction (1798771, stored Whitefield to Challaghatta), flips and
joins its ways into one line (any join gap over 50 m is an error) and writes
`corridors/<id>.geojson` with the stops and the attribution. Fetched
2026-12-09: 53 ways, 43.5 km, 37 stops. Segment 1 starts at Whitefield.

Konkan Railway (`konkan-railway-chiplun-ratnagiri`) is different: relation
337228 is the whole 700 km line as about 730 loose ways, so the query takes the
running-line ways in the section (`railway=rail`, no `service` tag) and the
command joins them by shared end nodes, failing on any branch or break.
Fetched 2026-12-09: 123 ways, 102.9 km from 16.94 N to 17.60 N, no stops (the
relation has none). Tunnels are mapped with few nodes, so segment positions
inside the Karbude tunnel (a single 6.5 km straight chord) are approximate; the
ground above a tunnel carries no information about it anyway.

## Bhoonidhi (optional, ISRO)

[Bhoonidhi](https://bhoonidhi.nrsc.gov.in/) hosts NISAR documentation,
including the [Product Format Document v1.2.1](https://bhoonidhi.nrsc.gov.in/NISAR/NISAR_Data_Product_Format_Document_V1.2.1_digisigned.pdf).
I have not checked whether it serves GUNW granules by API, so there is no
adapter. Registration is at the Bhoonidhi portal if we add one later.

## Copernicus DEM GLO-30 (terrain view only)

Public bucket `copernicus-dem-30m` on AWS, no login. One-degree tiles named by
their south-west corner. `scripts/export_terrain.py` reads only the corridor
window and writes a coarse grid to `web/public/data/`. It is used for drawing,
never for the displacement analysis.
