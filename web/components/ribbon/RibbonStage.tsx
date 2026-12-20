"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";

import { type CorridorData, buildCurtains } from "@/lib/curtain";
import { CM_PER_FRINGE } from "@/lib/field";
import styles from "./Ribbon.module.css";

const RibbonCanvas = dynamic(() => import("./RibbonCanvas"), { ssr: false });

const SPAN = 20;
const UNITS_PER_CM = 0.9;
const STEP = Math.PI / 12;
const RADIANS_PER_PX = 0.008;

/** True once the element is within `margin` of the viewport, and stays true. */
function useNearViewport(margin = "400px") {
  const ref = useRef<HTMLDivElement>(null);
  const [near, setNear] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el || near) return;
    const io = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          setNear(true);
          io.disconnect();
        }
      },
      { rootMargin: margin },
    );
    io.observe(el);
    return () => io.disconnect();
  }, [near, margin]);
  return [ref, near] as const;
}

export type NamedCorridor = { id: string; label: string; data: CorridorData; caveat?: string };

export function RibbonStage({ corridors }: { corridors: NamedCorridor[] }) {
  const [index, setIndex] = useState(0);
  const [azimuth, setAzimuth] = useState(0.5);
  const drag = useRef<number | null>(null);
  const [viewRef, near] = useNearViewport();
  const { id, label, data, caveat } = corridors[index];

  const built = useMemo(() => buildCurtains(data, { span: SPAN, unitsPerCm: UNITS_PER_CM }), [data]);
  const km = (data.segments.at(-1)?.along_track_m[1] ?? 0) / 1000;
  const peak = built.measured.reduce((m, c) => (Math.abs(c.cumulativeCm) > Math.abs(m) ? c.cumulativeCm : m), 0);
  const first = data.pair_dates[0]?.reference;
  const last = data.pair_dates.at(-1)?.secondary;

  const ranked = [...built.measured]
    .sort((a, b) => Math.abs(b.cumulativeCm) - Math.abs(a.cumulativeCm))
    .slice(0, 8);

  return (
    <div className={styles.stage}>
      <div className={styles.tabs} role="group" aria-label="Corridor">
        {corridors.map((c, i) => (
          <button key={c.label} type="button" aria-pressed={i === index} onClick={() => setIndex(i)}>
            {c.label}
          </button>
        ))}
      </div>

      <div
        ref={viewRef}
        className={styles.view}
        onPointerDown={(e) => {
          drag.current = e.clientX;
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={(e) => {
          if (drag.current === null) return;
          const dx = e.clientX - drag.current;
          drag.current = e.clientX;
          setAzimuth((a) => a - dx * RADIANS_PER_PX);
        }}
        onPointerUp={() => {
          drag.current = null;
        }}
        onPointerCancel={() => {
          drag.current = null;
        }}
      >
        {near && <RibbonCanvas measured={built.measured} unmeasured={built.unmeasured} azimuth={azimuth} span={SPAN} />}
        <div className={styles.caption} aria-hidden="true">
          Curtain height = total line-of-sight motion per 500 m segment. Drawn about{" "}
          {Math.round(built.exaggeration).toLocaleString("en-IN")}× taller than map scale.
        </div>
      </div>

      <div className={styles.controls}>
        <button type="button" onClick={() => setAzimuth((a) => a - STEP)}>
          Rotate left
        </button>
        <button type="button" onClick={() => setAzimuth((a) => a + STEP)}>
          Rotate right
        </button>
      </div>

      <p className={styles.summary}>
        {label}: {built.measured.length} of {data.segments.length} segments measured over {km.toFixed(1)} km,{" "}
        {first} to {last}, NISAR track {data.track}. Largest total motion {peak.toFixed(2)} cm (
        {(Math.abs(peak) / CM_PER_FRINGE).toFixed(2)} of one {CM_PER_FRINGE.toFixed(1)} cm fringe).{" "}
        {data.n_alerts === 0
          ? "No segment passed the consistency gate."
          : `${data.n_alerts} segment(s) passed the consistency gate: anomalous displacement detected, needs expert review.`}{" "}
        Grey line = not enough coherent pixels to measure.
      </p>

      {caveat && <p className={styles.caveat}>{caveat}</p>}

      <p className={styles.evidenceLink}>
        <Link href={`/evidence/${id}`}>Open the evidence sheet to print or save as PDF</Link>
        {" · "}
        <Link href="/map">Open the corridor map</Link>
      </p>

      <details className={styles.tableToggle}>
        <summary>Show the picture as a table</summary>
        <table className={styles.table}>
          <caption>Eight segments with the largest total line-of-sight motion. Positive is toward the satellite.</caption>
          <thead>
            <tr>
              <th scope="col">Segment</th>
              <th scope="col">Along the line (km)</th>
              <th scope="col">Total LOS (cm)</th>
            </tr>
          </thead>
          <tbody>
            {ranked.map((c) => {
              const seg = data.segments.find((s) => s.segment === c.segment)!;
              return (
                <tr key={c.segment}>
                  <th scope="row">{c.segment}</th>
                  <td>
                    {(seg.along_track_m[0] / 1000).toFixed(1)} to {(seg.along_track_m[1] / 1000).toFixed(1)}
                  </td>
                  <td>{c.cumulativeCm.toFixed(2)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </details>
      <p className={styles.credit}>{data.attribution}</p>
    </div>
  );
}
