import assert from "node:assert/strict";
import { test } from "node:test";

import { FOV_DEG, cameraPosition } from "./camera.ts";

type V = [number, number, number];
const sub = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a: V): V => {
  const n = Math.hypot(...a);
  return [a[0] / n, a[1] / n, a[2] / n];
};

const SPAN = 20;
const tanHalf = Math.tan((FOV_DEG * Math.PI) / 360);

for (const [name, aspect] of [["desktop", 1.4], ["phone", 0.69]] as const) {
  test(`the whole ribbon stays in frame at every angle on a ${name} view`, () => {
    const eye = cameraPosition(0, SPAN, aspect);
    const forward = unit(sub([0, 0, 0], eye));
    const right = unit(cross(forward, [0, 1, 0]));
    const up = cross(right, forward);
    // Rotating the camera is the same as moving the line's ends round a circle.
    for (let deg = 0; deg < 360; deg += 5) {
      for (const height of [-0.19 * SPAN, 0, 0.19 * SPAN]) {
        const a = (deg * Math.PI) / 180;
        const p: V = [(Math.sin(a) * SPAN) / 2, height, (Math.cos(a) * SPAN) / 2];
        const d = sub(p, eye);
        const depth = dot(d, forward);
        assert.ok(Math.abs(dot(d, right) / depth) <= tanHalf * aspect, `off the side at ${deg}°, height ${height}`);
        assert.ok(Math.abs(dot(d, up) / depth) <= tanHalf, `off top or bottom at ${deg}°, height ${height}`);
      }
    }
  });
}

test("azimuth turns the camera round the vertical axis", () => {
  const [x, , z] = cameraPosition(Math.PI / 2, SPAN, 1.4);
  assert.ok(x > 0 && Math.abs(z) < 1e-9);
});
