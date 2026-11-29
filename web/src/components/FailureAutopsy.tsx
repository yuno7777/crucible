"use client";

import { useState } from "react";
import { Badge } from "@astryxdesign/core/Badge";
import { Button } from "@astryxdesign/core/Button";
import { Card } from "@astryxdesign/core/Card";
import { Dialog } from "@astryxdesign/core/Dialog";
import { Icon } from "@astryxdesign/core/Icon";
import { HStack, VStack } from "@astryxdesign/core/Layout";
import { ProgressBar } from "@astryxdesign/core/ProgressBar";
import { Table, pixel, proportional } from "@astryxdesign/core/Table";
import type { TableColumn } from "@astryxdesign/core/Table";
import { Heading, Text } from "@astryxdesign/core/Text";
import { CodeBracketSquareIcon, MagnifyingGlassIcon } from "@heroicons/react/24/outline";
import type { FailureCluster } from "@/lib/api";

interface FailureAutopsyProps {
  clusters: FailureCluster[];
  onInspectTrace: (traceId: string) => void;
}

interface ClusterRow extends Record<string, unknown> {
  id: string;
  cluster: FailureCluster;
}

export function FailureAutopsy({
  clusters,
  onInspectTrace,
}: FailureAutopsyProps) {
  const [drawerCluster, setDrawerCluster] = useState<FailureCluster | null>(null);

  const maxCount = Math.max(1, ...clusters.map((c) => c.count));
  const rows: ClusterRow[] = clusters.map((c) => ({ id: String(c.id), cluster: c }));

  const columns: TableColumn<ClusterRow>[] = [
    {
      key: "label",
      header: "Root Cause",
      width: pixel(240),
      renderCell: (row) => (
        <VStack gap={1}>
          <Text type="body">{row.cluster.label}</Text>
          <Badge variant="neutral" label={row.cluster.root_cause_category} />
        </VStack>
      ),
    },
    {
      key: "count",
      header: "Volume",
      width: pixel(150),
      renderCell: (row) => (
        <VStack gap={1}>
          <ProgressBar
            value={row.cluster.count}
            max={maxCount}
            label={`${row.cluster.label} count`}
            isLabelHidden
          />
          <Text type="supporting" color="secondary">
            {row.cluster.count} failed traces
          </Text>
        </VStack>
      ),
    },
    {
      key: "remediation",
      header: "Remediation Guidance",
      width: proportional(1),
      renderCell: (row) => (
        <Text type="supporting" color="secondary">
          {row.cluster.remediation_hint}
        </Text>
      ),
    },
    {
      key: "actions",
      header: "Inspect / Export",
      width: pixel(250),
      renderCell: (row) => (
        <HStack gap={2} vAlign="center">
          {row.cluster.sample_trace_ids[0] && (
            <Button
              label="Inspect"
              size="sm"
              variant="secondary"
              icon={<Icon icon={MagnifyingGlassIcon} size="xsm" />}
              onClick={() => onInspectTrace(row.cluster.sample_trace_ids[0])}
            />
          )}
          <Button
            label="JSONL"
            size="sm"
            variant="ghost"
            icon={<Icon icon={CodeBracketSquareIcon} size="xsm" />}
            onClick={() => setDrawerCluster(row.cluster)}
          />
        </HStack>
      ),
    },
  ];

  return (
    <Card>
      <VStack gap={4}>
        <HStack hAlign="between" vAlign="center" wrap="wrap" gap={2}>
          <VStack gap={1}>
            <Heading level={3} accessibilityLevel={2}>
              Semantic Failure Autopsy (pgvector Clusters)
            </Heading>
            <Text type="supporting" color="secondary">
              Failed trajectories embedded into 384-dim cosine space and grouped by root cause for Sifter DPO/SFT export.
            </Text>
          </VStack>
          <Badge variant="error" label={`${clusters.length} clusters isolated`} />
        </HStack>

        <Table<ClusterRow>
          data={rows}
          columns={columns}
          idKey="id"
          density="compact"
          dividers="rows"
          hasHover
        />
      </VStack>

      <Dialog
        isOpen={drawerCluster !== null}
        onOpenChange={(open) => {
          if (!open) setDrawerCluster(null);
        }}
        width={620}
        padding={5}
      >
        {drawerCluster && (
          <VStack gap={4}>
            <HStack hAlign="between" vAlign="center">
              <VStack gap={1}>
                <Heading level={4} accessibilityLevel={3}>
                  Sifter Export Preview — {drawerCluster.root_cause_category}
                </Heading>
                <Text type="supporting" color="secondary">
                  Run crucible export --to-sifter to generate the full DPO/SFT negative dataset.
                </Text>
              </VStack>
              <Button
                label="Close"
                size="sm"
                variant="secondary"
                onClick={() => setDrawerCluster(null)}
              />
            </HStack>

            <pre className="crucible-code">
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
          </VStack>
        )}
      </Dialog>
    </Card>
  );
}
