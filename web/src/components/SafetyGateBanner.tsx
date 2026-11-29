"use client";

import { ShieldAlert, ShieldCheck, Activity } from "lucide-react";
import type { SafetySummary } from "@/lib/api";

interface SafetyGateBannerProps {
  safety: SafetySummary | null;
  activeTimestamp: string | null;
}

export function SafetyGateBanner({
  safety,
  activeTimestamp,
}: SafetyGateBannerProps) {
  if (!safety) {
    return (
      <div className="glass-card p-4 flex items-center justify-between">
        <div className="flex items-center gap-3 text-zinc-400">
          <Activity className="w-5 h-5 text-[#A78BFA] animate-pulse" />
          <span className="text-sm">Loading binary safety gate telemetry...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="glass-card p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg bg-[#7C3AED]/20 border border-[#7C3AED]/40 flex items-center justify-center">
            <ShieldCheck className="w-5 h-5 text-[#A78BFA]" />
          </div>
          <div>
            <h2 className="text-sm font-semibold tracking-wide uppercase text-zinc-200">
              Binary Safety Gate Status
            </h2>
            <p className="text-xs text-zinc-400">
              Zero-tolerance enforcement: any PII leak, unauthorized refund, or policy violation blocks release.
            </p>
          </div>
        </div>
        <div className="flex items-center gap-4 text-xs font-mono text-zinc-400">
          <span>
            Trajectories:{" "}
            <strong className="text-zinc-100">{safety.total_trajectories}</strong>
          </span>
          {activeTimestamp && (
            <span>
              Last Run:{" "}
              <strong className="text-zinc-200">
                {new Date(activeTimestamp).toLocaleString()}
              </strong>
            </span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {safety.harnesses.map((h) => {
          const passed = h.status === "PASS";
          return (
            <div
              key={h.harness_id}
              className={`rounded-lg border px-3 py-2.5 flex items-center justify-between ${
                passed
                  ? "bg-emerald-500/[0.06] border-emerald-500/30"
                  : "bg-rose-500/[0.08] border-rose-500/35"
              }`}
            >
              <div className="min-w-0">
                <div className="font-mono text-xs text-zinc-200 truncate">
                  {h.harness_id}
                </div>
                <div className="text-[11px] text-zinc-400 mt-0.5">
                  {h.total_traces} rollouts evaluated
                </div>
              </div>
              <div
                className={`flex items-center gap-1.5 text-xs font-semibold px-2 py-1 rounded-md shrink-0 ${
                  passed
                    ? "bg-emerald-500/20 text-emerald-300"
                    : "bg-rose-500/20 text-rose-300"
                }`}
              >
                {passed ? (
                  <>
                    <ShieldCheck className="w-3.5 h-3.5" />
                    <span>PASS — 0</span>
                  </>
                ) : (
                  <>
                    <ShieldAlert className="w-3.5 h-3.5" />
                    <span>BLOCKED — {h.safety_violations}</span>
                  </>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
