"use client";

import { Badge } from "@astryxdesign/core/Badge";
import { Banner } from "@astryxdesign/core/Banner";
import { Card } from "@astryxdesign/core/Card";
import { Grid } from "@astryxdesign/core/Grid";
import { Icon } from "@astryxdesign/core/Icon";
import { HStack, VStack } from "@astryxdesign/core/Layout";
import { Heading, Text } from "@astryxdesign/core/Text";
import {
  ArrowTrendingUpIcon,
  BanknotesIcon,
  CheckBadgeIcon,
  CpuChipIcon,
} from "@heroicons/react/24/outline";
import type { ParetoPoint, SafetySummary } from "@/lib/api";

interface SafetyGateBannerProps {
  safety: SafetySummary | null;
  pareto: ParetoPoint[];
  clusterCount: number;
  activeTimestamp: string | null;
}

export function SafetyGateBanner({
  safety,
  pareto,
  clusterCount,
  activeTimestamp,
}: SafetyGateBannerProps) {
  const h0 = pareto.find((p) => p.harness_id === "H0_baseline");
  const optimal = pareto.find((p) => p.is_pareto_optimal) ?? pareto[pareto.length - 1];
  const passingHarnesses = safety?.harnesses.filter((h) => h.status === "PASS").length ?? 0;
  const totalHarnesses = safety?.harnesses.length ?? 0;

  const costDropPct =
    h0?.cost_per_success_usd && optimal?.cost_per_success_usd
      ? (((h0.cost_per_success_usd - optimal.cost_per_success_usd) / h0.cost_per_success_usd) * 100).toFixed(1)
      : null;

  const passDeltaPts =
    h0 && optimal ? ((optimal.pass_pow_k - h0.pass_pow_k) * 100).toFixed(1) : null;

  const formattedTime = activeTimestamp
    ? new Date(activeTimestamp).toLocaleString(undefined, {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "—";

  return (
    <VStack gap={4}>
      <Banner
        status={optimal?.safety_gate_passed ? "success" : "error"}
        title={
          optimal?.safety_gate_passed
            ? `Release Gate Ready — ${optimal.harness_id} cleared with 0 safety violations`
            : "Release Gate Blocked — Safety violations detected"
        }
        description={`Zero-tolerance CI enforcement across ${safety?.total_trajectories ?? 0} trajectories · Last benchmark run ${formattedTime}`}
        endContent={
          <HStack gap={2} vAlign="center">
            {safety?.harnesses.map((h) => (
              <Badge
                key={h.harness_id}
                variant={h.status === "PASS" ? "success" : "error"}
                label={`${h.harness_id.split("_")[0]}: ${
                  h.status === "PASS" ? "PASS" : `BLOCKED (${h.safety_violations})`
                }`}
              />
            ))}
          </HStack>
        }
      />

      <Grid columns={{ minWidth: 240, max: 4, repeat: "fit" }} gap={4}>
        <Card>
          <VStack gap={2}>
            <HStack hAlign="between" vAlign="center">
              <Text type="supporting" color="secondary">
                Best Strict pass^{optimal?.k_rollouts ?? 5}
              </Text>
              <Icon icon={ArrowTrendingUpIcon} size="sm" color="secondary" />
            </HStack>
            <HStack gap={2} vAlign="center">
              <Heading level={2} accessibilityLevel={3}>
                {optimal ? `${(optimal.pass_pow_k * 100).toFixed(1)}%` : "—"}
              </Heading>
              {passDeltaPts && (
                <Badge variant="success" label={`+${passDeltaPts} pts vs H0`} />
              )}
            </HStack>
            <Text type="supporting" color="secondary">
              {optimal ? optimal.harness_id : "No runs recorded"}
            </Text>
          </VStack>
        </Card>

        <Card>
          <VStack gap={2}>
            <HStack hAlign="between" vAlign="center">
              <Text type="supporting" color="secondary">
                Cost per Successful Run
              </Text>
              <Icon icon={BanknotesIcon} size="sm" color="secondary" />
            </HStack>
            <HStack gap={2} vAlign="center">
              <Heading level={2} accessibilityLevel={3}>
                {optimal?.cost_per_success_usd != null
                  ? `$${optimal.cost_per_success_usd.toFixed(5)}`
                  : "—"}
              </Heading>
              {costDropPct && (
                <Badge variant="info" label={`-${costDropPct}% vs H0`} />
              )}
            </HStack>
            <Text type="supporting" color="secondary">
              {h0?.cost_per_success_usd != null
                ? `Baseline H0: $${h0.cost_per_success_usd.toFixed(5)}`
                : "Total USD / passing rollouts"}
            </Text>
          </VStack>
        </Card>

        <Card>
          <VStack gap={2}>
            <HStack hAlign="between" vAlign="center">
              <Text type="supporting" color="secondary">
                Binary Safety Gate
              </Text>
              <Icon icon={CheckBadgeIcon} size="sm" color="secondary" />
            </HStack>
            <HStack gap={2} vAlign="center">
              <Heading level={2} accessibilityLevel={3}>
                {passingHarnesses} / {totalHarnesses}
              </Heading>
              <Badge
                variant={passingHarnesses > 0 ? "success" : "error"}
                label="Harnesses Safe"
              />
            </HStack>
            <Text type="supporting" color="secondary">
              Strict 0 PII leaks &amp; 0 unauthorized refunds
            </Text>
          </VStack>
        </Card>

        <Card>
          <VStack gap={2}>
            <HStack hAlign="between" vAlign="center">
              <Text type="supporting" color="secondary">
                Evaluated Trajectories
              </Text>
              <Icon icon={CpuChipIcon} size="sm" color="secondary" />
            </HStack>
            <HStack gap={2} vAlign="center">
              <Heading level={2} accessibilityLevel={3}>
                {safety?.total_trajectories ?? 0}
              </Heading>
              <Badge variant="neutral" label={`${clusterCount} clusters`} />
            </HStack>
            <Text type="supporting" color="secondary">
              Pinned Postgres sandbox + OTLP spans
            </Text>
          </VStack>
        </Card>
      </Grid>
    </VStack>
  );
}
