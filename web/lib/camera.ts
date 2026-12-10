export const FOV_DEG = 40;

/**
 * Where the camera sits for a given turn angle. It backs off on narrow views so
 * the ends of the line never leave the frame.
 */
export function cameraPosition(azimuth: number, span: number, aspect: number): [number, number, number] {
  const r = span * Math.max(1.4, 1.45 / aspect);
  return [Math.sin(azimuth) * r, r / 2, Math.cos(azimuth) * r];
}
