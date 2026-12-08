import styles from "./Marquee.module.css";

type MarqueeProps = {
  items: readonly string[];
  /** Accessible summary; the scrolling copy is hidden from assistive tech. */
  label: string;
  tone?: "accent" | "plain";
};

/**
 * Kinetic ticker. The list is rendered twice so the loop is seamless; the
 * duplicate is aria-hidden. Under prefers-reduced-motion it stops and wraps.
 */
export function Marquee({ items, label, tone = "plain" }: MarqueeProps) {
  return (
    <section className={`${styles.marquee} ${tone === "accent" ? styles.accent : ""}`} aria-label={label}>
      <ul className={styles.track}>
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      <ul className={styles.track} aria-hidden="true">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  );
}
