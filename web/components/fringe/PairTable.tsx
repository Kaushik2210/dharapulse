import {
  CM_PER_FRINGE,
  PAIRS,
  TRACK_LABEL,
  fringeCount,
  peakDisplacementCm,
  timeForPair,
} from "@/lib/field";
import styles from "./Fringe.module.css";

/** The same numbers the fringe picture shows, as a table. */
export function PairTable() {
  return (
    <details className={styles.tableToggle}>
      <summary>Show the picture as a table</summary>
      <table className={styles.table}>
        <caption>
          Synthetic peak line-of-sight motion after each pair. {TRACK_LABEL}; dates are real,
          motion is illustrative. One fringe = {CM_PER_FRINGE.toFixed(2)} cm.
        </caption>
        <thead>
          <tr>
            <th scope="col">Pair</th>
            <th scope="col">Reference</th>
            <th scope="col">Secondary</th>
            <th scope="col">Peak LOS (cm)</th>
            <th scope="col">Fringes at peak</th>
          </tr>
        </thead>
        <tbody>
          {PAIRS.map((p, i) => {
            const peak = peakDisplacementCm(timeForPair(i));
            return (
              <tr key={p.secondary}>
                <th scope="row">{i + 1}</th>
                <td>{p.reference}</td>
                <td>{p.secondary}</td>
                <td>{peak.toFixed(1)}</td>
                <td>{fringeCount(peak).toFixed(1)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </details>
  );
}
