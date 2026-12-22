import assert from "node:assert/strict";
import { test } from "node:test";

import { agreement, closestPair } from "./compare.ts";

const pairs = [
  { reference: "2026-10-29", secondary: "2026-11-10" },
  { reference: "2026-11-10", secondary: "2026-11-22" },
];

test("the NISAR pair sharing the most days with the other pair is chosen", () => {
  assert.equal(closestPair(pairs, { reference: "2026-11-02", secondary: "2026-11-14" }), 0);
  assert.equal(closestPair(pairs, { reference: "2026-11-09", secondary: "2026-11-21" }), 1);
});

test("no shared days means no pair", () => {
  assert.equal(closestPair(pairs, { reference: "2027-01-01", secondary: "2027-01-13" }), null);
});

test("agreement uses only segments both measured", () => {
  const a = agreement([1, 2, 3, null], [1, 2, 5, 9]);
  assert.equal(a.n, 3);
  assert.ok(Math.abs((a.rmsCm as number) - Math.sqrt(4 / 3)) < 1e-9);
  assert.ok((a.correlation as number) > 0.9);
});

test("too little or flat data gives no correlation", () => {
  assert.equal(agreement([1], [1]).correlation, null);
  assert.equal(agreement([1, 1, 1], [1, 2, 3]).correlation, null);
  assert.equal(agreement([null], [1]).rmsCm, null);
});
