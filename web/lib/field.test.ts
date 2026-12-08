import assert from "node:assert/strict";
import { test } from "node:test";

import {
  BOWLS,
  CM_PER_FRINGE,
  PAIRS,
  WAVELENGTH_CM,
  displacementCm,
  fringeCount,
  paletteRgb,
  peakDisplacementCm,
  phaseRad,
  timeForPair,
  wrapPhase,
} from "./field.ts";

const close = (a: number, b: number, eps = 1e-6) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);

test("L-band wavelength is about 23.8 cm and one fringe about 11.9 cm", () => {
  close(WAVELENGTH_CM, 23.84, 0.01);
  close(CM_PER_FRINGE, 11.92, 0.01);
});

test("one fringe of motion is exactly one 2π phase cycle", () => {
  close(phaseRad(CM_PER_FRINGE), 2 * Math.PI);
  close(fringeCount(-CM_PER_FRINGE * 3), 3);
});

test("wrapped phase stays in [0, 2π) for negative and large inputs", () => {
  for (const phi of [-20, -Math.PI, 0, 1, 7, 100]) {
    const w = wrapPhase(phi);
    assert.ok(w >= 0 && w < 2 * Math.PI, `${w}`);
    close(Math.cos(w), Math.cos(phi), 1e-9);
  }
});

test("ground far from the bowls is calm", () => {
  close(displacementCm(0.02, 0.98, 1), 0, 0.01);
});

test("displacement grows monotonically across pairs", () => {
  const values = PAIRS.map((_, i) => peakDisplacementCm(timeForPair(i)));
  for (let i = 1; i < values.length; i++) assert.ok(values[i] < values[i - 1]);
});

test("deepest point at the last pair matches the deepest bowl", () => {
  const deepest = Math.min(...BOWLS.map((b) => b.peakCm));
  close(peakDisplacementCm(1), deepest, 0.5);
});

test("palette is cyclic: the colour at 0 equals the colour at 1", () => {
  const a = paletteRgb(0);
  const b = paletteRgb(1);
  a.forEach((v, i) => close(v, b[i]));
});
