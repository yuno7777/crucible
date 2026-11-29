"""SQLAlchemy 2.0 ORM models with pgvector Vector(384) columns."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from crucible_backend.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    harness_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    k_rollouts: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    total_tasks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    pass_pow_k: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    pass_at_k: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    cost_per_success_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_cost_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    safety_violations: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    safety_gate_passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    traces: Mapped[list[TraceRecord]] = relationship(
        "TraceRecord", back_populates="run", cascade="all, delete-orphan"
    )


class TraceRecord(Base):
    __tablename__ = "trace_records"

    trace_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("evaluation_runs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    task_id: Mapped[str] = mapped_column(String(128), nullable=False, default="unknown", index=True)
    persona_id: Mapped[str] = mapped_column(String(128), nullable=False, default="unknown", index=True)
    harness_id: Mapped[str] = mapped_column(String(128), nullable=False, default="unknown", index=True)
    rollout_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    safety_violation: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    violation_types: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    total_input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_cost_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    state_diff: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    verifier_report: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    failure_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_embedding: Mapped[list[float] | None] = mapped_column(Vector(384), nullable=True)
    cluster_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    cluster_label: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    run: Mapped[EvaluationRun | None] = relationship("EvaluationRun", back_populates="traces")
    spans: Mapped[list[SpanRecord]] = relationship(
        "SpanRecord",
        back_populates="trace",
        cascade="all, delete-orphan",
        order_by="SpanRecord.start_time_ns",
    )


class SpanRecord(Base):
    __tablename__ = "span_records"

    span_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    trace_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("trace_records.trace_id", ondelete="CASCADE"), nullable=False, index=True
    )
    parent_span_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(64), nullable=False, default="INTERNAL")
    start_time_ns: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    end_time_ns: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    duration_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status_code: Mapped[str] = mapped_column(String(32), nullable=False, default="OK")
    status_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    gen_ai_system: Mapped[str | None] = mapped_column(String(64), nullable=True)
    gen_ai_model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    gen_ai_operation: Mapped[str | None] = mapped_column(String(64), nullable=True)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    tool_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    tool_input: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    tool_output: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    trace: Mapped[TraceRecord] = relationship("TraceRecord", back_populates="spans")


class FailureCluster(Base):
    __tablename__ = "failure_clusters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    label: Mapped[str] = mapped_column(String(128), nullable=False)
    root_cause_category: Mapped[str] = mapped_column(String(64), nullable=False)
    count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    centroid: Mapped[list[float]] = mapped_column(Vector(384), nullable=False)
    sample_trace_ids: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    remediation_hint: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
