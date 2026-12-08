/**
 * Wrapped-phase fringes. Mirrors lib/field.ts exactly:
 *   d(u,v,t) = growth(t) * Σ peak_i * exp(-0.5 * ((u-cx)/sx)^2 + ((v-cy)/sy)^2)
 *   phase    = 4π d / λ, wrapped to one colour cycle
 * Calm ground fades to the base colour so motion is the only thing that glows.
 * Thin dark contours at every wrap give a hue-independent reading.
 */
export const BOWL_COUNT = 2;

export const fringeFragment = /* glsl */ `
#define BOWL_COUNT ${BOWL_COUNT}
precision highp float;

varying vec2 vUv;

uniform vec4 uBowlShape[BOWL_COUNT];   // cx, cy, sx, sy
uniform float uBowlPeak[BOWL_COUNT];   // cm at t = 1
uniform float uGrowth;                 // growth(t) from lib/field.ts
uniform float uWavelengthCm;
uniform vec3 uPalA;
uniform vec3 uPalB;
uniform vec3 uPalC;
uniform vec3 uPalD;
uniform vec3 uBase;                    // page background, linear-ish sRGB
uniform float uCalmCm;                 // below this, fringes fade out
uniform float uContour;                // contour line strength, 0..1

float displacementCm(vec2 p) {
  float d = 0.0;
  for (int i = 0; i < BOWL_COUNT; i++) {
    vec2 q = (p - uBowlShape[i].xy) / uBowlShape[i].zw;
    d += uBowlPeak[i] * exp(-0.5 * dot(q, q));
  }
  return d * uGrowth;
}

vec3 palette(float x) {
  return uPalA + uPalB * cos(6.28318530718 * (uPalC * x + uPalD));
}

void main() {
  float d = displacementCm(vUv);
  float cycles = 2.0 * d / uWavelengthCm;          // phase / 2π
  float x = fract(cycles);

  vec3 fringe = palette(x);

  // Contour at each wrap, anti-aliased with screen-space derivatives.
  float w = fwidth(cycles);
  float edge = min(x, 1.0 - x);
  float line = 1.0 - smoothstep(0.0, 1.5 * w, edge);
  fringe *= 1.0 - uContour * line;

  // Calm ground stays dark: fringes fade in only where the ground moves.
  float visible = smoothstep(uCalmCm * 0.25, uCalmCm, abs(d));
  vec3 colour = mix(uBase, fringe, visible * 0.92);

  gl_FragColor = vec4(colour, 1.0);
}
`;
