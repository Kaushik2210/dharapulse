/**
 * Live look at what the satellites have recorded over a corridor.
 *
 * This reads the public ASF search archive. It shows when the newest pair was
 * recorded and what the 12-day cycle suggests comes next; it does not process
 * anything. Nothing here is real time: NISAR revisits a place about every 12 days.
 */

export const CYCLE_DAYS = 12;
const DAY_MS = 86_400_000;
const ASF = "https://api.daac.asf.alaska.edu/services/search/param";

const GUNW =
  /^NISAR_L2_([A-Z]{2})_GUNW_\d{3}_(\d{3})_([AD])_(\d{3})_\d{3}_\d{4}_[A-Z]{2}_(\d{8})T\d{6}_\d{8}T\d{6}_(\d{8})T\d{6}_\d{8}T\d{6}_/;

export type GunwInfo = {
  stream: string;
  path: number;
  frame: number;
  direction: "ascending" | "descending";
  reference: string;
  secondary: string;
};

const iso = (d: string) => `${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6, 8)}`;

export function parseGunwName(name: string): GunwInfo | null {
  const m = GUNW.exec(name);
  if (!m) return null;
  return {
    stream: m[1],
    path: Number(m[2]),
    frame: Number(m[4]),
    direction: m[3] === "A" ? "ascending" : "descending",
    reference: iso(m[5]),
    secondary: iso(m[6]),
  };
}

export type Summary = {
  count: number;
  latestSecondary: string | null;
  daysSince: number | null;
  nextEstimate: string | null;
  tracks: number[];
};

const dayOf = (isoDate: string) => Date.parse(`${isoDate}T00:00:00Z`);
const fmt = (ms: number) => new Date(ms).toISOString().slice(0, 10);

export function summarise(names: string[], now: number): Summary {
  const parsed = names.map(parseGunwName).filter((p): p is GunwInfo => p !== null);
  if (parsed.length === 0) {
    return { count: 0, latestSecondary: null, daysSince: null, nextEstimate: null, tracks: [] };
  }
  const latest = parsed.map((p) => p.secondary).sort().at(-1) as string;
  const todayMs = dayOf(fmt(now));
  return {
    count: parsed.length,
    latestSecondary: latest,
    daysSince: Math.round((todayMs - dayOf(latest)) / DAY_MS),
    nextEstimate: fmt(dayOf(latest) + CYCLE_DAYS * DAY_MS),
    tracks: [...new Set(parsed.map((p) => p.path))].sort((a, b) => a - b),
  };
}

export type Bbox = [number, number, number, number];

/** ASF search URL for the newest scenes over a box. `sensor` is NISAR GUNW or Sentinel-1 IW SLC. */
export function asfUrl(sensor: "nisar" | "s1", [w, s, e, n]: Bbox, now: number): string {
  const u = new URL(ASF);
  u.searchParams.set("intersectsWith", `POLYGON((${w} ${s},${e} ${s},${e} ${n},${w} ${n},${w} ${s}))`);
  u.searchParams.set("output", "json");
  if (sensor === "nisar") {
    u.searchParams.set("dataset", "NISAR");
    u.searchParams.set("processingLevel", "GUNW");
    u.searchParams.set("maxResults", "60");
  } else {
    u.searchParams.set("platform", "S1");
    u.searchParams.set("processingLevel", "SLC");
    u.searchParams.set("beamMode", "IW");
    u.searchParams.set("start", new Date(now - 40 * DAY_MS).toISOString());
    u.searchParams.set("maxResults", "30");
  }
  return u.toString();
}
