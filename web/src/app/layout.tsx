import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CRUCIBLE — Agent Trace-Eval & Ablation Harness",
  description:
    "OpenTelemetry-native agent trace explorer, pass^k Pareto frontier analytics, and pgvector failure autopsy.",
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
