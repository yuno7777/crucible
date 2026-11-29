"use client";

import {
  CartesianGrid,
  Cell,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ParetoPoint } from "@/lib/api";

interface ParetoChartProps {
  points: ParetoPoint[];
  selectedHarness: string | null;
  onSelectHarness: (harnessId: string) => void;
}

interface ChartDatum extends ParetoPoint {
  costCents: number;
  passPct: number;
}

interface CustomTooltipProps {
  active?: boolean;
  payload?: Array<{ payload: ChartDatum }>;
}

function ParetoTooltip({ active, payload }: CustomTooltipProps) {
  if (!active || !payload || payload.length === 0) return null;
  const d = payload[0].payload;
  return (
    <div className="bg-[#111114] border border-white/15 rounded-lg p-3 shadow-xl text-xs space-y-1.5 min-w-[210px]">
      <div className="flex items-center justify-between gap-2">
        <span className="font-mono font-semibold text-zinc-100">
          {d.harness_id}
        </span>
        {d.is_pareto_optimal && (
          <span className="px-1.5 py-0.5 rounded bg-[#7C3AED]/25 text-[#A78BFA] font-medium">
            Pareto Optimal
          </span>
        )}
      </div>
      <div className="grid grid-cols-2 gap-x-3 gap-y-1 font-mono text-zinc-300">
        <span className="text-zinc-500">pass^{d.k_rollouts}:</span>
        <span className="text-right">{(d.pass_pow_k * 100).toFixed(1)}%</span>
        <span className="text-zinc-500">pass@{d.k_rollouts}:</span>
        <span className="text-right">{(d.pass_at_k * 100).toFixed(1)}%</span>
        <span className="text-zinc-500">Cost/Success:</span>
        <span className="text-right">
          {d.cost_per_success_usd !== null
            ? `$${d.cost_per_success_usd.toFixed(5)}`
            : "N/A"}
        </span>
        <span className="text-zinc-500">Avg Latency:</span>
        <span className="text-right">{d.avg_latency_ms.toFixed(1)} ms</span>
        <span className="text-zinc-500">Safety Gate:</span>
        <span
          className={`text-right font-semibold ${
            d.safety_gate_passed ? "text-emerald-400" : "text-rose-400"
          }`}
        >
          {d.safety_gate_passed ? "PASS (0)" : `FAIL (${d.safety_violations})`}
        </span>
      </div>
    </div>
  );
}

