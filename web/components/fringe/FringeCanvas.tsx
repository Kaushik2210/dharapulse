"use client";

import { Canvas, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import { type ShaderMaterial, Vector3, Vector4 } from "three";

import { BOWLS, PALETTE, WAVELENGTH_CM, growth } from "@/lib/field";
import { BOWL_COUNT, fringeFragment } from "@/shaders/fringe.frag";
import { fringeVertex } from "@/shaders/fringe.vert";

type Props = { t: number };

/** Re-render only when t changes (frameloop is "demand"). */
function FringeQuad({ t }: Props) {
  const invalidate = useThree((s) => s.invalidate);
  const material = useRef<ShaderMaterial>(null);

  const uniforms = useMemo(() => {
    if (BOWLS.length !== BOWL_COUNT) throw new Error("shader BOWL_COUNT out of sync");
    return {
      uBowlShape: { value: BOWLS.map((b) => new Vector4(b.cx, b.cy, b.sx, b.sy)) },
      uBowlPeak: { value: BOWLS.map((b) => b.peakCm) },
      uGrowth: { value: growth(t) },
      uWavelengthCm: { value: WAVELENGTH_CM },
      uPalA: { value: new Vector3(...PALETTE.a) },
      uPalB: { value: new Vector3(...PALETTE.b) },
      uPalC: { value: new Vector3(...PALETTE.c) },
      uPalD: { value: new Vector3(...PALETTE.d) },
      // Raw sRGB of --dp-bg; the canvas outputs untransformed values ("linear" + "flat").
      uBase: { value: new Vector3(10 / 255, 10 / 255, 11 / 255) },
      uCalmCm: { value: 6.0 },
      uContour: { value: 0.55 },
    };
    // t is applied in the effect below; the uniform object is created once.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const m = material.current;
    if (!m) return;
    m.uniforms.uGrowth.value = growth(t);
    invalidate();
  }, [t, invalidate]);

  return (
    <mesh frustumCulled={false}>
      <planeGeometry args={[2, 2]} />
      <shaderMaterial
        ref={material}
        vertexShader={fringeVertex}
        fragmentShader={fringeFragment}
        uniforms={uniforms}
        depthTest={false}
        depthWrite={false}
      />
    </mesh>
  );
}

export default function FringeCanvas({ t }: Props) {
  return (
    <Canvas
      frameloop="demand"
      dpr={[1, 1.5]}
      gl={{ antialias: false, powerPreference: "high-performance" }}
      flat
      linear
      aria-hidden="true"
    >
      <FringeQuad t={t} />
    </Canvas>
  );
}
