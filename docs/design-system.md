# Design system

**The fringe is the ruler** ([ADR 0004](decisions/0004-fringe-is-the-ruler.md)).
Interferogram fringes are the visual language, and each fringe is about
11.9 cm of line-of-sight motion. Every banded surface is real or labelled
synthetic phase with its scale shown. Chrome stays quiet; the measurement is
the spectacle. The Phase 0 shell's hazard stripes, stickers and outlined
numerals are being retired.

## Tokens

All values live in [`web/styles/tokens.css`](../web/styles/tokens.css).
Components use the semantic aliases (`--dp-accent`, `--dp-alert`,
`--dp-sensor-nisar`, `--dp-sensor-s1`), not the raw palette.

| Token | Hex | Role | Contrast on `--dp-bg` |
|---|---|---|---|
| `--dp-bg` | `#0a0a0b` | base | — |
| `--dp-ink` | `#f2f2ec` | primary text | 17.6:1 |
| `--dp-ink-muted` | `#a9a9a1` | body copy | 8.4:1 |
| `--dp-ink-faint` | `#6e6e68` | decoration, large text only | 3.9:1 |
| `--dp-volt` | `#d4ff00` | accent, focus ring | 17.1:1 |
| `--dp-magenta` | `#ff2e88` | alerts only | 5.7:1 |
| `--dp-cyan` | `#00e5ff` | NISAR (L-band) | 12.9:1 |
| `--dp-amber` | `#ffb000` | Sentinel-1 (C-band) | 10.8:1 |

Magenta is reserved for alerts. Cyan always means NISAR, amber always means
Sentinel-1, everywhere, including the PDF.

Type: Anybody (display, width axis 50 to 150%), Space Grotesk (body),
JetBrains Mono (data). All self-hosted variable fonts via `@fontsource-variable`.

## Signature effects (build order)

| # | Component | Phase | Status |
|---|---|---|---|
| 1 | `WarpTerrain` | 4 | first version done on `/map`: Copernicus elevation as a static low-poly mesh, corridor draped on it; no warp animation |
| 2 | `FringeShader` | 4 | synthetic hero done (`components/fringe/`); real COG input pending |
| 3 | `AlertGlitch` | 4 | not started |
| 4 | `CorridorRibbon` | 4 | first version done: real segment results as curtains, both corridors, table view; corridor map terrain still to come |
| 5 | Survey crosshair probe | 4 | done on the synthetic field (replaces `LiquidCursor`) |
| 6 | `PointCloudRain` | 4 | not started |
| 7 | `ScrollTimeline` | 4 | scroll scrub through three pair dates done; full timeline pending |
| 8 | `GlitchType` + marquee | 4 | dropped: noise next to the fringe |
| 9 | `SplitCompare` | 4 | first version done on `/map`: stacked per-segment bars for the one Sentinel-1 pair (Purple Line); no drag divider |
| 10 | `TerminalDrawer` | 4 | not started |

## Page grammar (fringe pass)

- Hero: full-bleed synthetic interferogram behind an opaque copy column. A
  faint 12-column survey grid, a depth ruler ticked in fringes, and a
  crosshair probe that reads LOS cm, fringes and wrapped phase.
- Below: numbered editorial rows (index + sticky heading on the left, content
  on the right, hairline between rows). Footer closes on 11.92 cm.
- Phones: the field gets its own band between copy and controls; ruler and
  grid are hidden.
- Reduced motion: no scroll scrub and no entrance reveal; the pair buttons
  step the field.

## Rules

- **Honest scale.** Any vertical exaggeration shows "displacement exaggerated
  ×N" on screen. Illustrations are labelled as illustrations.
- **No seizure risk.** Nothing flashes more than 3 times per second.
  `AlertGlitch` is capped at one burst per 400 ms.
- **Reduced motion.** `prefers-reduced-motion: reduce` stops scroll scrubbing, entrance reveals, drift,
  tearing, glitch and heavy parallax, and shows calm static states.
- **Everything reachable as HTML.** Each 3D view has a table-view toggle with
  the same numbers.
- **Targets.** Interactive elements are at least 44 × 44 px; focus is a 3 px
  volt outline.
- **Dark only** for now; see [ADR 0003](decisions/0003-dark-only-theme.md).

## Performance budget (target: 60 fps on a mid laptop)

- DPR capped at 1.5 (1.0 on the low tier).
- Terrain: one low-poly plane, displacement from a texture in the vertex shader.
- Instanced meshes for points and ribbons; no per-object draw calls.
- Quality tier picked by a 1-second GPU micro-benchmark, with a manual toggle.
- Mobile: lighter tier plus a MapLibre flat-map fallback.
- JS for the shell page: under 120 kB gzipped before the 3D chunk loads.

## Evidence sheet (print)

`/evidence/<corridor>` is a light, A4 paper document, the one exception to the
dark-only screen theme ([ADR 0003](decisions/0003-dark-only-theme.md)): ink on
white, 12 mm margins, two pages. NISAR cyan and alert magenta are darkened for
white paper (`#00758a`, `#c4005f`, both above 5:1) and keep their meaning. The
profile is a static SVG at a single vertical scale, so nothing is exaggerated.
Save it as PDF from the browser's print dialog; no PDF library is used.
