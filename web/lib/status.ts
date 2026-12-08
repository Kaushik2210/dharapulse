/**
 * Static project status until the API exists (Phase 4). Every number here
 * comes from a real `dharapulse search` run on the date in `asOf`.
 */
export const status = {
  asOf: "2026-12-08",
  phase: "Phase 1: find and fetch",
  corridors: 1,
  tracksOverBengaluru: 3,
  validatedPairs: 9,
  alerts: 0,
} as const;

export const limitations = [
  "80 m pixels: this is corridor-scale monitoring, not single-pillar.",
  "Validated NISAR data starts 21 Oct 2026, so time series are still short.",
  "GUNW comes as 12-day nearest-neighbour pairs only.",
  "The ionosphere correction is not applied by default. L-band is sensitive to it.",
  "L-band is not uniformly better than C-band. Both are shown side by side.",
  "An alert means anomalous displacement that needs expert review. Nothing more.",
] as const;
