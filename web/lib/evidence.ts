/** The numbers and wording on a corridor's evidence sheet. Pure functions, no layout. */

import type { CorridorData } from "./curtain.ts";

/** The only wording an alert may carry. It matches the analysis output. */
export const FINDING = "anomalous displacement detected, needs expert review";

export type AlertEvidence = {
  segment: number;
  along_track_m: [number, number];
  sign: number;
  sign_meaning: string;
  total_los_cm: number;
  finding: string;
  pairs: { reference: string; secondary: string }[];
  evidence: {
    granule_ids: string[];
    stream: string;
    product_version: string;
    cog_code_version: string;
    code_version: string;
    cog_paths: string[];
  };
};

export type EvidenceData = CorridorData & {
  n_flagged_segment_pairs: number;
  alerts: AlertEvidence[];
};

export type PairStat = {
  reference: string;
  secondary: string;
  measured: number;
  /** Population standard deviation of the measured 12-day steps, in cm. */
  spreadCm: number;
  maxAbsCm: number;
};

export function pairStats(data: EvidenceData): PairStat[] {
  return data.pair_dates.map((p, k) => {
    const steps = data.segments.map((s) => s.step_cm[k]).filter((v): v is number => v !== null);
    const n = steps.length;
    const mean = n ? steps.reduce((a, b) => a + b, 0) / n : 0;
    const spread = n ? Math.sqrt(steps.reduce((a, b) => a + (b - mean) ** 2, 0) / n) : 0;
    return {
      reference: p.reference,
      secondary: p.secondary,
      measured: n,
      spreadCm: spread,
      maxAbsCm: steps.reduce((m, v) => Math.max(m, Math.abs(v)), 0),
    };
  });
}

export function largestSegments(data: EvidenceData, n: number) {
  return data.segments
    .filter((s): s is typeof s & { cumulative_cm: number } => s.cumulative_cm !== null)
    .sort((a, b) => Math.abs(b.cumulative_cm) - Math.abs(a.cumulative_cm))
    .slice(0, n);
}

export type ProfileBar = { segment: number; midKm: number; cm: number };

/** Bars for the along-the-line profile; segments without a full set of measurements stay out. */
export function profileBars(data: EvidenceData) {
  const lengthKm = (data.segments.at(-1)?.along_track_m[1] ?? 0) / 1000;
  const bars: ProfileBar[] = [];
  const gaps: { segment: number; midKm: number }[] = [];
  for (const s of data.segments) {
    const midKm = (s.along_track_m[0] + s.along_track_m[1]) / 2000;
    if (s.cumulative_cm === null) gaps.push({ segment: s.segment, midKm });
    else bars.push({ segment: s.segment, midKm, cm: s.cumulative_cm });
  }
  const maxAbsCm = Math.max(1, ...bars.map((b) => Math.abs(b.cm)));
  return { lengthKm, bars, gaps, maxAbsCm };
}

export function resultSentence(data: EvidenceData): string {
  if (data.n_alerts === 0) {
    return "No segment passed the consistency gate. This is a measurement summary, not a statement about the condition of the corridor.";
  }
  const segs = data.alerts.map((a) => a.segment).join(", ");
  return `${data.n_alerts} segment(s) passed the consistency gate (segment ${segs}): ${FINDING}.`;
}