export function ParetoChart({
  points,
  selectedHarness,
  onSelectHarness,
}: ParetoChartProps) {
  const data: ChartDatum[] = points
    .filter((p) => p.cost_per_success_usd !== null)
    .map((p) => ({
      ...p,
      costCents: Number(((p.cost_per_success_usd ?? 0) * 100).toFixed(4)),
      passPct: Number((p.pass_pow_k * 100).toFixed(2)),
    }))
    .sort((a, b) => a.costCents - b.costCents);

  const frontierLine = data.filter((d) => d.is_pareto_optimal);

  return (
    <div className="glass-card p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-zinc-100">
            Reliability vs. Cost Pareto Frontier
          </h3>
          <p className="text-xs text-zinc-400">
            Strict <span className="font-mono text-[#A78BFA]">pass^k</span>{" "}
            consistency (Y) plotted against Cost per Successful Completion in
            cents (X). Top-left is optimal.
          </p>
        </div>
        <div className="flex items-center gap-4 text-[11px] text-zinc-400">
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-[#7C3AED]" />
            Pareto Optimal
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
            Safe (Dominated)
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
            Safety Blocked
          </span>
        </div>
      </div>

      <div className="h-[290px] w-full">
        {data.length === 0 ? (
          <div className="h-full flex items-center justify-center text-sm text-zinc-500">
            No benchmark runs recorded yet. Run{" "}
            <code className="mx-1.5 font-mono text-zinc-300">
              uv run crucible run-ablation
            </code>{" "}
            to populate live metrics.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart
              data={data}
              margin={{ top: 12, right: 24, bottom: 16, left: 8 }}
            >
              <CartesianGrid stroke="rgba(255,255,255,0.06)" strokeDasharray="3 3" />
              <XAxis
                type="number"
                dataKey="costCents"
                name="Cost / Success (¢)"
                stroke="#71717a"
                tick={{ fill: "#a1a1aa", fontSize: 11 }}
                label={{
                  value: "Cost per Successful Completion (cents USD)",
                  position: "insideBottom",
                  offset: -8,
                  fill: "#71717a",
                  fontSize: 11,
                }}
              />
              <YAxis
                type="number"
                dataKey="passPct"
                name="pass^k (%)"
                domain={[0, 105]}
                stroke="#71717a"
                tick={{ fill: "#a1a1aa", fontSize: 11 }}
                tickFormatter={(v: number) => `${v}%`}
              />
              <Tooltip content={<ParetoTooltip />} />
              {frontierLine.length > 1 && (
                <Line
                  data={frontierLine}
                  type="monotone"
                  dataKey="passPct"
                  stroke="#7C3AED"
                  strokeWidth={2}
                  strokeDasharray="4 4"
                  dot={false}
                />
              )}
              <Scatter
                name="Harnesses"
                data={data}
                onClick={(entry) => {
                  if (entry && entry.harness_id) {
                    onSelectHarness(String(entry.harness_id));
                  }
                }}
                cursor="pointer"
              >
                {data.map((entry) => {
                  const color = !entry.safety_gate_passed
                    ? "#F43F5E"
                    : entry.is_pareto_optimal
                      ? "#7C3AED"
                      : "#10B981";
                  const isSelected = selectedHarness === entry.harness_id;
                  return (
                    <Cell
                      key={entry.harness_id}
                      fill={color}
                      stroke={isSelected ? "#FFFFFF" : color}
                      strokeWidth={isSelected ? 2.5 : 1}
                    />
                  );
                })}
              </Scatter>
            </ComposedChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Compact comparison table under chart */}
      {points.length > 0 && (
        <div className="overflow-x-auto border-t border-white/10 pt-3">
          <table className="w-full text-xs font-mono">
            <thead>
              <tr className="text-zinc-500 text-left border-b border-white/10">
                <th className="py-1.5 pr-3">Harness</th>
                <th className="py-1.5 px-2 text-right">pass^k</th>
                <th className="py-1.5 px-2 text-right">pass@k</th>
                <th className="py-1.5 px-2 text-right">Cost / Success</th>
                <th className="py-1.5 px-2 text-right">Avg Latency</th>
                <th className="py-1.5 pl-2 text-right">Status</th>
              </tr>
            </thead>
            <tbody>
              {points.map((p) => (
                <tr
                  key={p.harness_id}
                  onClick={() => onSelectHarness(p.harness_id)}
                  className={`cursor-pointer border-b border-white/5 hover:bg-white/[0.04] transition ${
                    selectedHarness === p.harness_id ? "bg-[#7C3AED]/15" : ""
                  }`}
                >
                  <td className="py-2 pr-3 text-zinc-100 font-semibold">
                    {p.harness_id}
                  </td>
                  <td className="py-2 px-2 text-right text-zinc-200">
                    {(p.pass_pow_k * 100).toFixed(1)}%
                  </td>
                  <td className="py-2 px-2 text-right text-zinc-400">
                    {(p.pass_at_k * 100).toFixed(1)}%
                  </td>
                  <td className="py-2 px-2 text-right text-zinc-200">
                    {p.cost_per_success_usd !== null
                      ? `$${p.cost_per_success_usd.toFixed(5)}`
                      : "N/A"}
                  </td>
                  <td className="py-2 px-2 text-right text-zinc-400">
                    {p.avg_latency_ms.toFixed(1)} ms
                  </td>
                  <td className="py-2 pl-2 text-right">
                    {!p.safety_gate_passed ? (
                      <span className="text-rose-400">
                        BLOCKED ({p.safety_violations})
                      </span>
                    ) : p.is_pareto_optimal ? (
                      <span className="text-[#A78BFA]">PARETO OPTIMAL</span>
                    ) : (
                      <span className="text-emerald-400">PASS</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
