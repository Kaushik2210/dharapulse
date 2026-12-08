"use client";

import dynamic from "next/dynamic";
import { type PointerEvent, type ReactNode, useRef, useState } from "react";

import { useReducedMotion } from "@/hooks/useReducedMotion";
import { useScrollProgress } from "@/hooks/useScrollProgress";
import { PAIRS, TRACK_LABEL, timeForPair } from "@/lib/field";
import { DepthRuler } from "./DepthRuler";
import { FringeLegend } from "./FringeLegend";
import { PhaseProbe, type ProbePoint } from "./PhaseProbe";
import styles from "./Fringe.module.css";

const FringeCanvas = dynamic(() => import("./FringeCanvas"), {
  ssr: false,
  loading: () => <div className={styles.canvasFallback} />,
});

const LAST = PAIRS.length - 1;
const DAY_MS = 86_400_000;
const dayOf = (iso: string) => Date.parse(`${iso}T00:00:00Z`) / DAY_MS;
const FIRST_DAY = dayOf(PAIRS[0].reference);
const TOTAL_DAYS = dayOf(PAIRS[LAST].secondary) - FIRST_DAY;

/**
 * The hero: a full-bleed synthetic interferogram that deepens as you scroll
 * through three real 12-day pair dates. With reduced motion there is no scroll
 * scrub; the pair buttons are the only control.
 */
export function FringeStage({ children }: { children: ReactNode }) {
  const reduced = useReducedMotion();
  const sectionRef = useRef<HTMLElement>(null);
  const scrolled = useScrollProgress(sectionRef, !reduced);
  const [pickedPair, setPickedPair] = useState(LAST);
  const [probe, setProbe] = useState<ProbePoint | null>(null);

  const t = reduced ? timeForPair(pickedPair) : scrolled;
  const activePair = Math.round(t * LAST);
  const pair = PAIRS[activePair];

  const choosePair = (i: number) => {
    setPickedPair(i);
    const el = sectionRef.current;
    if (reduced || !el) return;
    const travel = el.offsetHeight - window.innerHeight;
    const top = el.getBoundingClientRect().top + window.scrollY;
    window.scrollTo({ top: top + timeForPair(i) * travel, behavior: "smooth" });
  };

  const onPointerMove = (e: PointerEvent<HTMLDivElement>) => {
    if (e.pointerType === "touch") return;
    const box = e.currentTarget.getBoundingClientRect();
    const x = e.clientX - box.left;
    const y = e.clientY - box.top;
    setProbe({ x, y, u: x / box.width, v: 1 - y / box.height });
  };

  return (
    <section
      ref={sectionRef}
      className={reduced ? styles.stageStill : styles.stage}
      aria-labelledby="hero-title"
    >
      <div
        className={styles.sticky}
        onPointerMove={onPointerMove}
        onPointerLeave={() => setProbe(null)}
      >
        <div className={styles.canvas}>
          <FringeCanvas t={t} />
        </div>

        <p className={styles.syntheticTag}>
          Synthetic field. Illustration, not measured data. Colour cycles are to scale; the
          pattern is not a real place.
        </p>

        <div className={styles.copy}>{children}</div>

        <div className={styles.controls}>
          <div className={styles.pairMeta}>
            <span className={styles.pairLabel}>
              Pair {String(activePair + 1).padStart(2, "0")} / {String(PAIRS.length).padStart(2, "0")}
              {" · "}day {dayOf(pair.secondary) - FIRST_DAY} of {TOTAL_DAYS}
            </span>
            <span className={styles.pairDates}>
              {pair.reference} → {pair.secondary}
            </span>
            <span className={styles.pairTrack}>{TRACK_LABEL} (real dates)</span>
          </div>
          <div className={styles.stepper} role="group" aria-label="Show cumulative motion up to pair">
            {PAIRS.map((p, i) => (
              <button
                key={p.secondary}
                type="button"
                className={styles.stepButton}
                aria-pressed={i === activePair}
                onClick={() => choosePair(i)}
              >
                {i + 1}
                <span className="sr-only">
                  : {p.reference} to {p.secondary}
                </span>
              </button>
            ))}
          </div>
          <FringeLegend />
        </div>

        <DepthRuler t={t} />
        <PhaseProbe point={probe} t={t} />
      </div>
    </section>
  );
}
