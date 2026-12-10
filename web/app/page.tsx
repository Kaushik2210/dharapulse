import { FringeStage } from "@/components/fringe/FringeStage";
import { PairTable } from "@/components/fringe/PairTable";
import { RibbonStage } from "@/components/ribbon/RibbonStage";
import konkan from "../public/data/konkan-railway-chiplun-ratnagiri.json";
import purple from "../public/data/bengaluru-metro-purple-line.json";
import type { CorridorData } from "@/lib/curtain";
import { CM_PER_FRINGE, WAVELENGTH_CM, paletteCssStops } from "@/lib/field";
import { limitations, status } from "@/lib/status";
import styles from "./page.module.css";

const cmPerFringe = CM_PER_FRINGE.toFixed(1);

export default function Home() {
  return (
    <>
      <header className={styles.topbar}>
        <span className={styles.wordmark}>DharaPulse</span>
        <span className={styles.phase}>{status.phase}</span>
      </header>

      <main id="main">
        <FringeStage>
          <p className={styles.kicker}>Ground-motion alerts for Indian corridors</p>
          <h1 id="hero-title" className={styles.title}>
            Every fringe is{" "}
            <span className={styles.measure}>
              {cmPerFringe} cm
              <span
                className={styles.measureBar}
                style={{ background: `linear-gradient(90deg, ${paletteCssStops()})` }}
                aria-hidden="true"
              />
            </span>{" "}
            of moving ground.
          </h1>
          <p className={styles.lede}>
            DharaPulse watches rail, metro, highway and dam corridors with NASA-ISRO NISAR L-band
            radar and raises an alert only when consecutive 12-day pairs agree. Scroll to watch motion build up. Hover to read it.
          </p>
        </FringeStage>

        <div className={styles.sections}>
          <section className={styles.section} aria-labelledby="read-title">
            <header className={styles.sectionHead}>
              <span className={styles.index} aria-hidden="true">01</span>
              <h2 id="read-title">How to read a fringe</h2>
            </header>
            <div className={styles.sectionBody}>
            <ol className={styles.steps}>
              <li>
                <strong>One colour cycle is one fringe.</strong> NISAR&apos;s L-band wavelength is{" "}
                {WAVELENGTH_CM.toFixed(2)} cm. The radar travels there and back, so one full cycle
                means the ground moved {cmPerFringe} cm toward or away from the satellite.
              </li>
              <li>
                <strong>Count the rings, not the colours.</strong> Tight rings mean steep motion
                gradients. Wide flat colour means calm ground.
              </li>
              <li>
                <strong>It is line-of-sight motion.</strong> The satellite looks sideways, so this is
                motion along that slant, not straight down. Two viewing directions are needed to
                split vertical from horizontal.
              </li>
            </ol>
            <PairTable />
            </div>
          </section>

          <section className={styles.section} aria-labelledby="real-title">
            <header className={styles.sectionHead}>
              <span className={styles.index} aria-hidden="true">02</span>
              <h2 id="real-title">Real measurements, segment by segment</h2>
            </header>
            <div className={styles.sectionBody}>
              <RibbonStage
                corridors={[
                  {
                    label: "Bengaluru Purple Line",
                    data: purple as unknown as CorridorData,
                    caveat:
                      "The dip at the Challaghatta end is probably not ground movement. A second NISAR track (path 12, 25 October to 30 November 2026) measures only -0.1 to -0.3 cm there. Atmospheric delay is the likely cause, but that is not yet confirmed.",
                  },
                  { label: "Konkan Railway", data: konkan as unknown as CorridorData },
                ]}
              />
            </div>
          </section>

          <section className={styles.section} aria-labelledby="status-title">
            <header className={styles.sectionHead}>
              <span className={styles.index} aria-hidden="true">03</span>
              <h2 id="status-title">Where the project is</h2>
            </header>
            <div className={styles.sectionBody}>
            <dl className={styles.stats}>
              <div>
                <dt>Corridors</dt>
                <dd>{status.corridors}</dd>
              </div>
              <div>
                <dt>NISAR pairs analysed</dt>
                <dd>{status.pairsAnalysed}</dd>
              </div>
              <div>
                <dt>NISAR tracks used</dt>
                <dd>{status.tracksUsed}</dd>
              </div>
              <div>
                <dt>Alerts raised</dt>
                <dd>{status.alerts}</dd>
              </div>
            </dl>
            <p className={styles.note}>
              Counts as of {status.asOf}. The fringe picture at the top is illustrative; the
              corridor view uses real NISAR measurements. Alert thresholds are placeholders and
              have not been backtested.
            </p>
            </div>
          </section>

          <section className={styles.section} aria-labelledby="limits-title">
            <header className={styles.sectionHead}>
              <span className={styles.index} aria-hidden="true">04</span>
              <h2 id="limits-title">What this can and cannot tell you</h2>
            </header>
            <div className={styles.sectionBody}>
            <ol className={styles.limits}>
              {limitations.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ol>
            </div>
          </section>
        </div>
      </main>

      <footer className={styles.footer}>
        <p className={styles.footerFigure} aria-hidden="true">
          {CM_PER_FRINGE.toFixed(2)}
          <span>cm</span>
        </p>
        <span>Apache-2.0 · open data from NASA, ISRO, ESA and OpenStreetMap contributors</span>
        <span>Figures as of {status.asOf}</span>
      </footer>
    </>
  );
}
