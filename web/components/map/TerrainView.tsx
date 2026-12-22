"use client";

import dynamic from "next/dynamic";
import { useState } from "react";

import type { CorridorData } from "@/lib/curtain";
import type { Terrain } from "@/lib/terrain";
import styles from "./Map.module.css";

const TerrainCanvas = dynamic(() => import("./TerrainCanvas"), { ssr: false });
const EXAGGERATION = 8;

/** The 3D chunk and the elevation grid load only when asked for. Give it a key per corridor. */
export function TerrainView({ id, data }: { id: string; data: CorridorData }) {
  const [state, setState] = useState<"idle" | "loading" | "failed" | Terrain>("idle");
  const [azimuth, setAzimuth] = useState(20);

  const load = () => {
    setState("loading");
    fetch(`/data/terrain-${id}.json`)
      .then((r) => (r.ok ? (r.json() as Promise<Terrain>) : Promise.reject(new Error(String(r.status)))))
      .then(setState)
      .catch(() => setState("failed"));
  };

  const terrain = typeof state === "object" ? state : null;
  const range = terrain ? `${Math.min(...terrain.heights_m)} to ${Math.max(...terrain.heights_m)} m` : "";

  return (
    <section className={styles.terrain} aria-labelledby="terrain-heading">
      <h2 id="terrain-heading">Terrain</h2>
      {!terrain && (
        <div className={styles.tabs}>
          <button type="button" onClick={load} disabled={state === "loading"}>
            {state === "loading" ? "Loading elevation…" : "Show the 3D terrain"}
          </button>
        </div>
      )}
      {state === "failed" && <p className={styles.muted}>The elevation file did not load. Try again.</p>}
      {terrain && (
        <>
          <div className={styles.canvas}>
            <TerrainCanvas data={data} terrain={terrain} exaggeration={EXAGGERATION} azimuth={azimuth} />
          </div>
          <label className={styles.turn}>
            <span>Turn the view</span>
            <input
              type="range"
              min={-180}
              max={180}
              step={5}
              value={azimuth}
              onChange={(e) => setAzimuth(Number(e.target.value))}
            />
          </label>
          <p className={styles.note}>
            Ground height {range}, drawn {EXAGGERATION} times taller than it is. North starts at the back. The
            corridor line is coloured by the same totals as the map above (thin grey: no coherent pixels); the height of the ground says nothing
            about motion. {terrain.attribution}.
          </p>
        </>
      )}
    </section>
  );
}
