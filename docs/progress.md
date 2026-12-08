# Progress log

One line per working session.

- 2026-12-08: Phase 0 and Phase 1. Repo, tooling, CI, docs. Verified NISAR GUNW search and HDF5 paths; `dharapulse search|fetch` works; first corridor (Purple Line); web shell with tokens.
- 2026-12-08: Web shell rebuilt in the fringe-as-ruler direction: GLSL fringe hero on a synthetic field (real pair dates), crosshair probe, depth ruler, pair stepper, table view, editorial sections. Field math unit-tested with node:test; tests run in CI. Reduced-motion branch not yet checked in a real browser setting.
- 2026-12-08: Phase 2 started. Pair processing core (phase to LOS, coherence and component mask, stable-area reference) and corridor segment labels with median/MAD stats, all test-first on synthetic grids. Phase sign marked unverified. uv_build allowed up to 0.13. Real fetch still waits on Earthdata credentials.
- 2026-12-08: Sentinel-1 baseline: hyp3_sdk added; S1 scene search and per-track date matching with dedupe; idempotent HyP3 submission behind an interface; `dharapulse baseline` (dry run by default). Live check: one S1 track over Bengaluru, 1 to 2 of 9 NISAR pairs get a partner. Nothing submitted yet.
