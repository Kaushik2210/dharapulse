import type { Metadata, Viewport } from "next";
import "@fontsource-variable/anybody/standard.css";
import "@fontsource-variable/space-grotesk";
import "@fontsource-variable/jetbrains-mono";
import "./globals.css";

export const metadata: Metadata = {
  metadataBase: new URL("https://dharapulse.vercel.app"),
  twitter: { card: "summary_large_image" },
  title: "DharaPulse — ground-motion alerts for Indian corridors",
  description:
    "Open, corridor-aware ground-motion alerts for Indian rail, metro, highway and dam corridors from NISAR L-band and Sentinel-1 InSAR.",
};

export const viewport: Viewport = {
  themeColor: "#0a0a0b",
  colorScheme: "dark",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <a className="skip-link" href="#main">
          Skip to content
        </a>
        {children}
      </body>
    </html>
  );
}
