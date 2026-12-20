import assert from "node:assert/strict";
import { test } from "node:test";

import { asfUrl, parseGunwName, summarise } from "./observations.ts";

const NAME =
  "NISAR_L2_UR_GUNW_037_084_A_008_038_4000_SH_20261205T001629_20261205T001703_20261217T001629_20261217T001704_P05036_F_F_J_001";
const OLDER =
  "NISAR_L2_UR_GUNW_036_084_A_008_037_4000_SH_20261123T001629_20261123T001703_20261205T001629_20261205T001704_P05036_F_F_J_001";

test("a GUNW scene name gives stream, path, frame, direction and both dates", () => {
  assert.deepEqual(parseGunwName(NAME), {
    stream: "UR",
    path: 84,
    frame: 8,
    direction: "ascending",
    reference: "2026-12-05",
    secondary: "2026-12-17",
  });
});

test("a name that is not a GUNW scene is refused, not guessed at", () => {
  assert.equal(parseGunwName("S1A_IW_SLC__1SDV_20261201T000000"), null);
});

const NOW = Date.parse("2026-12-20T12:00:00Z");

test("the summary reports the newest pass, its age and an estimated next pass", () => {
  const s = summarise([OLDER, NAME], NOW);
  assert.equal(s.latestSecondary, "2026-12-17");
  assert.equal(s.daysSince, 3);
  assert.equal(s.nextEstimate, "2026-12-29");
  assert.equal(s.count, 2);
  assert.deepEqual(s.tracks, [84]);
});

test("no scenes gives an empty summary with no invented dates", () => {
  assert.deepEqual(summarise([], NOW), {
    count: 0,
    latestSecondary: null,
    daysSince: null,
    nextEstimate: null,
    tracks: [],
  });
});

test("the ASF query asks for NISAR GUNW over the corridor box, newest window only", () => {
  const u = new URL(asfUrl("nisar", [77.45, 12.88, 77.78, 13.02], NOW));
  assert.equal(u.searchParams.get("dataset"), "NISAR");
  assert.equal(u.searchParams.get("processingLevel"), "GUNW");
  assert.match(u.searchParams.get("intersectsWith") ?? "", /^POLYGON\(\(77.45 12.88,/);
  assert.equal(u.searchParams.get("output"), "json");
  const s1 = new URL(asfUrl("s1", [77.45, 12.88, 77.78, 13.02], NOW));
  assert.equal(s1.searchParams.get("platform"), "S1");
  assert.equal(s1.searchParams.get("beamMode"), "IW");
  assert.ok(s1.searchParams.get("start"));
});
