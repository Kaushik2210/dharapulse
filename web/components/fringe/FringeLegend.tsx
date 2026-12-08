import { CM_PER_FRINGE, paletteCssStops } from "@/lib/field";
import styles from "./Fringe.module.css";

/** One full colour cycle with its physical scale. Colours come from lib/field.ts. */
export function FringeLegend() {
  return (
    <figure className={styles.legend}>
      <div
        className={styles.legendStrip}
        style={{ background: `linear-gradient(90deg, ${paletteCssStops()})` }}
        aria-hidden="true"
      />
      <div className={styles.legendEnds} aria-hidden="true">
        <span>0 cm</span>
        <span>{CM_PER_FRINGE.toFixed(1)} cm</span>
      </div>
      <figcaption className={styles.legendScale}>
        One colour cycle = one fringe = {CM_PER_FRINGE.toFixed(1)} cm line-of-sight
      </figcaption>
    </figure>
  );
}
