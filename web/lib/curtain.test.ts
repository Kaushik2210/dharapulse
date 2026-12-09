import assert from "node:assert/strict";
import { test } from "node:test";

import { buildCurtains, sceneScale, type CorridorData } from "./curtain.ts";

const close = (a: number, b: number, eps = 1e-6) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);

const DATA: CorridorData = {
  corridor: "t",
  track: 1,
  attribution: "",
  pair_dates: [],
  thresholds: { abs_floor_cm: 1, z: 4, band_k: 2, min_consecutive: 2 },
  n_alerts: 0,
  line: [
    [77.5, 13.0],
    [77.52, 13.0],
  ],
  segments: [
    { segment: 1, along_track_m: [0, 1000], step_cm: [0.5], n_valid: [20], cumulative_cm: 0.5 },
    { segment: 2, along_track_m: [1000, 2000], step_cm: [null], n_valid: [0], cumulative_cm: null },
  ],
};

test("scene scale fits the corridor into the requested span", () => {
  const s = sceneScale(DATA.line, 20);
  close(s.unitsPerM * s.lengthM, 20, 1e-6);
});

test("an unmeasured segment gets no curtain, a measured one does", () => {
  const out = buildCurtains(DATA, { span: 20, unitsPerCm: 0.25 });
  assert.equal(out.measured.length, 1);
  assert.equal(out.unmeasured.length, 1);
  assert.equal(out.measured[0].segment, 1);
});

test("curtain height is cumulative cm times units per cm, signed", () => {
  const out = buildCurtains(DATA, { span: 20, unitsPerCm: 0.25 });
  const c = out.measured[0];
  const ys = c.positions.filter((_, i) => i % 3 === 1);
  close(Math.max(...ys), 0.5 * 0.25);
  close(Math.min(...ys), 0);
  const down = buildCurtains(
    { ...DATA, segments: [{ ...DATA.segments[0], cumulative_cm: -2 }] },
    { span: 20, unitsPerCm: 0.25 },
  );
  close(Math.min(...down.measured[0].positions.filter((_, i) => i % 3 === 1)), -0.5);
});

test("each curtain has two vertices per path point and a colour per vertex", () => {
  const c = buildCurtains(DATA, { span: 20, unitsPerCm: 0.25 }).measured[0];
  assert.equal(c.positions.length % 6, 0);
  assert.equal(c.colors.length, c.positions.length);
  assert.equal(c.indices.length, (c.positions.length / 6 - 1) * 6);
});

test("vertical exaggeration is reported from the real scale", () => {
  const out = buildCurtains(DATA, { span: 20, unitsPerCm: 0.25 });
  // 1 cm real is 0.01 m; shown as 0.25 units; horizontal scale is unitsPerM.
  close(out.exaggeration, 0.25 / (0.01 * out.unitsPerM), 1e-6);
});
