import styles from "./FringeTeaser.module.css";

/**
 * CSS-only stand-in for the WarpTerrain + FringeShader stage. Cyclic colour
 * bands evoke an interferogram; it is decorative and says so. The real
 * shader stage replaces this in Phase 4.
 */
export function FringeTeaser() {
  return (
    <figure className={styles.stage}>
      <div className={styles.fringes} aria-hidden="true" />
      <div className={styles.scan} aria-hidden="true" />
      <figcaption className={styles.caption}>
        <span className={styles.sticker}>Illustration</span>
        Decorative fringe pattern, not measured data. The 3D terrain stage arrives in Phase 4.
      </figcaption>
    </figure>
  );
}
