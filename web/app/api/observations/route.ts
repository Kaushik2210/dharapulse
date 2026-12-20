import { NextResponse, type NextRequest } from "next/server";

import { findCorridor } from "@/lib/corridors";
import { asfUrl, summarise } from "@/lib/observations";

type AsfItem = { granuleName?: string; startTime?: string };

async function search(url: string): Promise<AsfItem[] | null> {
  try {
    const res = await fetch(url, { signal: AbortSignal.timeout(15_000), next: { revalidate: 900 } });
    if (!res.ok) return null;
    const body = (await res.json()) as AsfItem[][] | AsfItem[];
    return (Array.isArray(body[0]) ? body[0] : body) as AsfItem[];
  } catch {
    return null;
  }
}

/** What the satellites have recorded over a corridor lately. Read straight from the ASF archive. */
export async function GET(request: NextRequest) {
  const corridor = findCorridor(request.nextUrl.searchParams.get("corridor") ?? "");
  if (!corridor) return NextResponse.json({ error: "unknown corridor" }, { status: 404 });
  const now = Date.now();
  const [nisar, s1] = await Promise.all([
    search(asfUrl("nisar", corridor.region, now)),
    search(asfUrl("s1", corridor.region, now)),
  ]);
  const s1Days = (s1 ?? [])
    .map((i) => i.startTime?.slice(0, 10))
    .filter((d): d is string => Boolean(d))
    .sort();
  const s1Latest = s1Days.at(-1) ?? null;
  return NextResponse.json(
    {
      corridor: corridor.id,
      checkedAt: new Date(now).toISOString(),
      source: "ASF Distributed Active Archive Center search (public)",
      nisar: nisar === null ? null : summarise(nisar.map((i) => i.granuleName ?? ""), now),
      sentinel1:
        s1 === null
          ? null
          : {
              count: s1.length,
              latest: s1Latest,
              daysSince: s1Latest ? Math.round((Date.parse(new Date(now).toISOString().slice(0, 10)) - Date.parse(s1Latest)) / 86_400_000) : null,
            },
    },
    { headers: { "Cache-Control": "public, s-maxage=900, stale-while-revalidate=3600" } },
  );
}
