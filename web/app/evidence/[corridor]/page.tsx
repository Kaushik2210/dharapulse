import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { PrintButton } from "@/components/evidence/PrintButton";
import { ProfileChart } from "@/components/evidence/ProfileChart";
import styles from "@/components/evidence/Evidence.module.css";
import { CM_PER_FRINGE } from "@/lib/field";
import { CORRIDORS, findCorridor } from "@/lib/corridors";
import { largestSegments, pairStats, resultSentence, sentinel1Text } from "@/lib/evidence";
import { limitations, status } from "@/lib/status";

export function generateStaticParams() {
  return CORRIDORS.map((c) => ({ corridor: c.id }));
}

export async function generateMetadata({ params }: { params: Promise<{ corridor: string }> }): Promise<Metadata> {
  const entry = findCorridor((await params).corridor);
  return { title: entry ? `Evidence sheet: ${entry.label} — DharaPulse` : "Evidence sheet — DharaPulse" };
}

export default async function EvidenceSheet({ params }: { params: Promise<{ corridor: string }> }) {
  const entry = findCorridor((await params).corridor);
  if (!entry) notFound();
  const { data, label, caveat } = entry;

  const pairs = pairStats(data);
  const top = largestSegments(data, 8);
  const first = data.pair_dates[0]?.reference;
  const last = data.pair_dates.at(-1)?.secondary;
  const km = (data.segments.at(-1)?.along_track_m[1] ?? 0) / 1000;
  const measured = data.segments.filter((s) => s.cumulative_cm !== null).length;
  const t = data.thresholds;

  return (
    <div className={styles.page}>
      <div className={styles.toolbar}>
        <Link href="/">Back to DharaPulse</Link>
        <PrintButton />
      </div>

      <main id="main" className={styles.sheet}>
        <header className={styles.head}>
          <p className={styles.kicker}>DharaPulse · Evidence sheet</p>
          <h1>{label}</h1>
          <p className={styles.meta}>
            NISAR L-band, track {data.track} · {first} to {last} · {data.pair_dates.length} pairs of 12 days ·{" "}
            {km.toFixed(1)} km in {data.segments.length} segments of 500 m · figures as of {status.asOf}
          </p>
        </header>

        <section aria-labelledby="result-h" className={data.n_alerts > 0 ? styles.resultAlert : styles.result}>
          <h2 id="result-h">Result</h2>
          <p>{resultSentence(data)}</p>
          <p className={styles.small}>
            {measured} of {data.segments.length} segments have a full set of measurements.{" "}
            {data.n_flagged_segment_pairs} segment-pair(s) were flagged by the gate before the consistency
            rule was applied.
          </p>
          {caveat && <p className={styles.caveat}>{caveat}</p>}
        </section>

        {data.alerts.length > 0 && (
          <section aria-labelledby="alerts-h">
            <h2 id="alerts-h">Alerts and their evidence</h2>
            {data.alerts.map((a) => (
              <article key={a.segment} className={styles.alertCard}>
                <h3>
                  Segment {a.segment}, {(a.along_track_m[0] / 1000).toFixed(1)} to{" "}
                  {(a.along_track_m[1] / 1000).toFixed(1)} km
                </h3>
                <p>
                  {a.finding}. Total {a.total_los_cm.toFixed(2)} cm, {a.sign_meaning}, over pairs{" "}
                  {a.pairs.map((p) => `${p.reference} to ${p.secondary}`).join("; ")}.
                </p>
                <p>{sentinel1Text(a.sentinel1)}</p>
                <dl className={styles.evidence}>
                  <dt>Granules</dt>
                  <dd>{a.evidence.granule_ids.join(", ")}</dd>
                  <dt>Product</dt>
                  <dd>
                    stream {a.evidence.stream}, product {a.evidence.product_version}, COG code{" "}
                    {a.evidence.cog_code_version}, analysis code {a.evidence.code_version}
                  </dd>
                </dl>
              </article>
            ))}
          </section>
        )}

        <section aria-labelledby="profile-h">
          <h2 id="profile-h">Motion along the line</h2>
          <ProfileChart data={data} />
        </section>

        <section aria-labelledby="pairs-h">
          <h2 id="pairs-h">Each 12-day pair</h2>
          <div className={styles.tableWrap}>
          <table className={styles.table}>
            <caption>Spread of the 500 m segment steps in each pair, after ionosphere correction and referencing to stable ground.</caption>
            <thead>
              <tr>
                <th scope="col">Reference</th>
                <th scope="col">Secondary</th>
                <th scope="col">Segments measured</th>
                <th scope="col">Spread (cm)</th>
                <th scope="col">Largest step (cm)</th>
              </tr>
            </thead>
            <tbody>
              {pairs.map((p) => (
                <tr key={p.reference}>
                  <td>{p.reference}</td>
                  <td>{p.secondary}</td>
                  <td>{p.measured}</td>
                  <td>{p.spreadCm.toFixed(2)}</td>
                  <td>{p.maxAbsCm.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        </section>

        <section aria-labelledby="top-h">
          <h2 id="top-h">Eight largest totals</h2>
          <div className={styles.tableWrap}>
          <table className={styles.table}>
            <caption>
              Total line-of-sight motion over the window. One fringe is {CM_PER_FRINGE.toFixed(1)} cm. Positive is
              toward the satellite.
            </caption>
            <thead>
              <tr>
                <th scope="col">Segment</th>
                <th scope="col">Along the line (km)</th>
                <th scope="col">Total LOS (cm)</th>
                <th scope="col">Fringes</th>
              </tr>
            </thead>
            <tbody>
              {top.map((s) => (
                <tr key={s.segment}>
                  <th scope="row">{s.segment}</th>
                  <td>
                    {(s.along_track_m[0] / 1000).toFixed(1)} to {(s.along_track_m[1] / 1000).toFixed(1)}
                  </td>
                  <td>{s.cumulative_cm.toFixed(2)}</td>
                  <td>{(Math.abs(s.cumulative_cm) / CM_PER_FRINGE).toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        </section>

        <section aria-labelledby="method-h">
          <h2 id="method-h">How this was made</h2>
          <p>
            Each 12-day NISAR L2 GUNW pair is converted to line-of-sight motion, the product&apos;s
            ionosphere screen is subtracted, pixels below coherence 0.3 and outside the largest connected
            component are dropped, and everything is referenced to the median of stable ground outside the
            200 m corridor buffer. Each 500 m segment takes the median of its pixels. A segment-pair is flagged
            when its step exceeds the larger of {t.abs_floor_cm} cm and {t.z} times the scene spread; an alert
            needs {t.min_consecutive} or more consecutive flagged pairs with the same sign.
          </p>
          <p className={styles.small}>
            These thresholds are placeholders and have not been backtested against known events.
          </p>
        </section>

        <section aria-labelledby="limits-h">
          <h2 id="limits-h">What this can and cannot tell you</h2>
          <ul className={styles.list}>
            {limitations.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </section>

        <footer className={styles.foot}>
          <p>{data.attribution}</p>
          <p>
            Open data from NASA, ISRO and OpenStreetMap contributors. Software licensed Apache-2.0. This sheet is
            not a safety assessment.
          </p>
        </footer>
      </main>
    </div>
  );
}
