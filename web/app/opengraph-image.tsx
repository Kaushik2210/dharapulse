import { ImageResponse } from "next/og";

export const alt = "DharaPulse: ground-motion alerts for Indian corridors. Early results, not yet validated.";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

// Decorative bands in the fringe colours (away, quiet, toward). Not data.
const bands = ["#ff2e88", "#c4648c", "#a9a9a1", "#5dbfcf", "#00e5ff"];

export default function Image() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          background: "#0a0a0b",
          color: "#f2f2ec",
          padding: 72,
        }}
      >
        <div style={{ display: "flex", fontSize: 36, color: "#d4ff00" }}>DharaPulse</div>
        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          <div style={{ display: "flex", fontSize: 72, lineHeight: 1.1, maxWidth: 1000 }}>
            Ground-motion alerts for Indian rail, metro, highway and dam corridors
          </div>
          <div style={{ display: "flex", fontSize: 32, color: "#a9a9a1" }}>
            NISAR L-band and Sentinel-1 InSAR. Early results, not yet validated.
          </div>
        </div>
        <div style={{ display: "flex", height: 48 }}>
          {Array.from({ length: 30 }, (_, i) => (
            <div key={i} style={{ display: "flex", flex: 1, background: bands[i % bands.length], marginRight: 6 }} />
          ))}
        </div>
      </div>
    ),
    size,
  );
}
