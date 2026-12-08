import { CM_PER_FRINGE, peakDisplacementCm } from "@/lib/field";
import styles from "./Fringe.module.css";

const TICKS = 4;

/**
 * The fringe used literally as a ruler: one tick per 11.9 cm, with the
 * current synthetic peak marked. Decorative; the table carries the numbers.
 */
export function DepthRuler({ t }: { t: number }) {
  const peak = Math.abs(peakDisplacementCm(t));
  const span = TICKS * CM_PER_FRINGE;
  const pos = Math.min(1, peak / span);
  return (
    <div className={styles.ruler} aria-hidden="true">
      <span className={styles.rulerTitle}>LOS depth</span>
      <div className={styles.rulerTrack}>
        {Array.from({ length: TICKS + 1 }, (_, i) => (
          <span key={i} className={styles.rulerTick} style={{ top: `${(i / TICKS) * 100}%` }}>
            <span>{(i * CM_PER_FRINGE).toFixed(1)}</span>
          </span>
        ))}
        <span className={styles.rulerFill} style={{ height: `${pos * 100}%` }} />
        <span className={styles.rulerMark} style={{ top: `${pos * 100}%` }}>
          {peak.toFixed(1)} cm
        </span>
      </div>
      <span className={styles.rulerTitle}>cm · 1 tick = 1 fringe</span>
    </div>
  );
}
