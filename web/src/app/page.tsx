"use client";

import { useCallback, useEffect, useState } from "react";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Divider } from "@astryxdesign/core/Divider";
import { Icon } from "@astryxdesign/core/Icon";
import { HStack, Layout, LayoutContent, LayoutHeader, VStack } from "@astryxdesign/core/Layout";
import { SegmentedControl, SegmentedControlItem } from "@astryxdesign/core/SegmentedControl";
import { Heading, Text } from "@astryxdesign/core/Text";
import { Theme } from "@astryxdesign/core/theme";
import { ArrowPathIcon, MoonIcon, SunIcon } from "@heroicons/react/24/outline";
import { defaultThemeSlug, themes } from "@/astryx-themes";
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
  const [mode, setMode] = useState<"light" | "dark">("light");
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
    <Theme theme={themes[defaultThemeSlug]} mode={mode}>
      <Layout
        height="fill"
        header={
          <LayoutHeader padding={4}>
            <HStack hAlign="between" vAlign="center" wrap="wrap" gap={4}>
              <VStack gap={0.5}>
                <Heading level={3} accessibilityLevel={1}>
                  CRUCIBLE
                </Heading>
                <Text type="supporting" color="secondary">
                  Agent Trace-Eval &amp; Ablation Harness · OTLP + pgvector + Pinned Sandbox
                </Text>
              </VStack>

              <HStack gap={3} vAlign="center">
                <SegmentedControl
                  label="Color theme"
                  size="sm"
                  value={mode}
                  onChange={(v) => setMode(v === "dark" ? "dark" : "light")}
                >
                  <SegmentedControlItem
                    value="light"
                    label="Light"
                    icon={<Icon icon={SunIcon} size="xsm" />}
                  />
                  <SegmentedControlItem
                    value="dark"
                    label="Dark"
                    icon={<Icon icon={MoonIcon} size="xsm" />}
                  />
                </SegmentedControl>

                <Button
                  label="Refresh Telemetry"
                  variant="secondary"
                  size="sm"
                  isLoading={refreshing}
                  icon={<Icon icon={ArrowPathIcon} size="sm" />}
                  onClick={() => void loadAll()}
                />
              </HStack>
            </HStack>
          </LayoutHeader>
        }
        content={
          <LayoutContent role="main" padding={6}>
            <VStack gap={6}>
              {error && (
                <Banner
                  status="error"
                  title="Backend Connection Notice"
                  description={error}
                />
              )}

              <SafetyGateBanner
                safety={safety}
                pareto={pareto}
                clusterCount={clusters.length}
                activeTimestamp={activeTimestamp}
              />

              <Divider />

              <ParetoChart
                points={pareto}
                selectedHarness={selectedHarness}
                onSelectHarness={(hid) => setSelectedHarness(hid)}
              />

              <Divider />

              <FailureAutopsy
                clusters={clusters}
                onInspectTrace={(tid) => void loadTraceDetail(tid)}
              />

              <Divider />

              <TraceReplay
                traces={traces}
                selectedTraceId={selectedTraceId}
                traceDetail={traceDetail}
                loadingDetail={loadingDetail}
                onSelectTrace={(tid) => void loadTraceDetail(tid)}
              />
            </VStack>
          </LayoutContent>
        }
      />
    </Theme>
  );
}
