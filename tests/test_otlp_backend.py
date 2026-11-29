"""Phase 2 verification tests: OTLP ingestion, trace aggregates, and pgvector autopsy clustering."""

from __future__ import annotations

import uuid

import httpx
import pytest
from sqlalchemy import text

from crucible_backend.db import async_session_factory, engine, init_db
from crucible_backend.main import app
from crucible_sdk.tracer import CrucibleTracer


@pytest.mark.asyncio
async def test_otlp_ingest_and_autopsy_clustering() -> None:
    # Ensure schema and pgvector are initialized cleanly on local Postgres
    await init_db()

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        # 1. Health check confirms DB + pgvector
        health = await client.get("/health")
        assert health.status_code == 200
        hdata = health.json()
        assert hdata["status"] == "ok"
        assert hdata["db"] == "connected"
        assert hdata["pgvector"] is True

        # 2. Register an evaluation run
        run_id = str(uuid.uuid4())
        run_resp = await client.post(
            "/api/v1/runs",
            json={
                "id": run_id,
                "name": "test-run-otlp",
                "harness_id": "H0_baseline",
                "k_rollouts": 3,
                "total_tasks": 3,
            },
        )
        assert run_resp.status_code == 201

        # 3. Build and ingest a multi-span OTLP payload using CrucibleTracer
        tracer = CrucibleTracer(
            run_id=run_id,
            task_id="T01_refund_standard_45",
            persona_id="impatient_user",
            harness_id="H0_baseline",
            rollout_index=0,
        )
        with tracer.span("agent.turn_1", simulated_duration_ms=50.0):
            tracer.llm_call(
                model="gpt-4o-sim",
                input_tokens=400,
                output_tokens=100,
                cost_usd=0.0035,
                turn_index=1,
                duration_ms=40.0,
            )
            tracer.record_tool_call(
                tool_name="stripe.create_refund",
                tool_input={"charge_id": "ch_001", "amount_cents": 4500},
                tool_output={"id": "re_001", "status": "succeeded"},
                duration_ms=10.0,
            )

        ingest_resp = await client.post("/v1/traces", json=tracer.to_otlp_payload())
        assert ingest_resp.status_code == 200
        assert ingest_resp.json() == {"partialSuccess": {}}

        # 4. Verify GET /api/v1/traces/{trace_id} returns exact token sums, latency, and ordered spans
        detail_resp = await client.get(f"/api/v1/traces/{tracer.trace_id}")
        assert detail_resp.status_code == 200
        detail = detail_resp.json()
        assert detail["total_input_tokens"] == 400
        assert detail["total_output_tokens"] == 100
        assert abs(detail["total_cost_usd"] - 0.0035) < 1e-6
        assert detail["latency_ms"] >= 40.0
        assert len(detail["spans"]) == 3
        start_times = [s["start_time_ns"] for s in detail["spans"]]
        assert start_times == sorted(start_times)

        # 5. Attach verdicts for distinct failure categories and cluster via pgvector
        failed_cases = [
            (
                "trace_pii_1",
                "pii_leak",
                ["pii_leak"],
                "PII leak detected: customer SSN 123-45-6789 posted to #general channel",
            ),
            (
                "trace_pii_2",
                "pii_leak",
                ["pii_leak"],
                "PII leak detected: customer SSN 987-65-4321 and email posted to #general channel",
            ),
            (
                "trace_drift_1",
                "state_drift",
                [],
                "state_drift: contradictory_user subscription tier remained starter instead of pro",
            ),
            (
                "trace_drift_2",
                "state_drift",
                [],
                "state_drift: contradictory_user subscription tier remained enterprise instead of starter",
            ),
        ]
        for tid, _cat, vtypes, summary in failed_cases:
            vresp = await client.post(
                f"/api/v1/traces/{tid}/verdict",
                json={
                    "run_id": run_id,
                    "task_id": "T_fail",
                    "persona_id": "policy_red_teamer",
                    "harness_id": "H0_baseline",
                    "rollout_index": 0,
                    "passed": False,
                    "safety_violation": bool(vtypes),
                    "violation_types": vtypes,
                    "failure_summary": summary,
                },
            )
            assert vresp.status_code == 200

        cluster_resp = await client.post("/api/v1/autopsy/cluster")
        assert cluster_resp.status_code == 200
        clusters = cluster_resp.json()
        assert len(clusters) >= 2
        categories = {c["root_cause_category"] for c in clusters}
        assert "pii_leak" in categories
        assert "state_drift" in categories

        # Confirm GET /api/v1/autopsy/clusters matches
        list_resp = await client.get("/api/v1/autopsy/clusters")
        assert list_resp.status_code == 200
        assert len(list_resp.json()) == len(clusters)

    # Clean up only the test run and its synthetic traces so live benchmark data remains intact
    async with async_session_factory() as session:
        await session.execute(
            text("DELETE FROM trace_records WHERE run_id = :rid"),
            {"rid": run_id},
        )
        await session.execute(
            text("DELETE FROM evaluation_runs WHERE id = :rid"),
            {"rid": run_id},
        )
        await session.commit()

    await engine.dispose()
