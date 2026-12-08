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
| Ionosphere | phase screen is *included* but **not applied** | same |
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

### Not yet verified

- **Pixel registration.** Whether `xCoordinates` / `yCoordinates` are pixel
  centres or edges. I follow MintPy (first x, max y as origin). Check against
  the [L2 GUNW product specification](https://nisar.asf.earthdatacloud.nasa.gov/NISAR-SAMPLE-DATA/DOCS/NISAR_D-102272_RevE_NASA_SDS_Product_Specification_L2_GUNW_Nov8_2024_w-sigs.pdf)
  on the first real granule. Worst case is a 40 m shift.
- **Phase sign.** `process/pair.py` uses `PHASE_SIGN = -1` (ISCE3 habit:
  phase grows with range, so positive LOS means toward the satellite). The
  ASF user guide does not state it. Check the product spec, then confirm on a
  real pair over a known subsidence area before any alert uses it.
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

Planned, not yet coded. HyP3 uses the same Earthdata Login and spends
monthly processing credits. The code will print a credit estimate and stop
before submitting anything. To check: current credit costs per job type and
the `hyp3_sdk` API (`HyP3.submit_insar_job` arguments). Note: `hyp3_sdk` is
not on the approved dependency list yet.

## OpenStreetMap via Overpass (Phase 3)

Checked 2026-12-08: the Purple Line route relation is
[7841331](https://www.openstreetmap.org/relation/7841331) (Challaghatta to
Whitefield) with reverse 1798771; tags `route=subway`,
`network=Namma Metro`, `ref=Purple`. OSM data is ODbL; output that contains
OSM geometry must carry the attribution.

## Bhoonidhi (optional, ISRO)

[Bhoonidhi](https://bhoonidhi.nrsc.gov.in/) hosts NISAR documentation,
including the [Product Format Document v1.2.1](https://bhoonidhi.nrsc.gov.in/NISAR/NISAR_Data_Product_Format_Document_V1.2.1_digisigned.pdf).
I have not checked whether it serves GUNW granules by API, so there is no
adapter. Registration is at the Bhoonidhi portal if we add one later.
