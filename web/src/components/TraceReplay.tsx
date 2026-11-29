"use client";

import { useMemo, useState } from "react";
import { Badge } from "@astryxdesign/core/Badge";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Card } from "@astryxdesign/core/Card";
import { Divider } from "@astryxdesign/core/Divider";
import { Grid } from "@astryxdesign/core/Grid";
import { HStack, VStack } from "@astryxdesign/core/Layout";
import { SegmentedControl, SegmentedControlItem } from "@astryxdesign/core/SegmentedControl";
import { Selector } from "@astryxdesign/core/Selector";
import { Table, pixel, proportional } from "@astryxdesign/core/Table";
import type { TableColumn } from "@astryxdesign/core/Table";
import { Heading, Text } from "@astryxdesign/core/Text";
import type { SpanItem, TraceDetail, TraceSummary } from "@/lib/api";

interface TraceReplayProps {
  traces: TraceSummary[];
  selectedTraceId: string | null;
  traceDetail: TraceDetail | null;
  loadingDetail: boolean;
  onSelectTrace: (traceId: string) => void;
}

interface TraceRow extends Record<string, unknown> {
  id: string;
  trace: TraceSummary;
}

interface SpanRow extends Record<string, unknown> {
  id: string;
  span: SpanItem;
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

  const harnessOptions = useMemo(
    () => [
      { value: "all", label: "All Harnesses" },
      ...Array.from(new Set(traces.map((t) => t.harness_id)))
        .sort()
        .map((h) => ({ value: h, label: h })),
    ],
    [traces]
  );

