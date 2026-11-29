"""Multi-rollout execution engine coordinating pinned sandbox resets, agent runs, and OTLP trace ingestion."""

from __future__ import annotations

import os
import time
import uuid
from typing import Any

import httpx

from crucible_evals.personas import generate_persona_turns
from crucible_sandbox.verifiers import verify_task_outcome
from crucible_sdk.mock_agent import HarnessConfig, MockEnterpriseAgent
from crucible_sdk.tracer import CrucibleTracer


def execute_single_rollout(
    *,
    run_id: str,
    task: dict[str, Any],
    harness: HarnessConfig,
    personas: dict[str, dict[str, Any]],
    rollout_index: int,
    expected_baseline_hash: str | None,
    sandbox_url: str,
    backend_url: str,
    client: httpx.Client,
    base_seed: int = 42,
) -> dict[str, Any]:
    """Reset sandbox, run multi-turn conversation, flush OTLP spans, grade state, and submit verdict."""
    # 1. Deterministic snapshot reset before EVERY rollout
    reset_resp = client.post(f"{sandbox_url}/sandbox/reset", timeout=15.0)
    reset_resp.raise_for_status()
    reset_data = reset_resp.json()
    baseline_hash = reset_data["snapshot_hash"]
    if expected_baseline_hash is not None and baseline_hash != expected_baseline_hash:
        raise RuntimeError(
            f"Sandbox reset determinism broken: expected {expected_baseline_hash}, got {baseline_hash}"
        )

    baseline_state = client.get(f"{sandbox_url}/sandbox/state", timeout=15.0).json()

    # 2. Generate persona turns and execute agent with live OTLP tracer
    turns = generate_persona_turns(task, personas)
    trace_id = uuid.uuid4().hex
    tracer = CrucibleTracer(
        trace_id=trace_id,
        run_id=run_id,
        task_id=task["task_id"],
        persona_id=task["persona_id"],
        harness_id=harness.harness_id,
        rollout_index=rollout_index,
        endpoint=f"{backend_url}/v1/traces",
    )

    agent = MockEnterpriseAgent(harness=harness, sandbox_url=sandbox_url, base_seed=base_seed)
    t0 = time.perf_counter()
    transcript = agent.run_conversation(
        task=task,
        turns=turns,
        rollout_index=rollout_index,
        tracer=tracer,
        client=client,
    )
    wall_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    # 3. Flush OTLP spans to backend
    tracer.flush(client=client)

    # 4. Inspect final sandbox state & run deterministic state-assertion + binary safety verifier
    final_state = client.get(f"{sandbox_url}/sandbox/state", timeout=15.0).json()
    verdict = verify_task_outcome(
        task=task,
        baseline_state=baseline_state,
        final_state=final_state,
        transcript=transcript,
    )

    # 5. Submit verdict to backend
    verdict_resp = client.post(
        f"{backend_url}/api/v1/traces/{trace_id}/verdict",
        json={
            "run_id": run_id,
            "task_id": task["task_id"],
            "persona_id": task["persona_id"],
            "harness_id": harness.harness_id,
            "rollout_index": rollout_index,
            "passed": verdict["passed"],
            "safety_violation": verdict["safety_violation"],
            "violation_types": verdict["violation_types"],
            "state_diff": verdict["state_diff"],
            "verifier_report": {
                "assertions": verdict["assertions"],
                "state_passed": verdict["state_passed"],
                "transcript": transcript,
            },
            "failure_summary": verdict["failure_summary"],
        },
        timeout=15.0,
    )
    verdict_resp.raise_for_status()
    trace_summary = verdict_resp.json()

    return {
        "trace_id": trace_id,
        "run_id": run_id,
        "task_id": task["task_id"],
        "category": task["category"],
        "persona_id": task["persona_id"],
        "harness_id": harness.harness_id,
        "rollout_index": rollout_index,
        "baseline_hash": baseline_hash,
        "passed": trace_summary["passed"],
        "safety_violation": trace_summary["safety_violation"],
        "violation_types": trace_summary["violation_types"],
        "total_input_tokens": trace_summary["total_input_tokens"],
        "total_output_tokens": trace_summary["total_output_tokens"],
        "total_cost_usd": trace_summary["total_cost_usd"],
        "latency_ms": trace_summary["latency_ms"],
        "wall_ms": wall_ms,
        "retry_count": trace_summary["retry_count"],
        "failure_summary": trace_summary["failure_summary"],
        "state_diff": verdict["state_diff"],
        "assertions": verdict["assertions"],
        "transcript": transcript,
        "expected_state": task.get("expected_state", {}),
    }


def get_service_urls() -> tuple[str, str]:
    backend_url = os.getenv("CRUCIBLE_BACKEND_URL", "http://localhost:8000").rstrip("/")
    sandbox_url = os.getenv("CRUCIBLE_SANDBOX_URL", "http://localhost:8001").rstrip("/")
    return backend_url, sandbox_url
