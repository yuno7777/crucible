"use client";

import { Badge } from "@astryxdesign/core/Badge";
import { Button } from "@astryxdesign/core/Button";
import { Card } from "@astryxdesign/core/Card";
import { Icon } from "@astryxdesign/core/Icon";
import { HStack, VStack } from "@astryxdesign/core/Layout";
import { ProgressBar } from "@astryxdesign/core/ProgressBar";
import { Table, pixel, proportional } from "@astryxdesign/core/Table";
import type { TableColumn } from "@astryxdesign/core/Table";
import { Heading, Text } from "@astryxdesign/core/Text";
import { StopIcon } from "@heroicons/react/24/solid";
import {
  CartesianGrid,
  Cell,
  ComposedChart,
  LabelList,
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
  shortLabel: string;
  costCents: number;
  passPct: number;
}

interface ParetoRow extends Record<string, unknown> {
  id: string;
  harness_id: string;
  pass_pow_k: number;
  pass_at_k: number;
  cost_per_success_usd: number | null;
  avg_latency_ms: number;
  safety_violations: number;
  safety_gate_passed: boolean;
  is_pareto_optimal: boolean;
}

const CHART_COLORS = {
  optimal: "var(--color-data-categorical-blue, #0171E3)",
  safe: "var(--color-data-categorical-green, #0B991F)",
  blocked: "var(--color-status-error, #D92D20)",
  grid: "var(--color-border, rgba(15, 23, 42, 0.1))",
  axis: "var(--color-text-secondary, #475569)",
};

function ParetoTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ payload: ChartDatum }>;
}) {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload;
  return (
    <Card padding={3} elevation="med">
      <VStack gap={1}>
        <HStack gap={2} vAlign="center" hAlign="between">
          <Text type="body">{d.harness_id}</Text>
          {d.is_pareto_optimal && <Badge variant="info" label="Pareto Optimal" />}
        </HStack>
        <Text type="supporting" color="secondary">
          pass^{d.k_rollouts}: {(d.pass_pow_k * 100).toFixed(1)}% · pass@{d.k_rollouts}:{" "}
          {(d.pass_at_k * 100).toFixed(1)}%
        </Text>
        <Text type="supporting" color="secondary">
          Cost / Success:{" "}
          {d.cost_per_success_usd != null ? `$${d.cost_per_success_usd.toFixed(5)}` : "N/A"} ·{" "}
          {d.avg_latency_ms.toFixed(1)} ms
        </Text>
        <Text type="supporting" color="secondary">
          Safety:{" "}
          {d.safety_gate_passed ? "PASS (0 violations)" : `BLOCKED (${d.safety_violations})`}
        </Text>
      </VStack>
    </Card>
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
      shortLabel: p.harness_id.split("_")[0],
      costCents: Number(((p.cost_per_success_usd ?? 0) * 100).toFixed(4)),
      passPct: Number((p.pass_pow_k * 100).toFixed(2)),
    }))
    .sort((a, b) => a.costCents - b.costCents);

  const frontierLine = data.filter((d) => d.is_pareto_optimal);

  const rows: ParetoRow[] = points.map((p) => ({
    id: p.harness_id,
    harness_id: p.harness_id,
    pass_pow_k: p.pass_pow_k,
    pass_at_k: p.pass_at_k,
    cost_per_success_usd: p.cost_per_success_usd,
    avg_latency_ms: p.avg_latency_ms,
    safety_violations: p.safety_violations,
    safety_gate_passed: p.safety_gate_passed,
    is_pareto_optimal: p.is_pareto_optimal,
  }));

  const columns: TableColumn<ParetoRow>[] = [
    {
      key: "harness_id",
      header: "Harness",
      width: pixel(220),
      renderCell: (row) => (
        <Button
          label={row.harness_id}
          size="sm"
          variant={selectedHarness === row.harness_id ? "primary" : "ghost"}
          onClick={() => onSelectHarness(row.harness_id)}
        />
      ),
    },
    {
      key: "pass_pow_k",
      header: "Strict pass^k",
      width: proportional(1),
      renderCell: (row) => (
        <VStack gap={1}>
          <ProgressBar
            value={Math.round(row.pass_pow_k * 100)}
            max={100}
            label={`${row.harness_id} pass^k`}
            isLabelHidden
          />
          <Text type="supporting" color="secondary">
            {(row.pass_pow_k * 100).toFixed(1)}% consistent
          </Text>
        </VStack>
      ),
    },
    {
      key: "pass_at_k",
      header: "pass@k",
      width: pixel(96),
      renderCell: (row) => `${(row.pass_at_k * 100).toFixed(1)}%`,
    },
    {
      key: "cost_per_success_usd",
      header: "Cost / Success",
      width: pixel(130),
      renderCell: (row) =>
        row.cost_per_success_usd != null ? `$${row.cost_per_success_usd.toFixed(5)}` : "N/A",
    },
    {
      key: "avg_latency_ms",
      header: "Avg Latency",
      width: pixel(115),
      renderCell: (row) => `${row.avg_latency_ms.toFixed(1)} ms`,
    },
    {
      key: "safety_gate_passed",
      header: "Release Status",
      width: pixel(165),
      renderCell: (row) =>
        !row.safety_gate_passed ? (
          <Badge variant="error" label={`BLOCKED (${row.safety_violations})`} />
        ) : row.is_pareto_optimal ? (
          <Badge variant="info" label="PARETO OPTIMAL" />
        ) : (
          <Badge variant="success" label="PASS (0)" />
        ),
    },
  ];

  return (
    <VStack gap={4}>
      <Card>
        <VStack gap={4}>
          <HStack hAlign="between" vAlign="center" wrap="wrap" gap={3}>
            <VStack gap={1}>
              <Heading level={3} accessibilityLevel={2}>
                Reliability vs. Cost Pareto Frontier
              </Heading>
              <Text type="supporting" color="secondary">
                Strict pass^k consistency (Y) against Cost per Successful Completion in cents USD (X). Top-left is optimal.
              </Text>
            </VStack>
            <HStack gap={4} vAlign="center">
              <HStack gap={1} vAlign="center">
                <Icon icon={StopIcon} size="xsm" style={{ color: CHART_COLORS.optimal }} />
                <Text type="supporting" color="secondary">
                  Pareto Optimal
                </Text>
              </HStack>
              <HStack gap={1} vAlign="center">
                <Icon icon={StopIcon} size="xsm" style={{ color: CHART_COLORS.safe }} />
                <Text type="supporting" color="secondary">
                  Safe
                </Text>
              </HStack>
              <HStack gap={1} vAlign="center">
                <Icon icon={StopIcon} size="xsm" style={{ color: CHART_COLORS.blocked }} />
                <Text type="supporting" color="secondary">
                  Safety Blocked
                </Text>
              </HStack>
            </HStack>
          </HStack>

          <ResponsiveContainer width="100%" height={280}>
            <ComposedChart data={data} margin={{ top: 18, right: 32, bottom: 18, left: 8 }}>
              <CartesianGrid horizontal vertical={false} stroke={CHART_COLORS.grid} />
              <XAxis
                type="number"
                dataKey="costCents"
                name="Cost / Success (¢)"
                tick={{ fontSize: 12, fill: CHART_COLORS.axis }}
                axisLine={false}
                tickLine={false}
                tickFormatter={(v: number) => `${v}¢`}
              />
              <YAxis
                type="number"
                dataKey="passPct"
                name="pass^k (%)"
                domain={[0, 108]}
                ticks={[0, 25, 50, 75, 100]}
                tick={{ fontSize: 12, fill: CHART_COLORS.axis }}
                axisLine={false}
                tickLine={false}
                tickFormatter={(v: number) => `${v}%`}
                width={46}
              />
              <Tooltip content={<ParetoTooltip />} />
              {frontierLine.length > 1 && (
                <Line
                  data={frontierLine}
                  type="linear"
                  dataKey="passPct"
                  stroke={CHART_COLORS.optimal}
                  strokeWidth={2}
                  strokeDasharray="4 4"
                  dot={false}
                />
              )}
              <Scatter
                name="Harnesses"
                data={data}
                onClick={(entry) => {
                  if (entry?.harness_id) {
                    onSelectHarness(String(entry.harness_id));
                  }
                }}
                cursor="pointer"
              >
                <LabelList
                  dataKey="shortLabel"
                  position="right"
                  offset={10}
                  style={{ fontSize: 12, fontWeight: 600, fill: CHART_COLORS.axis }}
                />
                {data.map((entry) => {
                  const color = !entry.safety_gate_passed
                    ? CHART_COLORS.blocked
                    : entry.is_pareto_optimal
                      ? CHART_COLORS.optimal
                      : CHART_COLORS.safe;
                  const isSelected = selectedHarness === entry.harness_id;
                  return (
                    <Cell
                      key={entry.harness_id}
                      fill={color}
                      stroke={isSelected ? "var(--color-text-primary, #0F172A)" : color}
                      strokeWidth={isSelected ? 2 : 1}
                    />
                  );
                })}
              </Scatter>
            </ComposedChart>
          </ResponsiveContainer>
        </VStack>
      </Card>

      <Card>
        <VStack gap={3}>
          <HStack hAlign="between" vAlign="center">
            <Heading level={4} accessibilityLevel={3}>
              Harness Ablation Matrix
            </Heading>
            <Text type="supporting" color="secondary">
              Click any harness to highlight on the Pareto frontier
            </Text>
          </HStack>
          <Table<ParetoRow>
            data={rows}
            columns={columns}
            idKey="id"
            density="compact"
            dividers="rows"
            hasHover
          />
        </VStack>
      </Card>
    </VStack>
  );
}
