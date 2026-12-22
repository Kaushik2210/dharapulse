"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import type { CorridorEntry } from "@/lib/corridors";
import { analytics } from "@/lib/mapdata";
import type { Summary } from "@/lib/observations";
import styles from "./Map.module.css";
import { SplitCompare } from "./SplitCompare";
import { TerrainView } from "./TerrainView";

const CorridorMap = dynamic(() => import("./CorridorMap"), { ssr: false });

type Live = {
  checkedAt: string;
  nisar: Summary | null;
  sentinel1: { count: number; latest: string | null; daysSince: number | null } | null;
};

function useLive(id: string) {
  const [state, setState] = useState<{ id: string; live: Live | null; failed: boolean } | null>(null);
  useEffect(() => {
    const ctl = new AbortController();
    fetch(`/api/observations?corridor=${id}`, { signal: ctl.signal })
      .then((r) => (r.ok ? (r.json() as Promise<Live>) : Promise.reject(new Error(String(r.status)))))
      .then((live) => setState({ id, live, failed: false }))
      .catch((e: unknown) => {
        if ((e as Error).name !== "AbortError") setState({ id, live: null, failed: true });
      });
    return () => ctl.abort();
  }, [id]);
  const fresh = state?.id === id ? state : null;
  return { live: fresh?.live ?? null, failed: fresh?.failed ?? false, loading: fresh === null };
}

const ago = (d: number | null) => (d === null ? "none found" : d === 0 ? "today" : `${d} day${d === 1 ? "" : "s"} ago`);

export function MapExplorer({ corridors }: { corridors: CorridorEntry[] }) {
  const [index, setIndex] = useState(0);
  const [picked, setPicked] = useState<number | null>(null);
  const entry = corridors[index];
  const stats = useMemo(() => analytics(entry.data), [entry]);
  const { live, failed, loading } = useLive(entry.id);
  const measured = entry.data.segments
    .filter((s) => s.cumulative_cm !== null)
    .sort((a, b) => Math.abs(b.cumulative_cm as number) - Math.abs(a.cumulative_cm as number))
    .slice(0, 8);
  const pickedSeg = entry.data.segments.find((s) => s.segment === picked);
  const first = entry.data.pair_dates[0]?.reference;
  const last = entry.data.pair_dates.at(-1)?.secondary;

  return (
    <>
      <div className={styles.tabs}>
        {corridors.map((c, i) => (
          <button key={c.id} type="button" aria-pressed={i === index} onClick={() => { setIndex(i); setPicked(null); }}>
            {c.label}
          </button>
        ))}
      </div>
      <div className={styles.shell}>
        <div>
          <CorridorMap data={entry.data} onPick={setPicked} />
          <div className={styles.legend} aria-hidden="true">
            <span>away from satellite</span>
            <span className={styles.ramp} />
            <span>toward</span>
          </div>
          <p className={styles.note}>
            Each 500 m stretch is coloured by its total line-of-sight motion over {first} to {last} (NISAR path{" "}
            {entry.data.track}). Dashed grey: no coherent pixels. Map © OpenStreetMap contributors.
          </p>
        </div>
        <aside>
          <section className={styles.panel} aria-live="polite">
            <h2><span className={styles.live} aria-hidden="true" />Satellite feed</h2>
            {loading && <p className={styles.muted}>Asking the NASA archive…</p>}
            {failed && <p className={styles.muted}>The archive did not answer just now. Try again in a minute.</p>}
            {live && (
              <>
                <dl className={styles.stats}>
                  <div><dt>Newest NISAR pair</dt><dd>{live.nisar?.latestSecondary ?? "none"}</dd></div>
                  <div><dt>NISAR, age</dt><dd>{ago(live.nisar?.daysSince ?? null)}</dd></div>
                  <div><dt>Newest Sentinel-1</dt><dd>{live.sentinel1?.latest ?? "none"}</dd></div>
                  <div><dt>Sentinel-1, age</dt><dd>{ago(live.sentinel1?.daysSince ?? null)}</dd></div>
                </dl>
                <p className={styles.note}>
                  Next NISAR pass, estimated from the 12-day cycle: <strong>{live.nisar?.nextEstimate ?? "unknown"}</strong>.
                  Checked {new Date(live.checkedAt).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}.
                  This is when scenes were recorded, not live ground motion; a pair is only analysed here after I process it.
                </p>
              </>
            )}
          </section>
          <section className={styles.panel}>
            <h2>This corridor</h2>
            <dl className={styles.stats}>
              <div><dt>Segments measured</dt><dd>{stats.measured} of {stats.segments}</dd></div>
              <div><dt>Coverage</dt><dd>{stats.coveragePct}%</dd></div>
              <div><dt>Median total</dt><dd>{stats.medianAbsCm ?? "–"} cm</dd></div>
              <div><dt>Largest total</dt><dd>{stats.largestAbsCm ?? "–"} cm</dd></div>
              <div><dt>Pairs analysed</dt><dd>{entry.data.pair_dates.length}</dd></div>
              <div><dt>Alerts</dt><dd>{entry.data.n_alerts}</dd></div>
            </dl>
            <p className={styles.note}>
              The noise floor is about 1 cm per segment per pair, and no segment passed the consistency gate, so
              none of these totals is read as ground movement. Thresholds are placeholders. <Link className={styles.link} href={`/evidence/${entry.id}`}>Open the evidence sheet</Link>.
            </p>
            {entry.caveat && <p className={styles.note}>{entry.caveat}</p>}
          </section>
          <section className={styles.panel}>
            <h2>{pickedSeg ? `Segment ${pickedSeg.segment}` : "Largest totals"}</h2>
            {pickedSeg ? (
              <p className={styles.note}>
                {(pickedSeg.along_track_m[0] / 1000).toFixed(1)} to {(pickedSeg.along_track_m[1] / 1000).toFixed(1)} km
                along the line. Total {pickedSeg.cumulative_cm?.toFixed(2)} cm; per pair{" "}
                {pickedSeg.step_cm.map((v) => (v === null ? "–" : v.toFixed(2))).join(", ")} cm.{" "}
                <button type="button" className={styles.link} onClick={() => setPicked(null)}>Back to list</button>
              </p>
            ) : (
              <table className={styles.list}>
                <thead><tr><th scope="col">Segment</th><th scope="col">Along line</th><th scope="col">Total</th></tr></thead>
                <tbody>
                  {measured.map((s) => (
                    <tr key={s.segment} data-active={s.segment === picked}>
                      <td>{s.segment}</td>
                      <td>{(s.along_track_m[0] / 1000).toFixed(1)} km</td>
                      <td>{(s.cumulative_cm as number).toFixed(2)} cm</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        </aside>
      </div>
      <SplitCompare key={`compare-${entry.id}`} id={entry.id} data={entry.data} />
      <TerrainView key={entry.id} id={entry.id} data={entry.data} />
    </>
  );
}
