import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CRUCIBLE — Agent Trace-Eval & Ablation Harness",
  description:
    "OpenTelemetry-native agent trace explorer, pass^k Pareto frontier dashboard, and semantic failure autopsy.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#0A0A0A] text-zinc-100 antialiased">
        {children}
      </body>
    </html>
  );
}
