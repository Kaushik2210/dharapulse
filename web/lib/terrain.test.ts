import assert from "node:assert/strict";
import { test } from "node:test";

import { densify, motionColour, project, sampleHeight, terrainMesh, type Terrain } from "./terrain.ts";

// 3 x 2 cells over one degree by half a degree at the equator; row 0 is north.
const t: Terrain = { bbox: [0, 0, 1, 0.5], nx: 3, ny: 2, heights_m: [10, 20, 30, 0, 10, 20], attribution: "" };

test("heights are sampled between cell centres and held flat at the edges", () => {
  assert.equal(sampleHeight(t, 0.5, 0.25), 15);
  assert.equal(sampleHeight(t, 0, 0.5), 10);
  assert.equal(sampleHeight(t, 1, 0), 20);
});

test("a tall box is ten units deep instead", () => {
  const tall: Terrain = { ...t, bbox: [0, 0, 0.5, 1] };
  assert.ok(Math.abs(project(tall, 0, 1).z + 5) < 1e-9);
});

test("the box is centred, ten units wide, with north towards negative z", () => {
  const nw = project(t, 0, 0.5);
  const se = project(t, 1, 0);
  assert.ok(Math.abs(nw.x + 5) < 1e-9 && Math.abs(se.x - 5) < 1e-9);
  assert.ok(Math.abs(nw.z + 2.5) < 1e-3 && Math.abs(se.z - 2.5) < 1e-3);
});

test("the mesh has one vertex per cell and two triangles per square", () => {
  const m = terrainMesh(t, 2);
  assert.equal(m.positions.length, 3 * 2 * 3);
  assert.equal(m.indices.length, 2 * 1 * 6);
  // vertex 0 is the north-west corner; y = height x exaggeration x units per metre
  const perMetre = 10 / 111_195;
  assert.ok(Math.abs(m.positions[1] - 10 * 2 * perMetre) < 1e-6);
});

test("long edges are cut so a line can follow the ground", () => {
  const out = densify([[0, 0], [0, 0.009]], 250);
  assert.equal(out.length, 6);
  assert.deepEqual(out[0], [0, 0]);
  assert.deepEqual(out[5], [0, 0.009]);
});

test("totals use the same colour stops as the flat map, clamped at 3 cm", () => {
  assert.equal(motionColour(0), "#a9a9a1");
  assert.equal(motionColour(-9), "#ff2e88");
  assert.equal(motionColour(3), "#00e5ff");
  assert.equal(motionColour(-0.5), "#d98fb0");
});
