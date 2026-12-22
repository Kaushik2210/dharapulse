/**
 * Static project status, because the page does not call the API yet. The
 * counts come from the `dharapulse analyze` runs as of the date in `asOf`.
 */
export const status = {
  asOf: "2026-12-22",
  phase: "Early results, not yet validated",
  corridors: 2,
  tracksUsed: 4,
  pairsAnalysed: 13,
  alerts: 0,
} as const;

export const limitations = [
  "80 m pixels: this is corridor-scale monitoring, not single-pillar.",
  "Validated NISAR data starts 21 Oct 2026, so time series are still short.",
  "GUNW comes as 12-day nearest-neighbour pairs only.",
  "The ionosphere correction is applied, but leftover atmosphere can still look like about 1 cm of motion.",
  "Sentinel-1 has been compared once and did not agree with NISAR. It is not part of the alert rule yet.",
  "An alert means anomalous displacement that needs expert review. Nothing more.",
] as const;
