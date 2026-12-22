"use client";

import { useEffect, useState } from "react";

import { agreement, closestPair, type S1Pair } from "@/lib/compare";
import type { CorridorData } from "@/lib/curtain";
import { motionColour } from "@/lib/terrain";
import styles from "./Map.module.css";

function Bars({ values, scale, label }: { values: (number | null)[]; scale: number; label: string }) {
  return (
    <figure className={styles.bars}>
      <figcaption>{label}</figcaption>
      <svg viewBox={`0 0 ${values.length} 100`} preserveAspectRatio="none" aria-hidden="true">
        <line x1="0" y1="50" x2={values.length} y2="50" stroke="var(--dp-line-strong)" vectorEffect="non-scaling-stroke" />
        {values.map((v, i) =>
          v === null ? null : (
            <rect
              key={i}
              x={i + 0.1}
              width={0.8}
              y={v > 0 ? 50 - (v / scale) * 48 : 50}
              height={(Math.abs(v) / scale) * 48}
              fill={motionColour(v)}
            />
          ),
        )}
      </svg>
    </figure>
  );
}

/** Shows nothing for a corridor without a Sentinel-1 file. Give it a key per corridor. */
export function SplitCompare({ id, data }: { id: string; data: CorridorData }) {
  const [s1, setS1] = useState<S1Pair | null>(null);

  useEffect(() => {
    const ctl = new AbortController();
    fetch(`/data/compare-${id}.json`, { signal: ctl.signal })
      .then((r) => (r.ok ? (r.json() as Promise<S1Pair>) : null))
      .then(setS1)
      .catch(() => {});
    return () => ctl.abort();
  }, [id]);

  if (!s1) return null;
  const k = closestPair(data.pair_dates, s1);
  if (k === null) return null;
  const pair = data.pair_dates[k];
  const bySegment = new Map(data.segments.map((s) => [s.segment, s.step_cm[k] ?? null]));
  const nisar = s1.segments.map((n) => bySegment.get(n) ?? null);
  const { n, rmsCm, correlation } = agreement(nisar, s1.steps_cm);
  const scale = Math.max(1, ...[...nisar, ...s1.steps_cm].map((v) => Math.abs(v ?? 0)));

  return (
    <section className={styles.terrain} aria-labelledby="compare-heading">
      <h2 id="compare-heading">NISAR and Sentinel-1, side by side</h2>
      <Bars values={nisar} scale={scale} label={`NISAR L-band, ${pair.reference} to ${pair.secondary}`} />
      <Bars values={s1.steps_cm} scale={scale} label={`Sentinel-1 C-band, ${s1.reference} to ${s1.secondary}`} />
      <p className={styles.note}>
        One bar per 500 m segment, same scale (±{scale.toFixed(1)} cm); up is toward the satellite. Over {n}{" "}
        segments both measured, the two differ by {rmsCm?.toFixed(1) ?? "–"} cm (root mean square) and their
        correlation is {correlation?.toFixed(2) ?? "–"}. The dates are not the same and the satellites look from
        different angles, so this is a rough check, not a like-for-like comparison. At this size atmosphere and
        noise can explain the difference.
      </p>
      <details className={styles.note}>
        <summary>Values per segment</summary>
        <table className={styles.list}>
          <thead>
            <tr>
              <th scope="col">Segment</th>
              <th scope="col">NISAR</th>
              <th scope="col">Sentinel-1</th>
            </tr>
          </thead>
          <tbody>
            {s1.segments.map((seg, i) => (
              <tr key={seg}>
                <td>{seg}</td>
                <td>{nisar[i]?.toFixed(2) ?? "–"} cm</td>
                <td>{s1.steps_cm[i]?.toFixed(2) ?? "–"} cm</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}
