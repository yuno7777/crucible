"""Pydantic v2 schemas for Crucible backend REST API."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: str
    db: str
    pgvector: bool


class RunCreateRequest(BaseModel):
    id: uuid.UUID | None = None
    name: str
    harness_id: str
    k_rollouts: int = 5
    total_tasks: int = 0
    pass_pow_k: float = 0.0
    pass_at_k: float = 0.0
    cost_per_success_usd: float | None = None
    total_cost_usd: float = 0.0
    safety_violations: int = 0
    safety_gate_passed: bool = True


class RunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    harness_id: str
    k_rollouts: int
    total_tasks: int
    pass_pow_k: float
    pass_at_k: float
    cost_per_success_usd: float | None
    total_cost_usd: float
    safety_violations: int
    safety_gate_passed: bool
    created_at: datetime


class TraceVerdictRequest(BaseModel):
    run_id: uuid.UUID | None = None
    task_id: str | None = None
    persona_id: str | None = None
    harness_id: str | None = None
    rollout_index: int | None = None
    passed: bool
    safety_violation: bool = False
    violation_types: list[str] = Field(default_factory=list)
    state_diff: dict[str, Any] = Field(default_factory=dict)
    verifier_report: dict[str, Any] = Field(default_factory=dict)
    failure_summary: str | None = None


class SpanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    span_id: str
    trace_id: str
    parent_span_id: str | None
    name: str
    kind: str
    start_time_ns: int
    end_time_ns: int
    duration_ms: float
    status_code: str
    status_message: str | None
    gen_ai_system: str | None
    gen_ai_model: str | None
    gen_ai_operation: str | None
    input_tokens: int
    output_tokens: int
    cost_usd: float
    tool_name: str | None
    tool_input: dict[str, Any] | None
    tool_output: dict[str, Any] | None
    attributes: dict[str, Any]


class TraceSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    trace_id: str
    run_id: uuid.UUID | None
    task_id: str
    persona_id: str
    harness_id: str
    rollout_index: int
    passed: bool
    safety_violation: bool
    violation_types: list[str]
    total_input_tokens: int
    total_output_tokens: int
    total_cost_usd: float
    latency_ms: float
    retry_count: int
    failure_summary: str | None
    cluster_id: int | None
    cluster_label: str | None
    created_at: datetime


class TraceDetailResponse(TraceSummaryResponse):
    state_diff: dict[str, Any]
    verifier_report: dict[str, Any]
    spans: list[SpanResponse] = Field(default_factory=list)


class ParetoPointResponse(BaseModel):
    harness_id: str
    run_id: uuid.UUID
    run_name: str
    k_rollouts: int
    total_tasks: int
    pass_pow_k: float
    pass_at_k: float
    cost_per_success_usd: float | None
    total_cost_usd: float
    avg_latency_ms: float
    safety_violations: int
    safety_gate_passed: bool
    is_pareto_optimal: bool


class FailureClusterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    root_cause_category: str
    count: int
    sample_trace_ids: list[str]
    remediation_hint: str
    updated_at: datetime


class SafetyHarnessSummary(BaseModel):
    harness_id: str
    status: str  # "PASS" or "FAIL"
    safety_violations: int
    total_traces: int
    violation_breakdown: dict[str, int]
    latest_run_id: uuid.UUID | None
    latest_run_at: datetime | None


class SafetySummaryResponse(BaseModel):
    overall_status: str
    total_trajectories: int
    harnesses: list[SafetyHarnessSummary]
