# DharaPulse

[![ci](https://github.com/Kaushik2210/dharapulse/actions/workflows/ci.yml/badge.svg)](https://github.com/Kaushik2210/dharapulse/actions/workflows/ci.yml)
![status](https://img.shields.io/badge/status-phase%201%20of%205-d4ff00)
![alerts](https://img.shields.io/badge/alerts-not%20yet%20produced-ff2e88)
![licence](https://img.shields.io/badge/licence-Apache--2.0-f2f2ec)

Open, corridor-aware ground-motion alerts for Indian rail, metro, highway
and dam corridors, from NASA-ISRO **NISAR** L-band radar with a
**Sentinel-1** baseline.

DharaPulse polls for new NISAR L2 GUNW interferograms over India, reads only
the corridor window of each ~2.3 GB granule, builds displacement time
series, clips them to OpenStreetMap corridors, and raises an alert only when
consecutive 12-day pairs agree. Output: an immersive 3D web view and a
one-page PDF evidence sheet per corridor segment.

> **An alert means "anomalous displacement detected, needs expert review".**
> DharaPulse does not judge whether a structure is safe.

## What is different

- **Corridor-aware**: displacement is evaluated per OSM segment, not per pixel.
- **Consistency gate**: one noisy pair never alerts on its own.
- **NISAR vs Sentinel-1** side by side for every corridor.
- **Evidence-carrying**: every alert names its granules, processing
  version, thresholds and code version.

## Status, honestly

Working today:

- `dharapulse search --corridor <id>` lists validated NISAR GUNW pairs over a corridor (live ASF catalogue, no login).
- `dharapulse fetch --corridor <id>` subsets the needed layers of remote granules into tagged COGs (needs Earthdata Login; tested on synthetic files, **not yet on a real granule**).
- `dharapulse geometry --corridor <id>` saves the corridor centreline and stops from OpenStreetMap as GeoJSON (ODbL, attribution kept in the file).
- `dharapulse analyze --corridor <id> --track <path>` runs the consistency gate on the fetched pairs of one track and writes alerts with their evidence (granule ids, stream, product version, thresholds, code version, COG paths) as JSON.
- `dharapulse baseline --corridor <id>` matches Sentinel-1 pairs to the NISAR pair dates and, with `--submit`, queues HyP3 InSAR jobs (dry run by default; submitting needs Earthdata Login and spends HyP3 credits).
- One corridor: Bengaluru Namma Metro Purple Line.
- Web shell with the design tokens.

Not built yet: time series, Sentinel-1 baseline, alerts, API, 3D views, PDF.

## Limitations you should know

- **80 m pixels.** Corridor-scale monitoring, not single-pillar.
- **Short history.** Validated NISAR data starts 21 Oct 2026; the backlog arrives through end of 2026. There is a permanent gap from 27 Jul to 10 Aug 2026.
- **12-day pairs only.** GUNW is nearest-neighbour pairs.
- **Ionosphere is only partly removed.** I subtract the product's phase screen; what it misses, and the troposphere, stay in the signal.
- **L-band is not uniformly better than C-band.** Both are shown, with uncertainty.

## Quick start

```bash
uv sync
uv run dharapulse search --corridor bengaluru-metro-purple-line
uv run dharapulse fetch --corridor bengaluru-metro-purple-line --dry-run
uv run dharapulse geometry --corridor bengaluru-metro-purple-line
uv run dharapulse baseline --corridor bengaluru-metro-purple-line
uv run pytest
```

To actually fetch, set up Earthdata Login: see [docs/data-sources.md](docs/data-sources.md#earthdata-login-needed-to-read-nisar-data-and-for-hyp3).
Database (Phase 2+): `cp .env.example .env`, then `docker compose up -d`.

Web: see [web/README.md](web/README.md).

## Add a corridor

One YAML file per corridor in [`corridors/`](corridors/), validated against
[`corridors/_schema.json`](corridors/_schema.json). Tests check every file.

## Roadmap

- [x] Phase 0: repo, tooling, CI, verified data-source notes, web shell
- [x] Phase 1: search, remote subset to COG, CLI, first corridor
- [x] Phase 2: phase to displacement, time series (own chain of pairs; MintPy not pinned yet), HyP3 Sentinel-1 baseline
- [ ] Phase 3: Overpass corridors, segment stats, consistency gate, evidence done; backtests wait for a cited known event (thresholds are placeholders)
- [ ] Phase 4: FastAPI done (not yet run live under uvicorn); 3D fringe hero and ribbon done, terrain and the other effects not started
- [ ] Phase 5: PDF evidence sheet and accessible table view done; performance pass in progress; v0.1.0 not tagged

## Docs

[Data sources](docs/data-sources.md) ·
[Architecture](docs/architecture.md) ·
[Alert logic](docs/alert-logic.md) ·
[Design system](docs/design-system.md) ·
[Decisions](docs/decisions/) ·
[Progress](docs/progress.md)

## Licence

Apache-2.0. Data: NASA/JPL and ISRO (NISAR), ESA Copernicus (Sentinel-1),
© OpenStreetMap contributors (ODbL).

## API

Read-only, served from the committed corridors and the last `analyze` output:

```
uv run uvicorn dharapulse.api.app:create_app --factory
```

`GET /corridors`, `/corridors/{id}`, `/corridors/{id}/geometry`, `/corridors/{id}/alerts`. Alert responses always carry the wording "anomalous displacement detected, needs expert review".
