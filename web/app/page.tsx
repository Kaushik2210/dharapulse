import { FringeTeaser } from "@/components/FringeTeaser";
import { Marquee } from "@/components/Marquee";
import { limitations, status, tickerItems } from "@/lib/status";
import styles from "./page.module.css";

export default function Home() {
  return (
    <>
      <div className={styles.grain} aria-hidden="true" />
      <header className={styles.topbar}>
        <span className={styles.wordmark}>DharaPulse</span>
        <span className={styles.sticker}>{status.phase}</span>
      </header>

      <Marquee label="Live corridor stats" items={tickerItems} tone="accent" />

      <main id="main" className={styles.main}>
        <section className={styles.hero} aria-labelledby="hero-title">
          <p className={styles.kicker}>Ground-motion alerts · Indian corridors</p>
          <h1 id="hero-title" className={styles.title}>
            The ground <span className={styles.titleWarp}>moves.</span>
          </h1>
          <p className={styles.lede}>
            DharaPulse watches rail, metro, highway and dam corridors with NASA-ISRO NISAR L-band
            radar, checks every change against Sentinel-1, and raises an alert only when
            consecutive 12-day pairs agree. Every alert carries its evidence.
          </p>
          <span className={styles.numeral} aria-hidden="true">
            {status.postingM}M
          </span>
        </section>

        <div className={styles.hazard} aria-hidden="true" />

        <section className={styles.grid} aria-label="Project status">
          <FringeTeaser />

          <dl className={styles.stats}>
            <div>
              <dt>Corridors</dt>
              <dd>{status.corridors}</dd>
            </div>
            <div>
              <dt>Validated pairs</dt>
              <dd>{status.validatedPairs}</dd>
            </div>
            <div>
              <dt>Tracks</dt>
              <dd>{status.tracksOverBengaluru}</dd>
            </div>
            <div className={styles.alertStat}>
              <dt>Active alerts</dt>
              <dd>{status.alerts}</dd>
            </div>
          </dl>
        </section>

        <section className={styles.limits} aria-labelledby="limits-title">
          <h2 id="limits-title">What this can and cannot tell you</h2>
          <ol>
            {limitations.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ol>
        </section>
      </main>

      <footer className={styles.footer}>
        <span>Apache-2.0 · open data from NASA, ISRO, ESA and OpenStreetMap contributors</span>
        <span>Figures as of {status.asOf}</span>
      </footer>
    </>
  );
}
