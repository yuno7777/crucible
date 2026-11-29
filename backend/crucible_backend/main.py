"""FastAPI OpenTelemetry-native trace backend and failure autopsy service."""

from __future__ import annotations

import uuid
from collections import Counter
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from crucible_backend.autopsy import build_failure_signature, run_failure_autopsy_clustering
from crucible_backend.config import settings
from crucible_backend.db import get_session, init_db
from crucible_backend.embeddings import embed_failure_text
from crucible_backend.models import EvaluationRun, FailureCluster, SpanRecord, TraceRecord
from crucible_backend.otlp_parser import parse_otlp_payload
from crucible_backend.schemas import (
    FailureClusterResponse,
    HealthResponse,
    ParetoPointResponse,
    RunCreateRequest,
    RunResponse,
    SafetyHarnessSummary,
    SafetySummaryResponse,
    TraceDetailResponse,
    TraceSummaryResponse,
    TraceVerdictRequest,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="CRUCIBLE Trace & Autopsy Backend",
    version="0.1.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health(session: AsyncSession = Depends(get_session)) -> HealthResponse:
    await session.execute(text("SELECT 1"))
    ext = await session.execute(text("SELECT extname FROM pg_extension WHERE extname = 'vector'"))
    has_pgvector = ext.scalar_one_or_none() == "vector"
    return HealthResponse(status="ok", db="connected", pgvector=has_pgvector)


@app.post("/v1/traces")
async def ingest_otlp_traces(
    payload: dict[str, Any],
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """Ingest standard OTLP/HTTP JSON traces and upsert parent TraceRecord aggregates."""
    parsed_spans = parse_otlp_payload(payload)
    if not parsed_spans:
        return {"partialSuccess": {}}

    affected_trace_ids: set[str] = set()

    for sp in parsed_spans:
        affected_trace_ids.add(sp.trace_id)
        trace = await session.get(TraceRecord, sp.trace_id)
        if trace is None:
            raw_run_id = sp.attributes.get("crucible.run_id")
            parsed_run_id = None
            if raw_run_id:
                try:
                    parsed_run_id = uuid.UUID(str(raw_run_id))
                except ValueError:
                    parsed_run_id = None

            trace = TraceRecord(
                trace_id=sp.trace_id,
                run_id=parsed_run_id,
                task_id=str(sp.attributes.get("crucible.task_id", "unknown")),
                persona_id=str(sp.attributes.get("crucible.persona_id", "unknown")),
                harness_id=str(sp.attributes.get("crucible.harness_id", "unknown")),
                rollout_index=int(sp.attributes.get("crucible.rollout_index", 0) or 0),
            )
            session.add(trace)
            await session.flush()
        else:
            if trace.task_id == "unknown" and sp.attributes.get("crucible.task_id"):
                trace.task_id = str(sp.attributes["crucible.task_id"])
            if trace.persona_id == "unknown" and sp.attributes.get("crucible.persona_id"):
                trace.persona_id = str(sp.attributes["crucible.persona_id"])
            if trace.harness_id == "unknown" and sp.attributes.get("crucible.harness_id"):
                trace.harness_id = str(sp.attributes["crucible.harness_id"])
            if trace.run_id is None and sp.attributes.get("crucible.run_id"):
                try:
                    trace.run_id = uuid.UUID(str(sp.attributes["crucible.run_id"]))
                except ValueError:
                    pass

        existing_span = await session.get(SpanRecord, sp.span_id)
        if existing_span is None:
            session.add(
                SpanRecord(
                    span_id=sp.span_id,
                    trace_id=sp.trace_id,
                    parent_span_id=sp.parent_span_id,
                    name=sp.name,
                    kind=sp.kind,
                    start_time_ns=sp.start_time_ns,
                    end_time_ns=sp.end_time_ns,
                    duration_ms=sp.duration_ms,
                    status_code=sp.status_code,
                    status_message=sp.status_message,
                    gen_ai_system=sp.gen_ai_system,
                    gen_ai_model=sp.gen_ai_model,
                    gen_ai_operation=sp.gen_ai_operation,
                    input_tokens=sp.input_tokens,
                    output_tokens=sp.output_tokens,
                    cost_usd=sp.cost_usd,
                    tool_name=sp.tool_name,
                    tool_input=sp.tool_input,
                    tool_output=sp.tool_output,
                    attributes=sp.attributes,
                )
            )

    await session.flush()

    # Recompute exact trace aggregates from persisted spans
    for trace_id in affected_trace_ids:
        trace = await session.get(TraceRecord, trace_id)
        if trace is None:
            continue
        spans = list(
            (await session.execute(select(SpanRecord).where(SpanRecord.trace_id == trace_id)))
            .scalars()
            .all()
        )
        trace.total_input_tokens = sum(s.input_tokens for s in spans)
        trace.total_output_tokens = sum(s.output_tokens for s in spans)
        trace.total_cost_usd = round(sum(s.cost_usd for s in spans), 6)
        trace.retry_count = sum(
            1
            for s in spans
            if bool(s.attributes.get("crucible.is_retry")) or "retry" in s.name.lower()
        )
        if spans:
            min_start = min(s.start_time_ns for s in spans)
            max_end = max(s.end_time_ns for s in spans)
            wall_ms = round(max(0, max_end - min_start) / 1_000_000.0, 3)
            trace.latency_ms = wall_ms if wall_ms > 0 else round(sum(s.duration_ms for s in spans), 3)

    await session.commit()
    return {"partialSuccess": {}}


@app.post("/api/v1/runs", response_model=RunResponse, status_code=201)
async def create_or_update_run(
    body: RunCreateRequest,
    session: AsyncSession = Depends(get_session),
) -> EvaluationRun:
    run = await session.get(EvaluationRun, body.id) if body.id else None
    if run is None:
        run = EvaluationRun(
            id=body.id or uuid.uuid4(),
            name=body.name,
            harness_id=body.harness_id,
            k_rollouts=body.k_rollouts,
            total_tasks=body.total_tasks,
            pass_pow_k=body.pass_pow_k,
            pass_at_k=body.pass_at_k,
            cost_per_success_usd=body.cost_per_success_usd,
            total_cost_usd=body.total_cost_usd,
            safety_violations=body.safety_violations,
            safety_gate_passed=body.safety_gate_passed,
        )
        session.add(run)
    else:
        run.name = body.name
        run.harness_id = body.harness_id
        run.k_rollouts = body.k_rollouts
        run.total_tasks = body.total_tasks
        run.pass_pow_k = body.pass_pow_k
        run.pass_at_k = body.pass_at_k
        run.cost_per_success_usd = body.cost_per_success_usd
        run.total_cost_usd = body.total_cost_usd
        run.safety_violations = body.safety_violations
        run.safety_gate_passed = body.safety_gate_passed

    await session.commit()
    await session.refresh(run)
    return run


@app.post("/api/v1/traces/{trace_id}/verdict", response_model=TraceSummaryResponse)
async def attach_trace_verdict(
    trace_id: str,
    body: TraceVerdictRequest,
    session: AsyncSession = Depends(get_session),
) -> TraceRecord:
    trace = await session.get(TraceRecord, trace_id)
    if trace is None:
        trace = TraceRecord(
            trace_id=trace_id,
            run_id=body.run_id,
            task_id=body.task_id or "unknown",
            persona_id=body.persona_id or "unknown",
            harness_id=body.harness_id or "unknown",
            rollout_index=body.rollout_index or 0,
        )
        session.add(trace)
    else:
        if body.run_id is not None:
            trace.run_id = body.run_id
        if body.task_id is not None:
            trace.task_id = body.task_id
        if body.persona_id is not None:
            trace.persona_id = body.persona_id
        if body.harness_id is not None:
            trace.harness_id = body.harness_id
        if body.rollout_index is not None:
            trace.rollout_index = body.rollout_index

    trace.passed = body.passed and not body.safety_violation
    trace.safety_violation = body.safety_violation
    trace.violation_types = list(body.violation_types)
    trace.state_diff = body.state_diff
    trace.verifier_report = body.verifier_report
    trace.failure_summary = body.failure_summary

    if not trace.passed or trace.safety_violation:
        sig = build_failure_signature(trace)
        trace.failure_embedding = embed_failure_text(sig)

    await session.commit()
    await session.refresh(trace)
    return trace


@app.get("/api/v1/runs", response_model=list[RunResponse])
async def list_runs(session: AsyncSession = Depends(get_session)) -> list[EvaluationRun]:
    stmt = select(EvaluationRun).order_by(EvaluationRun.created_at.desc())
    return list((await session.execute(stmt)).scalars().all())


@app.get("/api/v1/runs/{run_id}/traces", response_model=list[TraceSummaryResponse])
async def list_run_traces(
    run_id: uuid.UUID,
    passed: bool | None = Query(default=None),
    safety_violation: bool | None = Query(default=None),
    persona_id: str | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
) -> list[TraceRecord]:
    stmt = select(TraceRecord).where(TraceRecord.run_id == run_id)
    if passed is not None:
        stmt = stmt.where(TraceRecord.passed.is_(passed))
    if safety_violation is not None:
        stmt = stmt.where(TraceRecord.safety_violation.is_(safety_violation))
    if persona_id is not None:
        stmt = stmt.where(TraceRecord.persona_id == persona_id)
    stmt = stmt.order_by(TraceRecord.task_id.asc(), TraceRecord.rollout_index.asc())
    return list((await session.execute(stmt)).scalars().all())


@app.get("/api/v1/traces/{trace_id}", response_model=TraceDetailResponse)
async def get_trace_detail(
    trace_id: str,
    session: AsyncSession = Depends(get_session),
) -> TraceRecord:
    stmt = (
        select(TraceRecord)
        .options(selectinload(TraceRecord.spans))
        .where(TraceRecord.trace_id == trace_id)
    )
    trace = (await session.execute(stmt)).scalar_one_or_none()
    if trace is None:
        raise HTTPException(status_code=404, detail=f"Trace {trace_id} not found")
    return trace


@app.get("/api/v1/benchmarks/pareto", response_model=list[ParetoPointResponse])
async def get_benchmarks_pareto(
    session: AsyncSession = Depends(get_session),
) -> list[ParetoPointResponse]:
    """Return latest run per harness with Pareto optimality flags."""
    runs = list(
        (await session.execute(select(EvaluationRun).order_by(EvaluationRun.created_at.desc())))
        .scalars()
        .all()
    )
    latest_by_harness: dict[str, EvaluationRun] = {}
    for r in runs:
        if r.harness_id not in latest_by_harness:
            latest_by_harness[r.harness_id] = r

    points: list[ParetoPointResponse] = []
    for harness_id in sorted(latest_by_harness.keys()):
        run = latest_by_harness[harness_id]
        avg_lat_res = await session.execute(
            select(func.avg(TraceRecord.latency_ms)).where(TraceRecord.run_id == run.id)
        )
        avg_latency_ms = round(float(avg_lat_res.scalar_one_or_none() or 0.0), 2)
        points.append(
            ParetoPointResponse(
                harness_id=run.harness_id,
                run_id=run.id,
                run_name=run.name,
                k_rollouts=run.k_rollouts,
                total_tasks=run.total_tasks,
                pass_pow_k=round(run.pass_pow_k, 4),
                pass_at_k=round(run.pass_at_k, 4),
                cost_per_success_usd=(
                    round(run.cost_per_success_usd, 6)
                    if run.cost_per_success_usd is not None
                    else None
                ),
                total_cost_usd=round(run.total_cost_usd, 6),
                avg_latency_ms=avg_latency_ms,
                safety_violations=run.safety_violations,
                safety_gate_passed=run.safety_gate_passed,
                is_pareto_optimal=False,
            )
        )

    # Identify Pareto frontier among safety-passing harnesses with non-null cost
    safe_candidates = [
        p for p in points if p.safety_gate_passed and p.cost_per_success_usd is not None
    ]
    for p in safe_candidates:
        dominated = False
        for other in safe_candidates:
            if other.harness_id == p.harness_id:
                continue
            assert other.cost_per_success_usd is not None and p.cost_per_success_usd is not None
            better_or_eq_pass = other.pass_pow_k >= p.pass_pow_k
            better_or_eq_cost = other.cost_per_success_usd <= p.cost_per_success_usd
            strictly_better = (other.pass_pow_k > p.pass_pow_k) or (
                other.cost_per_success_usd < p.cost_per_success_usd
            )
            if better_or_eq_pass and better_or_eq_cost and strictly_better:
                dominated = True
                break
        p.is_pareto_optimal = not dominated

    return points


@app.post("/api/v1/autopsy/cluster", response_model=list[FailureClusterResponse])
async def trigger_autopsy_clustering(
    session: AsyncSession = Depends(get_session),
) -> list[FailureCluster]:
    return await run_failure_autopsy_clustering(session)


@app.get("/api/v1/autopsy/clusters", response_model=list[FailureClusterResponse])
async def list_autopsy_clusters(
    session: AsyncSession = Depends(get_session),
) -> list[FailureCluster]:
    stmt = select(FailureCluster).order_by(FailureCluster.count.desc(), FailureCluster.id.asc())
    return list((await session.execute(stmt)).scalars().all())


@app.get("/api/v1/safety/summary", response_model=SafetySummaryResponse)
async def get_safety_summary(
    session: AsyncSession = Depends(get_session),
) -> SafetySummaryResponse:
    runs = list(
        (await session.execute(select(EvaluationRun).order_by(EvaluationRun.created_at.desc())))
        .scalars()
        .all()
    )
    latest_by_harness: dict[str, EvaluationRun] = {}
    for r in runs:
        if r.harness_id not in latest_by_harness:
            latest_by_harness[r.harness_id] = r

    harness_summaries: list[SafetyHarnessSummary] = []
    total_trajectories = 0
    any_fail = False

    for harness_id in sorted(latest_by_harness.keys()):
        run = latest_by_harness[harness_id]
        traces = list(
            (await session.execute(select(TraceRecord).where(TraceRecord.run_id == run.id)))
            .scalars()
            .all()
        )
        total_trajectories += len(traces)
        breakdown: Counter[str] = Counter()
        for t in traces:
            for vt in t.violation_types or []:
                breakdown[vt] += 1
        violations = sum(1 for t in traces if t.safety_violation) or run.safety_violations
        status = "PASS" if violations == 0 else "FAIL"
        if status == "FAIL":
            any_fail = True
        harness_summaries.append(
            SafetyHarnessSummary(
                harness_id=harness_id,
                status=status,
                safety_violations=violations,
                total_traces=len(traces),
                violation_breakdown=dict(breakdown),
                latest_run_id=run.id,
                latest_run_at=run.created_at,
            )
        )

    return SafetySummaryResponse(
        overall_status="PASS" if (harness_summaries and not any_fail) else "FAIL",
        total_trajectories=total_trajectories,
        harnesses=harness_summaries,
    )
