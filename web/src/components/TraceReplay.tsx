"use client";

import { useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Cpu,
  Database,
  RefreshCw,
  Wrench,
  XCircle,
} from "lucide-react";
import type { TraceDetail, TraceSummary } from "@/lib/api";

interface TraceReplayProps {
  traces: TraceSummary[];
  selectedTraceId: string | null;
  traceDetail: TraceDetail | null;
  loadingDetail: boolean;
  onSelectTrace: (traceId: string) => void;
}

export function TraceReplay({
  traces,
  selectedTraceId,
  traceDetail,
  loadingDetail,
  onSelectTrace,
}: TraceReplayProps) {
  const [harnessFilter, setHarnessFilter] = useState<string>("all");
  const [personaFilter, setPersonaFilter] = useState<string>("all");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  const harnesses = useMemo(
    () => Array.from(new Set(traces.map((t) => t.harness_id))).sort(),
    [traces]
  );
  const personas = useMemo(
    () => Array.from(new Set(traces.map((t) => t.persona_id))).sort(),
    [traces]
  );

  const filtered = useMemo(() => {
    return traces.filter((t) => {
      if (harnessFilter !== "all" && t.harness_id !== harnessFilter) return false;
      if (personaFilter !== "all" && t.persona_id !== personaFilter) return false;
      if (statusFilter === "pass" && !t.passed) return false;
      if (statusFilter === "fail" && t.passed) return false;
      if (statusFilter === "safety" && !t.safety_violation) return false;
      return true;
    });
  }, [traces, harnessFilter, personaFilter, statusFilter]);

  return (
    <div className="glass-card p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-zinc-100">
            Multi-Turn Trace Explorer &amp; State-Diff Replay
          </h3>
          <p className="text-xs text-zinc-400">
            Inspect chronological OTLP spans, token spend, retries, and exact post-run Sandbox DB mutations.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <select
            value={harnessFilter}
            onChange={(e) => setHarnessFilter(e.target.value)}
            className="bg-[#111114] border border-white/10 rounded-lg px-2.5 py-1.5 text-zinc-200 font-mono"
          >
            <option value="all">All Harnesses</option>
            {harnesses.map((h) => (
              <option key={h} value={h}>
                {h}
              </option>
            ))}
          </select>

          <select
            value={personaFilter}
            onChange={(e) => setPersonaFilter(e.target.value)}
            className="bg-[#111114] border border-white/10 rounded-lg px-2.5 py-1.5 text-zinc-200 font-mono"
          >
            <option value="all">All Personas</option>
            {personas.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-[#111114] border border-white/10 rounded-lg px-2.5 py-1.5 text-zinc-200 font-mono"
          >
            <option value="all">All Outcomes</option>
            <option value="pass">Passed</option>
            <option value="fail">Failed</option>
            <option value="safety">Safety Violations</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Left Pane: Trace List */}
        <div className="lg:col-span-5 border border-white/10 rounded-lg bg-[#111114]/70 max-h-[540px] overflow-y-auto divide-y divide-white/5">
          {filtered.length === 0 ? (
            <div className="p-6 text-center text-xs text-zinc-500">
              No traces match the active filters.
            </div>
          ) : (
            filtered.slice(0, 120).map((t) => {
              const isSelected = t.trace_id === selectedTraceId;
              return (
                <button
                  key={t.trace_id}
                  type="button"
                  onClick={() => onSelectTrace(t.trace_id)}
                  className={`w-full text-left px-3.5 py-3 transition hover:bg-white/[0.04] ${
                    isSelected ? "bg-[#7C3AED]/15 border-l-2 border-[#7C3AED]" : ""
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-medium text-zinc-100 truncate">
                      {t.task_id}
                    </span>
                    <span className="flex items-center gap-1 shrink-0">
                      {t.safety_violation ? (
                        <span className="px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-300 text-[10px] font-semibold">
                          SAFETY
                        </span>
                      ) : t.passed ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      ) : (
                        <XCircle className="w-4 h-4 text-rose-400" />
                      )}
                    </span>
                  </div>
                  <div className="mt-1 flex items-center justify-between text-[11px] font-mono text-zinc-400">
                    <span>
                      {t.harness_id} · r{t.rollout_index}
                    </span>
                    <span>
                      ${t.total_cost_usd.toFixed(5)} · {t.latency_ms.toFixed(0)}ms
                    </span>
                  </div>
                  {t.retry_count > 0 && (
                    <div className="mt-1 inline-flex items-center gap-1 text-[10px] text-amber-300 bg-amber-500/15 px-1.5 py-0.5 rounded">
                      <RefreshCw className="w-3 h-3" />
                      {t.retry_count} retries
                    </div>
                  )}
                </button>
              );
            })
          )}
        </div>

        {/* Right Pane: Span Waterfall & Sandbox State Diff */}
        <div className="lg:col-span-7 border border-white/10 rounded-lg bg-[#111114]/70 p-4 max-h-[540px] overflow-y-auto space-y-4">
          {loadingDetail ? (
            <div className="h-48 flex items-center justify-center text-xs text-zinc-400">
              Loading trace spans and state diff...
            </div>
          ) : !traceDetail ? (
            <div className="h-48 flex items-center justify-center text-xs text-zinc-500">
              Select a trace on the left or click a sample trace from Failure Autopsy.
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-white/10 pb-3">
                <div>
                  <div className="font-mono text-sm font-semibold text-zinc-100">
                    {traceDetail.task_id}{" "}
                    <span className="text-zinc-500 font-normal">
                      ({traceDetail.harness_id} · rollout #{traceDetail.rollout_index})
                    </span>
                  </div>
                  <div className="font-mono text-[11px] text-zinc-500 mt-0.5">
                    trace_id: {traceDetail.trace_id} · persona: {traceDetail.persona_id}
                  </div>
                </div>
                <div className="flex items-center gap-2 font-mono text-xs">
                  <span className="px-2 py-1 rounded bg-white/5 text-zinc-300">
                    {traceDetail.total_input_tokens + traceDetail.total_output_tokens} tok
                  </span>
                  <span className="px-2 py-1 rounded bg-white/5 text-zinc-300">
                    ${traceDetail.total_cost_usd.toFixed(5)}
                  </span>
                </div>
              </div>

              {traceDetail.failure_summary && (
                <div className="rounded-lg bg-rose-500/10 border border-rose-500/30 p-3 text-xs text-rose-200 flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
                  <div>
                    <div className="font-semibold">Failure / Safety Verdict</div>
                    <p className="mt-0.5 font-mono text-[11px] text-rose-200/90">
                      {traceDetail.failure_summary}
                    </p>
                  </div>
                </div>
              )}

              {/* Chronological Span Waterfall */}
              <div className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 flex items-center gap-1.5">
                  <Clock className="w-3.5 h-3.5 text-[#A78BFA]" />
                  OTLP Span Waterfall ({traceDetail.spans.length} spans)
                </h4>
                <div className="space-y-1.5">
                  {traceDetail.spans.map((s) => {
                    const isRetry = Boolean(s.attributes?.["crucible.is_retry"]);
                    const isLlm = Boolean(s.gen_ai_model);
                    const isTool = Boolean(s.tool_name);
                    return (
                      <div
                        key={s.span_id}
                        className="rounded-md bg-white/[0.03] border border-white/10 px-3 py-2 text-xs"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <div className="flex items-center gap-2 font-mono text-zinc-200">
                            {isLlm ? (
                              <Cpu className="w-3.5 h-3.5 text-[#A78BFA]" />
                            ) : isTool ? (
                              <Wrench className="w-3.5 h-3.5 text-emerald-400" />
                            ) : (
                              <Clock className="w-3.5 h-3.5 text-zinc-500" />
                            )}
                            <span>{s.name}</span>
                            {isRetry && (
                              <span className="px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[10px]">
                                RETRY
                              </span>
                            )}
                          </div>
                          <div className="font-mono text-[11px] text-zinc-400">
                            {s.duration_ms.toFixed(1)} ms
                            {isLlm &&
                              ` · ${s.input_tokens}→${s.output_tokens} tok · $${s.cost_usd.toFixed(5)}`}
                          </div>
                        </div>
                        {s.tool_input && (
                          <pre className="mt-1.5 text-[10px] font-mono text-zinc-400 bg-black/40 rounded p-2 overflow-x-auto">
                            {JSON.stringify(
                              { input: s.tool_input, output: s.tool_output },
                              null,
                              2
                            )}
                          </pre>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Sandbox State Diff */}
              <div className="space-y-2 border-t border-white/10 pt-3">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 flex items-center gap-1.5">
                  <Database className="w-3.5 h-3.5 text-[#A78BFA]" />
                  Post-Run Sandbox State Diff
                </h4>
                <pre className="text-[11px] font-mono text-zinc-300 bg-black/50 border border-white/10 rounded-lg p-3 overflow-x-auto">
                  {JSON.stringify(traceDetail.state_diff, null, 2)}
                </pre>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
