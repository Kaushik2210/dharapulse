import konkan from "../public/data/konkan-railway-chiplun-ratnagiri.json";
import purple from "../public/data/bengaluru-metro-purple-line.json";
import type { EvidenceData } from "./evidence.ts";
import type { Bbox } from "./observations.ts";

export type CorridorEntry = {
  id: string;
  label: string;
  data: EvidenceData;
  /** West, south, east, north: the box searched for new satellite scenes. */
  region: Bbox;
  /** Shown beside the corridor's results wherever they appear. */
  caveat?: string;
};

export const CORRIDORS: readonly CorridorEntry[] = [
  {
    id: "bengaluru-metro-purple-line",
    label: "Bengaluru Purple Line",
    data: purple as unknown as EvidenceData,
    region: [77.45, 12.88, 77.78, 13.02],
    caveat:
      "The dip at the Challaghatta end is probably not ground movement. A second NISAR track (path 12, 25 October to 30 November 2026) measures only -0.1 to -0.3 cm there. Atmospheric delay is the likely cause, but that is not yet confirmed.",
  },
  {
    id: "konkan-railway-chiplun-ratnagiri",
    label: "Konkan Railway",
    data: konkan as unknown as EvidenceData,
    region: [73.2, 16.95, 73.65, 17.6],
  },
];

export const findCorridor = (id: string) => CORRIDORS.find((c) => c.id === id);
