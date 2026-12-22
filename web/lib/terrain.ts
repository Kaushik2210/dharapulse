/** Geometry for the terrain view: a coarse elevation grid as a mesh, and points laid on it. */

import { distanceM, type LonLat } from "./ribbon.ts";

export type Terrain = {
  bbox: [number, number, number, number];
  nx: number;
  ny: number;
  /** Row by row from the north-west corner. */
  heights_m: number[];
  attribution: string;
};

/** The longer side of the box, in scene units. */
export const SCENE_SIZE = 10;

export function unitsPerMetre(t: Terrain): number {
  const [w, s, e, n] = t.bbox;
  const mid = (s + n) / 2;
  return SCENE_SIZE / Math.max(distanceM([w, mid], [e, mid]), distanceM([w, s], [w, n]));
}

/** Scene position of a point: x to the east, z to the south, centred on the box. */
export function project(t: Terrain, lon: number, lat: number): { x: number; z: number } {
  const [w, s, e, n] = t.bbox;
  const k = unitsPerMetre(t);
  const width = distanceM([w, (s + n) / 2], [e, (s + n) / 2]) * k;
  const depth = distanceM([w, s], [w, n]) * k;
  return { x: ((lon - w) / (e - w) - 0.5) * width, z: ((n - lat) / (n - s) - 0.5) * depth };
}

/** Bilinear height between cell centres, held flat beyond the outer centres. */
export function sampleHeight(t: Terrain, lon: number, lat: number): number {
  const [w, s, e, n] = t.bbox;
  const clamp = (v: number, hi: number) => Math.min(Math.max(v, 0), hi);
  const x = clamp(((lon - w) / (e - w)) * t.nx - 0.5, t.nx - 1);
  const y = clamp(((n - lat) / (n - s)) * t.ny - 0.5, t.ny - 1);
  const i = Math.min(Math.floor(x), t.nx - 2);
  const j = Math.min(Math.floor(y), t.ny - 2);
  const at = (di: number, dj: number) => t.heights_m[(j + dj) * t.nx + i + di];
  const fx = x - i;
  const fy = y - j;
  return (at(0, 0) * (1 - fx) + at(1, 0) * fx) * (1 - fy) + (at(0, 1) * (1 - fx) + at(1, 1) * fx) * fy;
}

export function terrainMesh(t: Terrain, exaggeration: number) {
  const [w, s, e, n] = t.bbox;
  const k = unitsPerMetre(t) * exaggeration;
  const positions = new Float32Array(t.nx * t.ny * 3);
  for (let j = 0; j < t.ny; j++) {
    for (let i = 0; i < t.nx; i++) {
      const lon = w + ((i + 0.5) / t.nx) * (e - w);
      const lat = n - ((j + 0.5) / t.ny) * (n - s);
      const { x, z } = project(t, lon, lat);
      positions.set([x, t.heights_m[j * t.nx + i] * k, z], (j * t.nx + i) * 3);
    }
  }
  const indices: number[] = [];
  for (let j = 0; j < t.ny - 1; j++) {
    for (let i = 0; i < t.nx - 1; i++) {
      const a = j * t.nx + i;
      const b = a + t.nx;
      indices.push(a, b, a + 1, a + 1, b, b + 1);
    }
  }
  return { positions, indices };
}

/** The same line with no edge longer than maxStepM. */
export function densify(line: readonly LonLat[], maxStepM: number): LonLat[] {
  const out: LonLat[] = [line[0]];
  for (let i = 1; i < line.length; i++) {
    const a = line[i - 1];
    const b = line[i];
    const parts = Math.max(1, Math.ceil(distanceM(a, b) / maxStepM));
    for (let p = 1; p < parts; p++) {
      out.push([a[0] + ((b[0] - a[0]) * p) / parts, a[1] + ((b[1] - a[1]) * p) / parts]);
    }
    out.push(b);
  }
  return out;
}

const STOPS: [number, string][] = [
  [-3, "#ff2e88"],
  [-0.5, "#d98fb0"],
  [0, "#a9a9a1"],
  [0.5, "#8fd9e3"],
  [3, "#00e5ff"],
];

/** Colour of a total in cm; the stops match the flat map. */
export function motionColour(cm: number): string {
  const v = Math.min(Math.max(cm, STOPS[0][0]), STOPS[STOPS.length - 1][0]);
  let i = 1;
  while (STOPS[i][0] < v) i++;
  const [a, ca] = STOPS[i - 1];
  const [b, cb] = STOPS[i];
  const f = (v - a) / (b - a);
  const mix = [1, 3, 5].map((k) => {
    const x = parseInt(ca.slice(k, k + 2), 16);
    const y = parseInt(cb.slice(k, k + 2), 16);
    return Math.round(x + (y - x) * f)
      .toString(16)
      .padStart(2, "0");
  });
  return `#${mix.join("")}`;
}
