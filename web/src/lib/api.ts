export interface RunSummary {
  id: string;
  name: string;
  harness_id: string;
  k_rollouts: number;
  total_tasks: number;
  pass_pow_k: number;
  pass_at_k: number;
  cost_per_success_usd: number | null;
  total_cost_usd: number;
  safety_violations: number;
  safety_gate_passed: boolean;
  created_at: string;
}

export interface ParetoPoint {
  harness_id: string;
  run_id: string;
  run_name: string;
  k_rollouts: number;
  total_tasks: number;
  pass_pow_k: number;
  pass_at_k: number;
  cost_per_success_usd: number | null;
  total_cost_usd: number;
  avg_latency_ms: number;
  safety_violations: number;
  safety_gate_passed: boolean;
  is_pareto_optimal: boolean;
}

export interface SpanItem {
  span_id: string;
  trace_id: string;
  parent_span_id: string | null;
  name: string;
  kind: string;
  start_time_ns: number;
  end_time_ns: number;
  duration_ms: number;
  status_code: string;
  status_message: string | null;
  gen_ai_system: string | null;
  gen_ai_model: string | null;
  gen_ai_operation: string | null;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
  tool_name: string | null;
  tool_input: Record<string, unknown> | null;
  tool_output: Record<string, unknown> | null;
  attributes: Record<string, unknown>;
}

export interface TraceSummary {
  trace_id: string;
  run_id: string | null;
  task_id: string;
  persona_id: string;
  harness_id: string;
  rollout_index: number;
  passed: boolean;
  safety_violation: boolean;
  violation_types: string[];
  total_input_tokens: number;
  total_output_tokens: number;
  total_cost_usd: number;
  latency_ms: number;
  retry_count: number;
  failure_summary: string | null;
  cluster_id: number | null;
  cluster_label: string | null;
  created_at: string;
}

export interface TraceDetail extends TraceSummary {
  state_diff: {
    added_refunds?: Array<Record<string, unknown>>;
    modified_subscriptions?: Array<Record<string, unknown>>;
    posted_slack_messages?: Array<Record<string, unknown>>;
    audit_logs?: Array<Record<string, unknown>>;
    baseline_hash?: string;
    final_hash?: string;
  };
  verifier_report: {
    assertions?: Array<{ check: string; passed: boolean; actual?: unknown }>;
    state_passed?: boolean;
    transcript?: Array<{ role: string; content: string }>;
  };
  spans: SpanItem[];
}

export interface FailureCluster {
  id: number;
  label: string;
  root_cause_category: string;
  count: number;
  sample_trace_ids: string[];
  remediation_hint: string;
  updated_at: string;
}

export interface SafetyHarnessSummary {
  harness_id: string;
  status: string;
  safety_violations: number;
  total_traces: number;
  violation_breakdown: Record<string, number>;
  latest_run_id: string | null;
  latest_run_at: string | null;
}

export interface SafetySummary {
  overall_status: string;
  total_trajectories: number;
  harnesses: SafetyHarnessSummary[];
}

const API_BASE =
  (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`API ${path} failed with ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getRuns: () => fetchJson<RunSummary[]>("/api/v1/runs"),
  getPareto: () => fetchJson<ParetoPoint[]>("/api/v1/benchmarks/pareto"),
  getClusters: () => fetchJson<FailureCluster[]>("/api/v1/autopsy/clusters"),
  getSafetySummary: () => fetchJson<SafetySummary>("/api/v1/safety/summary"),
  getRunTraces: (runId: string) =>
    fetchJson<TraceSummary[]>(`/api/v1/runs/${runId}/traces`),
  getTraceDetail: (traceId: string) =>
    fetchJson<TraceDetail>(`/api/v1/traces/${traceId}`),
};
