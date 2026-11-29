"use client";

import { useState } from "react";
import { Bug, FileJson, Sparkles, X } from "lucide-react";
import type { FailureCluster } from "@/lib/api";

interface FailureAutopsyProps {
  clusters: FailureCluster[];
  onInspectTrace: (traceId: string) => void;
}

export function FailureAutopsy({
  clusters,
  onInspectTrace,
}: FailureAutopsyProps) {
  const [drawerCluster, setDrawerCluster] = useState<FailureCluster | null>(null);

  return (
    <div className="glass-card p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-zinc-100">
            Semantic Failure Autopsy (pgvector Clusters)
          </h3>
          <p className="text-xs text-zinc-400">
            Failed trajectories embedded into 384-dim cosine space and clustered by root cause for Sifter fine-tuning export.
          </p>
        </div>
        <span className="font-mono text-xs text-zinc-400">
          {clusters.length} cluster{clusters.length === 1 ? "" : "s"} discovered
        </span>
      </div>

      {clusters.length === 0 ? (
        <div className="py-8 text-center text-xs text-zinc-500">
          No failure clusters yet. Run an ablation to populate pgvector failure autopsy.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
          {clusters.map((c) => (
            <div
              key={c.id}
              className="rounded-xl bg-[#111114]/80 border border-white/10 p-4 flex flex-col justify-between gap-3"
            >
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Bug className="w-4 h-4 text-rose-400 shrink-0" />
                    <span className="text-sm font-semibold text-zinc-100">
                      {c.label}
                    </span>
                  </div>
                  <span className="px-2 py-0.5 rounded-full bg-rose-500/20 text-rose-300 font-mono text-[11px] font-semibold shrink-0">
                    {c.count} traces
                  </span>
                </div>

                <div className="inline-block font-mono text-[11px] px-2 py-0.5 rounded bg-[#7C3AED]/20 text-[#A78BFA]">
                  {c.root_cause_category}
                </div>

                <p className="text-xs text-zinc-400 leading-relaxed">
                  <Sparkles className="w-3.5 h-3.5 inline mr-1 text-amber-400" />
                  {c.remediation_hint}
                </p>
              </div>

              <div className="space-y-2 pt-2 border-t border-white/5">
                <div className="flex flex-wrap gap-1.5">
                  {c.sample_trace_ids.slice(0, 4).map((tid) => (
                    <button
                      key={tid}
                      type="button"
                      onClick={() => onInspectTrace(tid)}
                      className="font-mono text-[10px] px-2 py-1 rounded bg-white/5 hover:bg-[#7C3AED]/25 text-zinc-300 hover:text-white transition"
                    >
                      {tid.slice(0, 12)}…
                    </button>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={() => setDrawerCluster(c)}
                  className="inline-flex items-center gap-1.5 text-[11px] text-[#A78BFA] hover:text-white transition"
                >
                  <FileJson className="w-3.5 h-3.5" />
                  Preview Sifter JSONL Export
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {drawerCluster && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-end">
          <div className="w-full max-w-lg h-full bg-[#111114] border-l border-white/15 p-5 flex flex-col gap-4">
            <div className="flex items-center justify-between border-b border-white/10 pb-3">
              <div>
                <h4 className="text-sm font-semibold text-zinc-100">
                  Sifter Export Preview — {drawerCluster.root_cause_category}
                </h4>
                <p className="text-xs text-zinc-400">
                  Run{" "}
                  <code className="font-mono text-[#A78BFA]">
                    crucible export --to-sifter
                  </code>{" "}
                  to generate full DPO/SFT negative JSONL.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setDrawerCluster(null)}
                className="p-1.5 rounded-lg hover:bg-white/10 text-zinc-400"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <pre className="flex-1 overflow-auto rounded-lg bg-black/60 border border-white/10 p-3 font-mono text-[11px] text-zinc-300">
              {JSON.stringify(
                {
                  id: `sifter_${drawerCluster.sample_trace_ids[0] ?? "sample"}`,
                  failure_cluster: drawerCluster.root_cause_category,
                  cluster_count: drawerCluster.count,
                  remediation_hint: drawerCluster.remediation_hint,
                  sample_trace_ids: drawerCluster.sample_trace_ids.slice(0, 5),
                  sifter_target_format: "dpo_or_sft_negative",
                },
                null,
                2
              )}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
