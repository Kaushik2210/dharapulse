/** Map features and headline numbers for a corridor, from the same results the 3D view uses. */

import type { CorridorData } from "./curtain.ts";
import { cumulativeLengths, segmentPath } from "./ribbon.ts";

export type SegmentFeature = {
  type: "Feature";
  properties: { segment: number; cumulativeCm: number | null; measured: boolean };
  geometry: { type: "LineString"; coordinates: [number, number][] };
};

export function segmentsGeoJson(data: CorridorData): {
  type: "FeatureCollection";
  features: SegmentFeature[];
} {
  const cum = cumulativeLengths(data.line);
  return {
    type: "FeatureCollection",
    features: data.segments.map((s) => ({
      type: "Feature",
      properties: {
        segment: s.segment,
        cumulativeCm: s.cumulative_cm,
        measured: s.cumulative_cm !== null,
      },
      geometry: {
        type: "LineString",
        coordinates: segmentPath(data.line, cum, s.along_track_m).map(
          (p) => [p[0], p[1]] as [number, number],
        ),
      },
    })),
  };
}

export type Analytics = {
  segments: number;
  measured: number;
  coveragePct: number;
  largestAbsCm: number | null;
  medianAbsCm: number | null;
};

const round1 = (v: number) => Math.round(v * 10) / 10;

export function analytics(data: CorridorData): Analytics {
  const totals = data.segments
    .map((s) => s.cumulative_cm)
    .filter((v): v is number => v !== null)
    .map(Math.abs)
    .sort((a, b) => a - b);
  const n = totals.length;
  const mid = n === 0 ? null : n % 2 ? totals[(n - 1) / 2] : (totals[n / 2 - 1] + totals[n / 2]) / 2;
  return {
    segments: data.segments.length,
    measured: n,
    coveragePct: data.segments.length ? Math.round((100 * n) / data.segments.length) : 0,
    largestAbsCm: n ? round1(totals[n - 1]) : null,
    medianAbsCm: mid === null ? null : round1(mid),
  };
}
