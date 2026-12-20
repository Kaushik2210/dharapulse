"use client";

import "maplibre-gl/dist/maplibre-gl.css";
import * as maplibregl from "maplibre-gl";
import { useEffect, useRef } from "react";

import type { CorridorData } from "@/lib/curtain";
import { segmentsGeoJson } from "@/lib/mapdata";
import styles from "./Map.module.css";

maplibregl.setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");

const SOURCE = "segments";
const AWAY = "#ff2e88";
const TOWARD = "#00e5ff";
const QUIET = "#a9a9a1";

/** OpenStreetMap raster tiles, dimmed so the corridor reads first. */
const STYLE: maplibregl.StyleSpecification = {
  version: 8,
  sources: {
    osm: {
      type: "raster",
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      maxzoom: 19,
      attribution: "© OpenStreetMap contributors",
    },
  },
  layers: [
    {
      id: "osm",
      type: "raster",
      source: "osm",
      paint: { "raster-brightness-max": 0.45, "raster-saturation": -0.6, "raster-contrast": 0.1 },
    },
  ],
};

export default function CorridorMap({
  data,
  onPick,
}: {
  data: CorridorData;
  onPick: (segment: number) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const map = useRef<maplibregl.Map | null>(null);
  const pick = useRef(onPick);
  useEffect(() => {
    pick.current = onPick;
  }, [onPick]);

  useEffect(() => {
    if (!host.current) return;
    const m = new maplibregl.Map({ container: host.current, style: STYLE, attributionControl: { compact: true } });
    map.current = m;
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    m.on("load", () => {
      m.addSource(SOURCE, { type: "geojson", data: segmentsGeoJson(data) as never });
      m.addLayer({
        id: "unmeasured",
        type: "line",
        source: SOURCE,
        filter: ["==", ["get", "measured"], false],
        paint: { "line-color": QUIET, "line-width": 2, "line-dasharray": [2, 2], "line-opacity": 0.8 },
      });
      m.addLayer({
        id: "measured",
        type: "line",
        source: SOURCE,
        filter: ["==", ["get", "measured"], true],
        layout: { "line-cap": "round" },
        paint: {
          "line-width": ["interpolate", ["linear"], ["zoom"], 8, 3, 14, 8],
          "line-color": [
            "interpolate", ["linear"], ["coalesce", ["get", "cumulativeCm"], 0],
            -3, AWAY, -0.5, "#d98fb0", 0, QUIET, 0.5, "#8fd9e3", 3, TOWARD,
          ],
        },
      });
      m.on("click", "measured", (e: maplibregl.MapLayerMouseEvent) => {
        const seg = e.features?.[0]?.properties?.segment;
        if (typeof seg === "number") pick.current(seg);
      });
      m.on("mouseenter", "measured", () => (m.getCanvas().style.cursor = "pointer"));
      m.on("mouseleave", "measured", () => (m.getCanvas().style.cursor = ""));
    });
    return () => {
      m.remove();
      map.current = null;
    };
    // The map is built once; corridor changes are handled below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const m = map.current;
    if (!m) return;
    const apply = () => {
      (m.getSource(SOURCE) as maplibregl.GeoJSONSource | undefined)?.setData(segmentsGeoJson(data) as never);
      const b = new maplibregl.LngLatBounds();
      for (const p of data.line) b.extend(p as [number, number]);
      m.fitBounds(b, { padding: 56, animate: false });
    };
    if (m.isStyleLoaded() && m.getSource(SOURCE)) apply();
    else m.once("load", apply);
  }, [data]);

  return (
    <div
      ref={host}
      className={styles.canvas}
      role="region"
      aria-label={`Map of ${data.corridor}, segments coloured by total line-of-sight motion. The same numbers are listed beside the map.`}
    />
  );
}
