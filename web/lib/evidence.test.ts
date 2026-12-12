import assert from "node:assert/strict";
import { test } from "node:test";

import type { EvidenceData } from "./evidence.ts";
import { FINDING, largestSegments, pairStats, profileBars, resultSentence, sentinel1Text } from "./evidence.ts";

const base: EvidenceData = {
  corridor: "demo",
  track: 7,
  attribution: "",
  pair_dates: [
    { reference: "2026-11-01", secondary: "2026-11-13" },
    { reference: "2026-11-13", secondary: "2026-11-25" },
  ],
  thresholds: { abs_floor_cm: 1, z: 4, band_k: 2, min_consecutive: 2 },
  n_alerts: 0,
  n_flagged_segment_pairs: 0,
  alerts: [],
  line: [],
  segments: [
    { segment: 1, along_track_m: [0, 500], step_cm: [1, -1], n_valid: [9, 9], cumulative_cm: 0 },
    { segment: 2, along_track_m: [500, 1000], step_cm: [-3, -1], n_valid: [9, 9], cumulative_cm: -4 },
    { segment: 3, along_track_m: [1000, 1500], step_cm: [null, null], n_valid: [0, 0], cumulative_cm: null },
    { segment: 4, along_track_m: [1500, 2000], step_cm: [2, null], n_valid: [9, 0], cumulative_cm: null },
  ],
};

test("pair statistics skip unmeasured segments", () => {
  const [p1, p2] = pairStats(base);
  assert.equal(p1.measured, 3);
  assert.equal(p2.measured, 2);
  assert.equal(p1.maxAbsCm, 3);
  // steps 1, -3, 2: mean 0, population spread sqrt(14/3)
  assert.ok(Math.abs(p1.spreadCm - Math.sqrt(14 / 3)) < 1e-9);
  assert.equal(p1.reference, "2026-11-01");
  assert.equal(p2.secondary, "2026-11-25");
});

test("largest segments rank by size of the total and skip incomplete ones", () => {
  const top = largestSegments(base, 5);
  assert.deepEqual(top.map((s) => s.segment), [2, 1]);
});

test("profile bars put each measured segment at its midpoint and keep gaps apart", () => {
  const p = profileBars(base);
  assert.equal(p.lengthKm, 2);
  assert.deepEqual(p.bars.map((b) => [b.segment, b.midKm, b.cm]), [
    [1, 0.25, 0],
    [2, 0.75, -4],
  ]);
  assert.deepEqual(p.gaps.map((g) => g.segment), [3, 4]);
  // the vertical range is symmetric about zero and never smaller than 1 cm
  assert.equal(p.maxAbsCm, 4);
});

test("profile range has a floor so a flat result is not stretched", () => {
  const flat: EvidenceData = { ...base, segments: [{ ...base.segments[0], cumulative_cm: 0.1 }] };
  assert.equal(profileBars(flat).maxAbsCm, 1);
});

test("the result sentence for no alerts says so plainly", () => {
  const s = resultSentence(base);
  assert.match(s, /No segment passed the consistency gate/);
  assert.doesNotMatch(s, /anomalous/);
});

test("the result sentence for an alert uses the fixed wording and nothing stronger", () => {
  const withAlert: EvidenceData = {
    ...base,
    n_alerts: 1,
    alerts: [
      {
        segment: 2,
        along_track_m: [500, 1000],
        sign: -1,
        sign_meaning: "away from the satellite",
        total_los_cm: -4,
        finding: FINDING,
        pairs: base.pair_dates,
        evidence: {
          granule_ids: ["a", "b"],
          stream: "P",
          product_version: "1",
          cog_code_version: "1",
          code_version: "x",
          cog_paths: [],
        },
      },
    ],
  };
  const s = resultSentence(withAlert);
  assert.ok(s.includes(FINDING));
  assert.doesNotMatch(s, /unsafe|failure|danger|collapse/i);
});

const s1 = (status: string, pairs: { reference: string; secondary: string }[] = [], steps: number[] = []) => ({
  status,
  pairs,
  steps_cm: steps,
});
const pair = [{ reference: "2026-11-12", secondary: "2026-11-24" }];

test("Sentinel-1 wording follows the status and never overstates it", () => {
  assert.match(sentinel1Text(s1("corroborated", pair, [-2.5])), /also flags .* same sign/);
  assert.match(sentinel1Text(s1("contradicted", pair, [2.5])), /opposite sign.*disagree/);
  assert.match(sentinel1Text(s1("not_seen", pair, [1.3])), /did not flag/);
  assert.match(sentinel1Text(s1("no_coverage")), /No usable Sentinel-1 pair/);
  assert.match(sentinel1Text(s1("not_checked")), /not checked/);
  assert.match(sentinel1Text(undefined), /not checked/);
  for (const status of ["corroborated", "contradicted", "not_seen", "no_coverage", "not_checked"]) {
    assert.doesNotMatch(sentinel1Text(s1(status, pair, [1])), /confirm|prove|unsafe|failure/i);
  }
});

test("the Sentinel-1 sentence quotes its pair dates and steps", () => {
  const t = sentinel1Text(s1("not_seen", pair, [1.3]));
  assert.ok(t.includes("2026-11-12 to 2026-11-24") && t.includes("1.3"));
});
