/**
 * Fringe physics and the synthetic displacement field used by the hero.
 *
 * This module is the single source of truth: the GLSL shader receives these
 * exact constants as uniforms, and the cursor probe, legend and table call
 * these functions. If the picture and the numbers ever disagree, that is a bug.
 *
 * The field is SYNTHETIC. The pair dates are real (NISAR track 77,
 * descending, frame 82, from a live ASF search on 2026-12-08); the
 * displacement is made up to illustrate how fringes read.
 */

/** NISAR L-band centre frequency, Hz. Real granules carry their own value. */
export const L_BAND_HZ = 1.2575e9;
const SPEED_OF_LIGHT = 299_792_458;

/** Radar wavelength in centimetres (~23.8 cm). */
export const WAVELENGTH_CM = (SPEED_OF_LIGHT / L_BAND_HZ) * 100;

/** Line-of-sight motion that produces one full colour cycle (half a wavelength). */
export const CM_PER_FRINGE = WAVELENGTH_CM / 2;

/** Elliptical Gaussian bowl: centre (cx, cy) and spread (sx, sy) in [0,1] screen space. */
export type Bowl = { cx: number; cy: number; sx: number; sy: number; peakCm: number };

/**
 * Synthetic subsidence along a corridor: a long trough plus a smaller bowl.
 * (v = 0 is the bottom of the screen; the copy column on the left stays calm.)
 * peakCm is the value reached at the last pair; negative = away from the radar.
 */
export const BOWLS: readonly Bowl[] = [
  { cx: 0.7, cy: 0.36, sx: 0.11, sy: 0.08, peakCm: -46 },
  { cx: 0.8, cy: 0.64, sx: 0.045, sy: 0.06, peakCm: -21 },
] as const;

/** Share of the final displacement already present at the first pair. */
export const BASE_FRACTION = 0.2;

export type Pair = { reference: string; secondary: string };

/** Real consecutive 12-day pairs on one track (path 77, descending, frame 82). */
export const PAIRS: readonly Pair[] = [
  { reference: "2026-10-29", secondary: "2026-11-10" },
  { reference: "2026-11-10", secondary: "2026-11-22" },
  { reference: "2026-11-22", secondary: "2026-12-04" },
] as const;

export const TRACK_LABEL = "NISAR track 77 · descending · frame 82";

/** Growth factor for time t in [0, 1] (0 = after the first pair, 1 = after the last). */
export function growth(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return BASE_FRACTION + (1 - BASE_FRACTION) * c;
}

/** Cumulative synthetic LOS displacement in cm at screen point (u, v), time t. */
export function displacementCm(u: number, v: number, t: number): number {
  const g = growth(t);
  let d = 0;
  for (const b of BOWLS) {
    const dx = (u - b.cx) / b.sx;
    const dy = (v - b.cy) / b.sy;
    d += b.peakCm * Math.exp(-0.5 * (dx * dx + dy * dy));
  }
  return d * g;
}

/** Unwrapped interferometric phase (radians) for a LOS displacement. */
export function phaseRad(dCm: number): number {
  return (4 * Math.PI * dCm) / WAVELENGTH_CM;
}

/** Phase wrapped into [0, 2π), as a radar sees it. */
export function wrapPhase(phi: number): number {
  const tau = 2 * Math.PI;
  return ((phi % tau) + tau) % tau;
}

/** How many full colour cycles a displacement spans. */
export function fringeCount(dCm: number): number {
  return Math.abs(dCm) / CM_PER_FRINGE;
}

/** Peak (most negative) displacement anywhere in the field at time t. */
export function peakDisplacementCm(t: number): number {
  // The deepest point is at the deepest bowl's centre (bowls barely overlap).
  return Math.min(...BOWLS.map((b) => displacementCm(b.cx, b.cy, t)));
}

/** Time t in [0, 1] at which pair index i (0-based) is shown. */
export function timeForPair(i: number): number {
  return PAIRS.length <= 1 ? 1 : i / (PAIRS.length - 1);
}

/**
 * Cyclic cosine palette over wrapped phase. Shared with the shader so the
 * legend strip and the fringes use identical colours.
 * colour(x) = a + b * cos(2π (c x + d)), x = wrapped phase / 2π.
 */
export const PALETTE = {
  a: [0.5, 0.5, 0.5],
  b: [0.5, 0.5, 0.5],
  c: [1.0, 1.0, 1.0],
  d: [0.0, 0.33, 0.67],
} as const;

export function paletteRgb(x: number): [number, number, number] {
  const ch = (i: 0 | 1 | 2) =>
    PALETTE.a[i] + PALETTE.b[i] * Math.cos(2 * Math.PI * (PALETTE.c[i] * x + PALETTE.d[i]));
  return [ch(0), ch(1), ch(2)];
}

/** CSS linear-gradient stops for one full fringe cycle. */
export function paletteCssStops(steps = 12): string {
  const stops: string[] = [];
  for (let i = 0; i <= steps; i++) {
    const [r, g, b] = paletteRgb(i / steps).map((c) => Math.round(c * 255));
    stops.push(`rgb(${r} ${g} ${b}) ${((i / steps) * 100).toFixed(1)}%`);
  }
  return stops.join(", ");
}
