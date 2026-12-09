import assert from "node:assert/strict";
import { test } from "node:test";

import { cumulativeLengths, distanceM, segmentPath, toLocal } from "./ribbon.ts";

const close = (a: number, b: number, eps = 1e-6) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);

// 0.01 degrees of longitude at 13 N is about 1083 m.
const LINE: [number, number][] = [
  [77.5, 13.0],
  [77.51, 13.0],
  [77.52, 13.0],
];

test("distance along a parallel matches the spherical estimate", () => {
  close(distanceM(LINE[0], LINE[1]), 1083.2, 2);
});

test("cumulative lengths start at zero and grow", () => {
  const c = cumulativeLengths(LINE);
  assert.equal(c[0], 0);
  close(c[2], 2 * c[1], 1e-6);
});

test("a segment path starts and ends exactly on its along-track distances", () => {
  const c = cumulativeLengths(LINE);
  const p = segmentPath(LINE, c, [500, 1500]);
  close(distanceM(LINE[0], p[0]), 500, 0.5);
  close(distanceM(LINE[0], p[p.length - 1]), 1500, 0.5);
  assert.equal(p.length, 3); // start, the vertex at 1083 m, end
});

test("a segment past the end of the line is clamped, not extrapolated", () => {
  const c = cumulativeLengths(LINE);
  const p = segmentPath(LINE, c, [2000, 9000]);
  close(p[p.length - 1][0], 77.52, 1e-9);
});

test("local coordinates put east on +x and north on -z of the origin", () => {
  const [x, z] = toLocal([77.51, 13.001], [77.5, 13.0]);
  close(x, 1083.2, 2);
  close(z, -110.6, 1);
});
