"use client";

import { Canvas, useThree } from "@react-three/fiber";
import { useEffect, useMemo } from "react";
import { BufferAttribute, BufferGeometry, DoubleSide } from "three";

import type { Curtain, Unmeasured } from "@/lib/curtain";

type Props = {
  measured: Curtain[];
  unmeasured: Unmeasured[];
  azimuth: number;
  span: number;
};

function CurtainMesh({ c }: { c: Curtain }) {
  const geometry = useMemo(() => {
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(new Float32Array(c.positions), 3));
    g.setAttribute("color", new BufferAttribute(new Float32Array(c.colors), 3));
    g.setIndex(c.indices);
    return g;
  }, [c]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh geometry={geometry}>
      <meshBasicMaterial vertexColors side={DoubleSide} />
    </mesh>
  );
}

function GroundLine({ u }: { u: Unmeasured }) {
  const geometry = useMemo(() => {
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(new Float32Array(u.positions), 3));
    return g;
  }, [u]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <line>
      <primitive object={geometry} attach="geometry" />
      <lineBasicMaterial color="#6e6e68" />
    </line>
  );
}

function Rig({ azimuth, span }: { azimuth: number; span: number }) {
  const camera = useThree((s) => s.camera);
  const invalidate = useThree((s) => s.invalidate);
  useEffect(() => {
    const r = span * 0.9;
    camera.position.set(Math.sin(azimuth) * r, span * 0.45, Math.cos(azimuth) * r);
    camera.lookAt(0, 0, 0);
    invalidate();
  }, [azimuth, span, camera, invalidate]);
  return null;
}

/** On demand rendering: it draws again only when the data or the angle changes. */
export default function RibbonCanvas({ measured, unmeasured, azimuth, span }: Props) {
  return (
    <Canvas
      frameloop="demand"
      dpr={[1, 2]}
      camera={{ fov: 40, near: 0.1, far: 200 }}
      gl={{ antialias: true }}
      aria-hidden="true"
    >
      <color attach="background" args={["#0a0a0b"]} />
      <Rig azimuth={azimuth} span={span} />
      <gridHelper args={[span * 1.4, 28, "#2a2a28", "#1a1a19"]} />
      {unmeasured.map((u) => (
        <GroundLine key={u.segment} u={u} />
      ))}
      {measured.map((c) => (
        <CurtainMesh key={c.segment} c={c} />
      ))}
    </Canvas>
  );
}
