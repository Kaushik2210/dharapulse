import assert from "node:assert/strict";
import { test } from "node:test";

import type { CorridorData } from "./curtain.ts";
import { analytics, segmentsGeoJson } from "./mapdata.ts";

const data = {
  corridor: "t",
  track: 1,
  attribution: "",
  pair_dates: [{ reference: "2026-11-01", secondary: "2026-11-13" }],
  thresholds: { abs_floor_cm: 1, z: 4, band_k: 2, min_consecutive: 2 },
  n_alerts: 0,
  line: [[77, 13], [77, 13.009], [77, 13.018]],
  segments: [
    { segment: 1, along_track_m: [0, 500], step_cm: [-1.2], n_valid: [20], cumulative_cm: -1.2 },
    { segment: 2, along_track_m: [500, 1000], step_cm: [null], n_valid: [0], cumulative_cm: null },
    { segment: 3, along_track_m: [1000, 1500], step_cm: [0.4], n_valid: [20], cumulative_cm: 0.4 },
  ],
} as unknown as CorridorData;

test("each segment becomes one line feature, unmeasured ones marked as such", () => {
  const fc = segmentsGeoJson(data);
  assert.equal(fc.features.length, 3);
  assert.equal(fc.features[0].properties.cumulativeCm, -1.2);
  assert.equal(fc.features[1].properties.measured, false);
  assert.ok(fc.features[0].geometry.coordinates.length >= 2);
});

test("analytics counts measured segments and finds the largest total without calling it a failure", () => {
  const a = analytics(data);
  assert.equal(a.segments, 3);
  assert.equal(a.measured, 2);
  assert.equal(a.coveragePct, 67);
  assert.equal(a.largestAbsCm, 1.2);
  assert.equal(a.medianAbsCm, 0.8);
});
