# 0004: The fringe is the ruler

Date: 2026-12-08. Status: accepted. Supersedes the "brutalist kit" look of
the Phase 0 shell (hazard stripes, marquee, stickers, outlined numerals).

## Context

The Phase 0 shell used generic maximalist decoration, and its rainbow
pattern carried no data. I reviewed 2026 award-winning data sites:
[Degrees of Consequence](https://degreesofconsequence.com/) turns NASA
temperature data into a melting block of ice, and
[Never Just a Building](https://neverjustabuilding.org/) draws data centres
as points of light. Each one commits to a single physical metaphor that
*is* the data, with restrained chrome around it.

InSAR already has a native visual language. An interferogram's colour
bands repeat every half wavelength of the radar: about 12 cm for NISAR's
L-band ([NASA, NISAR interferometry](https://science.nasa.gov/mission/nisar/interferometry/)).
Read like contour lines, fringes *are* a ruler.

## Decision

Fringes become the whole design system:

- **Fringes carry meaning.** Every banded surface on the site is either
  real wrapped phase or clearly labelled synthetic phase, always with its
  scale ("1 fringe ≈ 11.9 cm line-of-sight").
- **Type is cut from phase.** Headlines are masked by, or rendered as,
  wrapped phase, so tight fringes visibly read as "more motion".
- **The cursor is a probe.** Hovering shows phase in radians and the
  equivalent LOS centimetres under the pointer, with an uncertainty note.
- **Scroll is time.** Scrolling steps through 12-day pairs; fringes tighten
  or relax where the ground moved.
- **Alerts break the pattern.** A segment in alert is where the fringes are
  dense and disagree with Sentinel-1, shown with the alert colour, not
  glitch noise for its own sake.
- **Chrome is quiet.** Hazard stripes, stickers and outlined numerals are
  removed. Typography and the measurement do the work.

The ten effects from the brief remain, reinterpreted under this rule:
`FringeShader` and `WarpTerrain` come first, `AlertGlitch` only marks real
alerts, `LiquidCursor` becomes the phase probe, and `ScrollTimeline` drives
the pair index.

## Consequences

- One shader (wrapped phase → colour) serves the hero, terrain, legend and
  cursor, which is good for performance and consistency.
- Under reduced motion the fringes stay static and the probe still works.
- The colour wheel must be cyclic and readable for colour-blind users, so
  fringe density is also encoded by line spacing, not hue alone.
