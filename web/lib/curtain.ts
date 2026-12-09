/** Turn a corridor's segment results into "curtains": height along the line is motion. */

import { CM_PER_FRINGE, paletteRgb } from "./field.ts";
import { cumulativeLengths, distanceM, segmentPath, toLocal, type LonLat } from "./ribbon.ts";

export type Segment = {
  segment: number;
  along_track_m: [number, number];
  step_cm: (number | null)[];
  n_valid: number[];
  cumulative_cm: number | null;
};

export type CorridorData = {
  corridor: string;
  track: number;
  attribution: string;
  pair_dates: { reference: string; secondary: string }[];
  thresholds: { abs_floor_cm: number; z: number; band_k: number; min_consecutive: number };
  n_alerts: number;
  line: LonLat[];
  segments: Segment[];
};

export type Curtain = {
  segment: number;
  cumulativeCm: number;
  positions: number[];
  colors: number[];
  indices: number[];
};

export type Unmeasured = { segment: number; positions: number[] };

/** Fit the line's bounding-box diagonal into `span` scene units. */
export function sceneScale(line: readonly LonLat[], span: number) {
  const lons = line.map((p) => p[0]);
  const lats = line.map((p) => p[1]);
  const sw: LonLat = [Math.min(...lons), Math.min(...lats)];
  const ne: LonLat = [Math.max(...lons), Math.max(...lats)];
  const lengthM = distanceM(sw, ne);
  return { lengthM, unitsPerM: span / lengthM, origin: [(sw[0] + ne[0]) / 2, (sw[1] + ne[1]) / 2] as LonLat };
}

export function buildCurtains(data: CorridorData, opts: { span: number; unitsPerCm: number }) {
  const { unitsPerM, origin } = sceneScale(data.line, opts.span);
  const cum = cumulativeLengths(data.line);
  const measured: Curtain[] = [];
  const unmeasured: Unmeasured[] = [];

  for (const seg of data.segments) {
    const path = segmentPath(data.line, cum, seg.along_track_m);
    const ground = path.map((p) => {
      const [x, z] = toLocal(p, origin);
      return [x * unitsPerM, z * unitsPerM] as const;
    });

    if (seg.cumulative_cm === null) {
      unmeasured.push({ segment: seg.segment, positions: ground.flatMap(([x, z]) => [x, 0, z]) });
      continue;
    }

    const y = seg.cumulative_cm * opts.unitsPerCm;
    const fringes = seg.cumulative_cm / CM_PER_FRINGE;
    const [r, g, b] = paletteRgb(((fringes % 1) + 1) % 1);
    const positions: number[] = [];
    const colors: number[] = [];
    const indices: number[] = [];
    ground.forEach(([x, z], i) => {
      positions.push(x, 0, z, x, y, z);
      colors.push(r, g, b, r, g, b);
      if (i > 0) {
        const a = (i - 1) * 2;
        indices.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
      }
    });
    measured.push({ segment: seg.segment, cumulativeCm: seg.cumulative_cm, positions, colors, indices });
  }

  return {
    measured,
    unmeasured,
    unitsPerM,
    /** How much taller the curtains are drawn than the real motion would be at map scale. */
    exaggeration: opts.unitsPerCm / (0.01 * unitsPerM),
  };
}