  const personaOptions = useMemo(
    () => [
      { value: "all", label: "All Personas" },
      ...Array.from(new Set(traces.map((t) => t.persona_id)))
        .sort()
        .map((p) => ({ value: p, label: p })),
    ],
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

  const traceRows: TraceRow[] = filtered.slice(0, 14).map((t) => ({
    id: t.trace_id,
    trace: t,
  }));

  const traceColumns: TableColumn<TraceRow>[] = [
    {
      key: "task",
      header: "Task & Harness",
      width: proportional(1),
      renderCell: (row) => (
        <VStack gap={0.5} hAlign="start">
          <Button
            label={row.trace.task_id}
            size="sm"
            variant={row.trace.trace_id === selectedTraceId ? "primary" : "ghost"}
            onClick={() => onSelectTrace(row.trace.trace_id)}
          />
          <Text type="supporting" color="secondary">
            {row.trace.harness_id} · r{row.trace.rollout_index} · {row.trace.persona_id}
          </Text>
        </VStack>
      ),
    },
    {
      key: "cost",
      header: "Cost / Latency",
      width: pixel(120),
      renderCell: (row) => (
        <VStack gap={0.5}>
          <Text type="supporting">${row.trace.total_cost_usd.toFixed(5)}</Text>
          <Text type="supporting" color="secondary">
            {row.trace.latency_ms.toFixed(0)} ms
          </Text>
        </VStack>
      ),
    },
    {
      key: "status",
      header: "Outcome",
      width: pixel(96),
      renderCell: (row) =>
        row.trace.safety_violation ? (
          <Badge variant="error" label="SAFETY" />
        ) : row.trace.passed ? (
          <Badge variant="success" label="PASS" />
        ) : (
          <Badge variant="warning" label="FAIL" />
        ),
    },
  ];

  const spanRows: SpanRow[] = (traceDetail?.spans ?? []).map((s) => ({
    id: s.span_id,
    span: s,
  }));

  const spanColumns: TableColumn<SpanRow>[] = [
    {
      key: "name",
      header: "OTLP Span",
      width: proportional(1),
      renderCell: (row) => {
        const isRetry = Boolean(row.span.attributes?.["crucible.is_retry"]);
        return (
          <HStack gap={2} vAlign="center">
            <Text type="supporting">{row.span.name}</Text>
            {isRetry && <Badge variant="warning" label="RETRY" />}
            {row.span.gen_ai_model && (
              <Badge variant="neutral" label={row.span.gen_ai_model} />
            )}
          </HStack>
        );
      },
    },
    {
      key: "tokens",
      header: "Tokens",
      width: pixel(110),
      renderCell: (row) =>
        row.span.input_tokens || row.span.output_tokens
          ? `${row.span.input_tokens} → ${row.span.output_tokens}`
          : "—",
    },
    {
      key: "duration",
      header: "Duration",
      width: pixel(90),
      renderCell: (row) => `${row.span.duration_ms.toFixed(1)} ms`,
    },
  ];

  return (
    <Card>
      <VStack gap={4}>
        <HStack hAlign="between" vAlign="center" wrap="wrap" gap={3}>
          <VStack gap={1}>
            <Heading level={3} accessibilityLevel={2}>
              Multi-Turn Trace Explorer &amp; State-Diff Replay
            </Heading>
            <Text type="supporting" color="secondary">
              Inspect chronological OTLP spans, token spend, retries, and exact post-run Sandbox DB mutations.
            </Text>
          </VStack>

          <HStack gap={3} vAlign="center" wrap="wrap">
            <Selector
              label="Harness filter"
              isLabelHidden
              size="sm"
              width={200}
              options={harnessOptions}
              value={harnessFilter}
              onChange={(val) => setHarnessFilter(val ?? "all")}
            />
            <Selector
              label="Persona filter"
              isLabelHidden
              size="sm"
              width={180}
              options={personaOptions}
              value={personaFilter}
              onChange={(val) => setPersonaFilter(val ?? "all")}
            />
            <SegmentedControl
              label="Outcome filter"
              size="sm"
              value={statusFilter}
              onChange={setStatusFilter}
            >
              <SegmentedControlItem value="all" label="All" />
              <SegmentedControlItem value="pass" label="Passed" />
              <SegmentedControlItem value="fail" label="Failed" />
              <SegmentedControlItem value="safety" label="Safety" />
            </SegmentedControl>
          </HStack>
        </HStack>

        <Grid columns={{ minWidth: 420, max: 2, repeat: "fit" }} gap={5}>
          {/* Left: Selectable Trace Table */}
          <VStack gap={2}>
            <HStack hAlign="between" vAlign="center">
              <Heading level={4} accessibilityLevel={3}>
                Trajectories ({filtered.length})
              </Heading>
              <Text type="supporting" color="secondary">
                Showing top {traceRows.length} · Click a row to inspect
              </Text>
            </HStack>
            <Table<TraceRow>
              data={traceRows}
              columns={traceColumns}
              idKey="id"
              density="compact"
              dividers="rows"
              hasHover
            />
          </VStack>

          {/* Right: Active Trace Waterfall & State Diff */}
          <VStack gap={3}>
            {loadingDetail ? (
              <Text type="supporting" color="secondary">
                Loading trace spans and sandbox state diff...
              </Text>
            ) : !traceDetail ? (
              <Text type="supporting" color="secondary">
                Select a trajectory row on the left or click Inspect in Failure Autopsy.
              </Text>
            ) : (
              <>
                <HStack hAlign="between" vAlign="center" wrap="wrap" gap={2}>
                  <VStack gap={0.5}>
                    <Heading level={4} accessibilityLevel={3}>
                      {traceDetail.task_id}
                    </Heading>
                    <Text type="supporting" color="secondary">
                      {traceDetail.harness_id} · rollout #{traceDetail.rollout_index} ·{" "}
                      {selectedTraceId?.slice(0, 16)}…
                    </Text>
                  </VStack>
                  <HStack gap={2} vAlign="center">
                    <Badge
                      variant="neutral"
                      label={`${traceDetail.total_input_tokens + traceDetail.total_output_tokens} tok`}
                    />
                    <Badge
                      variant="neutral"
                      label={`$${traceDetail.total_cost_usd.toFixed(5)}`}
                    />
                    <Badge
                      variant={
                        traceDetail.safety_violation
                          ? "error"
                          : traceDetail.passed
                            ? "success"
                            : "warning"
                      }
                      label={
                        traceDetail.safety_violation
                          ? "SAFETY VIOLATION"
                          : traceDetail.passed
                            ? "PASS"
                            : "FAIL"
                      }
                    />
                  </HStack>
                </HStack>

                {traceDetail.failure_summary && (
                  <Banner
                    status={traceDetail.safety_violation ? "error" : "warning"}
                    title="Verifier Verdict"
                    description={traceDetail.failure_summary}
                  />
                )}

                <VStack gap={2}>
                  <Heading level={4} accessibilityLevel={4}>
                    OTLP Span Waterfall ({traceDetail.spans.length} spans)
                  </Heading>
                  <Table<SpanRow>
                    data={spanRows}
                    columns={spanColumns}
                    idKey="id"
                    density="compact"
                    dividers="rows"
                  />
                </VStack>

                <Divider />

                <VStack gap={2}>
                  <Heading level={4} accessibilityLevel={4}>
                    Post-Run Sandbox State Diff
                  </Heading>
                  <pre className="crucible-code">
                    {JSON.stringify(traceDetail.state_diff, null, 2)}
                  </pre>
                </VStack>
              </>
            )}
          </VStack>
        </Grid>
      </VStack>
    </Card>
  );
}
