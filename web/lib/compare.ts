/** NISAR against Sentinel-1, segment by segment. */

export type Dates = { reference: string; secondary: string };

export type S1Pair = Dates & { segments: number[]; steps_cm: (number | null)[]; product: string };

const day = (d: string) => Date.parse(`${d}T00:00:00Z`) / 86_400_000;

/** Index of the pair that shares the most days with `other`, or null if none shares any. */
export function closestPair(pairs: readonly Dates[], other: Dates): number | null {
  let best: number | null = null;
  let most = 0;
  pairs.forEach((p, i) => {
    const shared =
      Math.min(day(p.secondary), day(other.secondary)) - Math.max(day(p.reference), day(other.reference));
    if (shared > most) {
      best = i;
      most = shared;
    }
  });
  return best;
}

export type Agreement = { n: number; rmsCm: number | null; correlation: number | null };

export function agreement(a: readonly (number | null)[], b: readonly (number | null)[]): Agreement {
  const both: [number, number][] = [];
  a.forEach((x, i) => {
    const y = b[i];
    if (x !== null && y !== null && y !== undefined) both.push([x, y]);
  });
  const n = both.length;
  if (n === 0) return { n, rmsCm: null, correlation: null };
  const rmsCm = Math.sqrt(both.reduce((s, [x, y]) => s + (x - y) ** 2, 0) / n);
  const mx = both.reduce((s, [x]) => s + x, 0) / n;
  const my = both.reduce((s, [, y]) => s + y, 0) / n;
  let xy = 0;
  let xx = 0;
  let yy = 0;
  for (const [x, y] of both) {
    xy += (x - mx) * (y - my);
    xx += (x - mx) ** 2;
    yy += (y - my) ** 2;
  }
  const correlation = n < 3 || xx === 0 || yy === 0 ? null : xy / Math.sqrt(xx * yy);
  return { n, rmsCm, correlation };
}
