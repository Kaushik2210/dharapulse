import { type EvidenceData, profileBars } from "@/lib/evidence";
import styles from "./Evidence.module.css";

const W = 680;
const H = 220;
const M = { l: 44, r: 8, t: 12, b: 34 };

/** Total line-of-sight motion per 500 m segment, laid out along the line. Static SVG so it prints sharply. */
export function ProfileChart({ data }: { data: EvidenceData }) {
  const { lengthKm, bars, gaps, maxAbsCm } = profileBars(data);
  const plotW = W - M.l - M.r;
  const plotH = H - M.t - M.b;
  const x = (km: number) => M.l + (km / lengthKm) * plotW;
  const mid = M.t + plotH / 2;
  const y = (cm: number) => mid - (cm / maxAbsCm) * (plotH / 2);
  const barW = Math.max(1, (0.5 / lengthKm) * plotW - 0.6);
  const ticks = [-maxAbsCm, 0, maxAbsCm];
  const kmTicks = Array.from({ length: Math.floor(lengthKm / 10) + 1 }, (_, i) => i * 10);

  return (
    <figure className={styles.figure}>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-labelledby="profile-title profile-desc">
        <title id="profile-title">Total line-of-sight motion along the corridor</title>
        <desc id="profile-desc">
          {bars.length} of {data.segments.length} segments have a full set of measurements. The same
          numbers are in the tables below.
        </desc>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={M.l} x2={W - M.r} y1={y(t)} y2={y(t)} className={t === 0 ? styles.axis : styles.grid} />
            <text x={M.l - 6} y={y(t) + 4} textAnchor="end" className={styles.tick}>
              {t > 0 ? "+" : ""}
              {t.toFixed(t === 0 ? 0 : 1)}
            </text>
          </g>
        ))}
        {kmTicks.map((km) => (
          <text key={km} x={x(km)} y={H - M.b + 16} textAnchor="middle" className={styles.tick}>
            {km}
          </text>
        ))}
        {bars.map((b) => (
          <rect
            key={b.segment}
            x={x(b.midKm) - barW / 2}
            y={Math.min(y(0), y(b.cm))}
            width={barW}
            height={Math.max(0.5, Math.abs(y(b.cm) - y(0)))}
            className={styles.bar}
          />
        ))}
        {gaps.map((g) => (
          <line key={g.segment} x1={x(g.midKm)} x2={x(g.midKm)} y1={mid - 3} y2={mid + 3} className={styles.gap} />
        ))}
        <text x={M.l + plotW / 2} y={H - 4} textAnchor="middle" className={styles.tick}>
          distance along the line, km
        </text>
        <text transform={`translate(11 ${mid}) rotate(-90)`} textAnchor="middle" className={styles.tick}>
          total LOS, cm
        </text>
      </svg>
      <figcaption>
        Total line-of-sight motion per 500 m segment over the whole window. Positive is toward the satellite.
        Grey ticks mark segments without enough coherent pixels to measure. Same vertical scale in
        every segment; no exaggeration.
      </figcaption>
    </figure>
  );
}
