"use client";

import { Canvas, useThree } from "@react-three/fiber";
import { useEffect, useMemo } from "react";
import { BufferAttribute, BufferGeometry, Color } from "three";
import { Line2 } from "three/examples/jsm/lines/Line2.js";
import { LineGeometry } from "three/examples/jsm/lines/LineGeometry.js";
import { LineMaterial } from "three/examples/jsm/lines/LineMaterial.js";

import type { CorridorData } from "@/lib/curtain";
import { segmentsGeoJson } from "@/lib/mapdata";
import { densify, motionColour, project, sampleHeight, terrainMesh, unitsPerMetre, type Terrain } from "@/lib/terrain";

type Props = { data: CorridorData; terrain: Terrain; exaggeration: number; azimuth: number };

const LOW = new Color("#1d1f1d");
const HIGH = new Color("#8b8d84");

function Ground({ terrain, exaggeration }: { terrain: Terrain; exaggeration: number }) {
  const geometry = useMemo(() => {
    const { positions, indices } = terrainMesh(terrain, exaggeration);
    let min = Infinity;
    let max = -Infinity;
    for (const h of terrain.heights_m) {
      min = Math.min(min, h);
      max = Math.max(max, h);
    }
    const colours = new Float32Array(positions.length);
    const c = new Color();
    terrain.heights_m.forEach((h, i) => c.lerpColors(LOW, HIGH, (h - min) / (max - min || 1)).toArray(colours, i * 3));
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(positions, 3));
    g.setAttribute("color", new BufferAttribute(colours, 3));
    g.setIndex(indices);
    g.computeVertexNormals();
    return g;
  }, [terrain, exaggeration]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh geometry={geometry}>
      <meshLambertMaterial vertexColors flatShading />
    </mesh>
  );
}

function Corridor({ data, terrain, exaggeration }: Omit<Props, "azimuth">) {
  const width = useThree((st) => st.size.width);
  const height = useThree((st) => st.size.height);
  const invalidate = useThree((st) => st.invalidate);
  const lines = useMemo(() => {
    const k = unitsPerMetre(terrain) * exaggeration;
    return segmentsGeoJson(data).features.map((f) => {
      const cm = f.properties.cumulativeCm;
      const geometry = new LineGeometry();
      geometry.setPositions(
        densify(f.geometry.coordinates, 100).flatMap(([lon, lat]) => {
          const { x, z } = project(terrain, lon, lat);
          // lifted a little so the ground does not cut through the line
          return [x, sampleHeight(terrain, lon, lat) * k + 0.04, z];
        }),
      );
      const material = new LineMaterial({
        color: cm === null ? "#a9a9a1" : motionColour(cm),
        linewidth: cm === null ? 2 : 4,
        dashed: cm === null,
        dashSize: 0.08,
        gapSize: 0.06,
      });
      const line = new Line2(geometry, material);
      line.computeLineDistances();
      return { segment: f.properties.segment, line };
    });
  }, [data, terrain, exaggeration]);
  // line width is in pixels, so the material needs the canvas size
  useEffect(() => {
    for (const { line } of lines) line.material.resolution.set(width, height);
    invalidate();
  }, [lines, width, height, invalidate]);
  useEffect(
    () => () => {
      for (const { line } of lines) {
        line.geometry.dispose();
        line.material.dispose();
      }
    },
    [lines],
  );
  return lines.map((l) => <primitive key={l.segment} object={l.line} />);
}

function Rig({ azimuth }: { azimuth: number }) {
  const camera = useThree((s) => s.camera);
  const invalidate = useThree((s) => s.invalidate);
  const aspect = useThree((s) => s.size.width / s.size.height);
  useEffect(() => {
    const distance = 11 * Math.max(1, 1.3 / aspect);
    const a = (azimuth * Math.PI) / 180;
    camera.position.set(Math.sin(a) * distance * 0.7, distance * 0.65, Math.cos(a) * distance * 0.7);
    camera.lookAt(0, 0, 0);
    invalidate();
  }, [azimuth, aspect, camera, invalidate]);
  return null;
}

/** On demand rendering: it draws again only when the data or the angle changes. */
export default function TerrainCanvas({ data, terrain, exaggeration, azimuth }: Props) {
  return (
    <Canvas frameloop="demand" dpr={[1, 2]} camera={{ fov: 40, near: 0.1, far: 100 }} aria-hidden="true">
      <color attach="background" args={["#0a0a0b"]} />
      <ambientLight intensity={1.2} />
      <directionalLight position={[-6, 8, -4]} intensity={2} />
      <Rig azimuth={azimuth} />
      <Ground terrain={terrain} exaggeration={exaggeration} />
      <Corridor data={data} terrain={terrain} exaggeration={exaggeration} />
    </Canvas>
  );
}
