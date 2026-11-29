"use client";

import { useCallback, useEffect, useState } from "react";
import { Flame, RefreshCw } from "lucide-react";
import {
  api,
  type FailureCluster,
  type ParetoPoint,
  type SafetySummary,
  type TraceDetail,
  type TraceSummary,
} from "@/lib/api";
import { SafetyGateBanner } from "@/components/SafetyGateBanner";
import { ParetoChart } from "@/components/ParetoChart";
import { TraceReplay } from "@/components/TraceReplay";
import { FailureAutopsy } from "@/components/FailureAutopsy";

export default function DashboardPage() {
  const [pareto, setPareto] = useState<ParetoPoint[]>([]);
  const [clusters, setClusters] = useState<FailureCluster[]>([]);
  const [safety, setSafety] = useState<SafetySummary | null>(null);
  const [traces, setTraces] = useState<TraceSummary[]>([]);
  const [selectedHarness, setSelectedHarness] = useState<string | null>(null);
  const [selectedTraceId, setSelectedTraceId] = useState<string | null>(null);
  const [traceDetail, setTraceDetail] = useState<TraceDetail | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadTraceDetail = useCallback(async (traceId: string) => {
    setSelectedTraceId(traceId);
    setLoadingDetail(true);
    try {
      const detail = await api.getTraceDetail(traceId);
      setTraceDetail(detail);
    } catch {
      setTraceDetail(null);
    } finally {
      setLoadingDetail(false);
    }
  }, []);

  const loadAll = useCallback(async () => {
    setRefreshing(true);
    setError(null);
    try {
      const [paretoRes, clustersRes, safetyRes] = await Promise.all([
        api.getPareto(),
        api.getClusters(),
        api.getSafetySummary(),
      ]);
      setPareto(paretoRes);
      setClusters(clustersRes);
      setSafety(safetyRes);

      const traceLists = await Promise.all(
        paretoRes.map((p) => api.getRunTraces(p.run_id).catch(() => []))
      );
      const merged = traceLists.flat();
      setTraces(merged);
      if (merged.length > 0 && !selectedTraceId) {
        const firstInteresting =
          merged.find((t) => t.safety_violation || !t.passed) ?? merged[0];
        await loadTraceDetail(firstInteresting.trace_id);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to Crucible backend API."
      );
    } finally {
      setRefreshing(false);
    }
  }, [loadTraceDetail, selectedTraceId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const activeTimestamp =
    safety?.harnesses.find((h) => h.latest_run_at)?.latest_run_at ?? null;

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
      {/* Header */}
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 pb-4">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-[#7C3AED] to-[#4C1D95] flex items-center justify-center shadow-lg shadow-[#7C3AED]/25">
            <Flame className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight text-white">
              CRUCIBLE
            </h1>
            <p className="text-xs text-zinc-400">
              Agent Trace-Eval &amp; Ablation Harness · OTLP + pgvector + Pinned Sandbox
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => void loadAll()}
          disabled={refreshing}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-white/[0.05] hover:bg-white/[0.1] border border-white/10 text-xs font-medium text-zinc-200 transition disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? "animate-spin" : ""}`} />
          Refresh Telemetry
        </button>
      </header>

      {error && (
        <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 p-4 text-xs text-rose-200 font-mono">
          Backend Connection Notice: {error}
        </div>
      )}

      <SafetyGateBanner safety={safety} activeTimestamp={activeTimestamp} />

      <ParetoChart
        points={pareto}
        selectedHarness={selectedHarness}
        onSelectHarness={(hid) => setSelectedHarness(hid)}
      />

      <FailureAutopsy
        clusters={clusters}
        onInspectTrace={(tid) => void loadTraceDetail(tid)}
      />

      <TraceReplay
        traces={traces}
        selectedTraceId={selectedTraceId}
        traceDetail={traceDetail}
        loadingDetail={loadingDetail}
        onSelectTrace={(tid) => void loadTraceDetail(tid)}
      />
    </main>
  );
}
