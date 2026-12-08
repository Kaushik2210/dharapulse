/** Full-screen quad: pass clip-space position straight through, hand UVs on. */
export const fringeVertex = /* glsl */ `
varying vec2 vUv;

void main() {
  vUv = uv;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}
`;
