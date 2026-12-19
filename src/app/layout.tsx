import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Logistics Shipment-Exception & SCOR AI Copilot",
  description:
    "Shipment-exception anomaly detector combining SCOR supply-chain KPIs with actionable AI remediation recommendations.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
