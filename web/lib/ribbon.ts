/** Geometry for the corridor ribbon: a lon/lat centreline cut into along-track segments. */

export type LonLat = [number, number];

const EARTH_RADIUS_M = 6_371_000;
const rad = (d: number) => (d * Math.PI) / 180;

/** Great-circle distance in metres (haversine). */
export function distanceM(a: LonLat, b: LonLat): number {
  const dLat = rad(b[1] - a[1]);
  const dLon = rad(b[0] - a[0]);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a[1])) * Math.cos(rad(b[1])) * Math.sin(dLon / 2) ** 2;
  return 2 * EARTH_RADIUS_M * Math.asin(Math.sqrt(h));
}

/** Distance from the first vertex to each vertex; the first entry is 0. */
export function cumulativeLengths(line: readonly LonLat[]): number[] {
  const out = [0];
  for (let i = 1; i < line.length; i++) out.push(out[i - 1] + distanceM(line[i - 1], line[i]));
  return out;
}

function lerp(a: LonLat, b: LonLat, f: number): LonLat {
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
}

function pointAt(line: readonly LonLat[], cum: readonly number[], d: number): LonLat {
  const last = cum.length - 1;
  if (d <= 0) return line[0];
  if (d >= cum[last]) return line[last];
  let i = 1;
  while (cum[i] < d) i++;
  const span = cum[i] - cum[i - 1];
  return lerp(line[i - 1], line[i], span === 0 ? 0 : (d - cum[i - 1]) / span);
}

/** The piece of the line between two along-track distances, keeping interior vertices. */
export function segmentPath(
  line: readonly LonLat[],
  cum: readonly number[],
  [from, to]: readonly [number, number],
): LonLat[] {
  const path: LonLat[] = [pointAt(line, cum, from)];
  for (let i = 0; i < line.length; i++) if (cum[i] > from && cum[i] < to) path.push(line[i]);
  path.push(pointAt(line, cum, to));
  return path;
}

/** Metres east (+x) and south (+z) of an origin, flat-earth; fine over tens of kilometres. */
export function toLocal(p: LonLat, origin: LonLat): [number, number] {
  const x = rad(p[0] - origin[0]) * Math.cos(rad(origin[1])) * EARTH_RADIUS_M;
  const z = -rad(p[1] - origin[1]) * EARTH_RADIUS_M;
  return [x, z];
}
