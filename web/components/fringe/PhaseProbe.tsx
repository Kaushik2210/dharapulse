import { displacementCm, fringeCount, phaseRad, wrapPhase } from "@/lib/field";
import styles from "./Fringe.module.css";

export type ProbePoint = { x: number; y: number; u: number; v: number };

/**
 * Survey crosshair that reads the field under the pointer. Mouse/pen
 * enhancement only: the same numbers are in the table view, so it is hidden
 * from assistive tech.
 */
export function PhaseProbe({ point, t }: { point: ProbePoint | null; t: number }) {
  if (!point) return null;
  const d = displacementCm(point.u, point.v, t);
  const wrapped = wrapPhase(phaseRad(d));
  const flipLeft = point.u > 0.72;
  const flipUp = point.v < 0.3;
  return (
    <div className={styles.probeLayer} aria-hidden="true">
      <span className={styles.hairH} style={{ top: point.y }} />
      <span className={styles.hairV} style={{ left: point.x }} />
      <span className={styles.coordX} style={{ left: point.x }}>
        u {point.u.toFixed(3)}
      </span>
      <span className={styles.coordY} style={{ top: point.y }}>
        v {point.v.toFixed(3)}
      </span>
      <div
        className={styles.probe}
        style={{
          left: point.x,
          top: point.y,
          transform: `translate(${flipLeft ? "calc(-100% - 14px)" : "14px"}, ${flipUp ? "calc(-100% - 14px)" : "14px"})`,
        }}
      >
        <dl>
          <div>
            <dt>LOS</dt>
            <dd>{d.toFixed(1)} cm</dd>
          </div>
          <div>
            <dt>Fringes</dt>
            <dd>{fringeCount(d).toFixed(2)}</dd>
          </div>
          <div>
            <dt>Phase</dt>
            <dd>{wrapped.toFixed(2)} rad</dd>
          </div>
        </dl>
        <span className={styles.probeNote}>synthetic</span>
      </div>
    </div>
  );
}
