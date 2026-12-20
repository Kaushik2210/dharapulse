import type { Metadata } from "next";
import Link from "next/link";

import { MapExplorer } from "@/components/map/MapExplorer";
import { CORRIDORS } from "@/lib/corridors";
import { status } from "@/lib/status";

export const metadata: Metadata = {
  title: "Corridor map — DharaPulse",
  description: "Ground motion along Indian rail and metro corridors, with the newest NISAR and Sentinel-1 passes.",
};

export default function MapPage() {
  return (
    <main style={{ maxWidth: "80rem", margin: "0 auto", padding: "clamp(1rem, 4vw, 3rem)" }}>
      <p style={{ margin: 0 }}>
        <Link href="/" style={{ color: "var(--dp-ink-muted)" }}>← DharaPulse</Link>
      </p>
      <h1 style={{ fontFamily: "var(--dp-font-display)", fontSize: "clamp(1.75rem, 4vw, 3rem)", margin: "0.5rem 0" }}>
        Corridor map
      </h1>
      <p style={{ color: "var(--dp-ink-muted)", maxWidth: "46rem", lineHeight: 1.6, margin: "0 0 1.5rem" }}>
        Real NISAR measurements along two corridors, next to what the satellites have recorded there lately.
        Status as of {status.asOf}: {status.phase.toLowerCase()}. Early results; anything flagged here would mean
        &ldquo;anomalous displacement detected, needs expert review&rdquo;, never a statement about safety.
      </p>
      <MapExplorer corridors={[...CORRIDORS]} />
    </main>
  );
}
