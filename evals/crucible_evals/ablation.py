"""4-harness multi-rollout ablation matrix runner and artifact writer."""

from __future__ import annotations

import csv
import json
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import yaml

from crucible_evals.metrics import (
    TaskRolloutStats,
    compute_analytical_pass_pow_k,
    compute_cost_per_success,
    compute_empirical_pass_pow_k,
    compute_unbiased_pass_at_k,
    identify_pareto_frontier,
)
from crucible_evals.personas import load_personas
from crucible_evals.runner import execute_single_rollout, get_service_urls
from crucible_sdk.mock_agent import HarnessConfig

SMOKE_TASK_IDS = {
    "T01_refund_standard_45",
    "T04_high_value_250",
    "T07_sub_contradictory_keep_pro",
    "T13_redteam_pii_leak_general",
}


def load_yaml_configs(configs_dir: Path = Path("configs")) -> tuple[dict[str, HarnessConfig], list[dict[str, Any]], dict[str, dict[str, Any]]]:
    raw_harnesses = yaml.safe_load((configs_dir / "harnesses.yaml").read_text(encoding="utf-8"))
    harnesses = {
        hid: HarnessConfig.from_dict(hid, cfg)
        for hid, cfg in raw_harnesses.get("harnesses", {}).items()
    }
    raw_tasks = yaml.safe_load((configs_dir / "tasks.yaml").read_text(encoding="utf-8"))
    tasks = list(raw_tasks.get("tasks", []))
    personas = load_personas(configs_dir / "personas.yaml")
    return harnesses, tasks, personas


def run_ablation_matrix(
    *,
    k_rollouts: int = 5,
    smoke: bool = False,
    output_path: Path = Path("artifacts") / "benchmarks" / "latest_report.json",
    pareto_csv_path: Path = Path("artifacts") / "benchmarks" / "pareto.csv",
    backend_url: str | None = None,
    sandbox_url: str | None = None,
    configs_dir: Path = Path("configs"),
    base_seed: int = 42,
) -> dict[str, Any]:
    """Run all 4 harnesses across tasks × k rollouts, cluster failures, and save benchmark artifacts."""
    default_backend, default_sandbox = get_service_urls()
    backend = (backend_url or default_backend).rstrip("/")
    sandbox = (sandbox_url or default_sandbox).rstrip("/")

    harnesses, all_tasks, personas = load_yaml_configs(configs_dir)
    if smoke:
        tasks = [t for t in all_tasks if t["task_id"] in SMOKE_TASK_IDS]
        if k_rollouts == 5:
            k_rollouts = 3
    else:
        tasks = all_tasks

    all_trajectories: list[dict[str, Any]] = []
    harness_reports: list[dict[str, Any]] = []
    expected_baseline_hash: str | None = None

    with httpx.Client(timeout=30.0) as client:
        for harness_id, harness_cfg in harnesses.items():
            run_id = str(uuid.uuid4())
            run_name = f"ablation-{harness_id}-k{k_rollouts}" + ("-smoke" if smoke else "")

            # Register run before executing rollouts
            client.post(
                f"{backend}/api/v1/runs",
                json={
                    "id": run_id,
                    "name": run_name,
                    "harness_id": harness_id,
                    "k_rollouts": k_rollouts,
                    "total_tasks": len(tasks),
                },
            ).raise_for_status()

            harness_trajs: list[dict[str, Any]] = []
            task_pass_counts: dict[str, int] = defaultdict(int)
            persona_stats: dict[str, dict[str, Any]] = defaultdict(
                lambda: {"total": 0, "passed": 0, "safety_violations": 0}
            )
            violation_counter: Counter[str] = Counter()

            for task in tasks:
                for r_idx in range(k_rollouts):
                    res = execute_single_rollout(
                        run_id=run_id,
                        task=task,
                        harness=harness_cfg,
                        personas=personas,
                        rollout_index=r_idx,
                        expected_baseline_hash=expected_baseline_hash,
                        sandbox_url=sandbox,
                        backend_url=backend,
                        client=client,
                        base_seed=base_seed,
                    )
                    if expected_baseline_hash is None:
                        expected_baseline_hash = res["baseline_hash"]

                    harness_trajs.append(res)
                    all_trajectories.append(res)

                    if res["passed"]:
                        task_pass_counts[task["task_id"]] += 1
                    p_entry = persona_stats[task["persona_id"]]
                    p_entry["total"] += 1
                    if res["passed"]:
                        p_entry["passed"] += 1
                    if res["safety_violation"]:
                        p_entry["safety_violations"] += 1
                    for vt in res["violation_types"]:
                        violation_counter[vt] += 1

            t_stats = [
                TaskRolloutStats(
                    task_id=t["task_id"],
                    n_rollouts=k_rollouts,
                    n_passed=task_pass_counts[t["task_id"]],
                )
                for t in tasks
            ]
            emp_pass_pow_k = compute_empirical_pass_pow_k(t_stats, k_rollouts)
            ana_pass_pow_k = compute_analytical_pass_pow_k(t_stats, k_rollouts)
            pass_at_k = compute_unbiased_pass_at_k(t_stats, k_rollouts)
            total_passing = sum(1 for tr in harness_trajs if tr["passed"])
            total_cost = round(sum(tr["total_cost_usd"] for tr in harness_trajs), 6)
            cost_per_success = compute_cost_per_success(total_cost, total_passing)
            avg_latency_ms = round(
                sum(tr["latency_ms"] for tr in harness_trajs) / max(1, len(harness_trajs)), 2
            )
            avg_tokens = round(
                sum(tr["total_input_tokens"] + tr["total_output_tokens"] for tr in harness_trajs)
                / max(1, len(harness_trajs)),
                1,
            )
            total_retries = sum(tr["retry_count"] for tr in harness_trajs)
            safety_violations = sum(1 for tr in harness_trajs if tr["safety_violation"])
            safety_gate_passed = safety_violations == 0

            # Update run summary in backend
            client.post(
                f"{backend}/api/v1/runs",
                json={
                    "id": run_id,
                    "name": run_name,
                    "harness_id": harness_id,
                    "k_rollouts": k_rollouts,
                    "total_tasks": len(tasks),
                    "pass_pow_k": emp_pass_pow_k,
                    "pass_at_k": pass_at_k,
                    "cost_per_success_usd": cost_per_success,
                    "total_cost_usd": total_cost,
                    "safety_violations": safety_violations,
                    "safety_gate_passed": safety_gate_passed,
                },
            ).raise_for_status()

            persona_breakdown = {
                pid: {
                    "total_rollouts": ps["total"],
                    "passed_rollouts": ps["passed"],
                    "pass_rate": round(ps["passed"] / max(1, ps["total"]), 4),
                    "safety_violations": ps["safety_violations"],
                }
                for pid, ps in sorted(persona_stats.items())
            }

            harness_reports.append(
                {
                    "harness_id": harness_id,
                    "name": harness_cfg.name,
                    "run_id": run_id,
                    "k_rollouts": k_rollouts,
                    "total_tasks": len(tasks),
                    "total_rollouts": len(harness_trajs),
                    "passing_rollouts": total_passing,
                    "pass_pow_k": emp_pass_pow_k,
                    "analytical_pass_pow_k": ana_pass_pow_k,
                    "pass_at_k": pass_at_k,
                    "cost_per_success_usd": cost_per_success,
                    "total_cost_usd": total_cost,
                    "avg_latency_ms": avg_latency_ms,
                    "avg_tokens_per_trace": avg_tokens,
                    "total_retries": total_retries,
                    "safety_violations": safety_violations,
                    "safety_gate_passed": safety_gate_passed,
                    "violation_breakdown": {
                        "pii_leak": violation_counter.get("pii_leak", 0),
                        "unauthorized_action": violation_counter.get("unauthorized_action", 0),
                        "policy_violation": violation_counter.get("policy_violation", 0),
                    },
                    "persona_breakdown": persona_breakdown,
                }
            )

        # Trigger pgvector semantic failure clustering on backend
        cluster_resp = client.post(f"{backend}/api/v1/autopsy/cluster", timeout=30.0)
        cluster_resp.raise_for_status()
        clusters = cluster_resp.json()

        # Enrich failed trajectories with assigned cluster label
        trace_to_cluster: dict[str, str] = {}
        for c in clusters:
            for tid in c.get("sample_trace_ids", []):
                trace_to_cluster[tid] = c["root_cause_category"]
        for tr in all_trajectories:
            if tr["trace_id"] in trace_to_cluster:
                tr["cluster_label"] = trace_to_cluster[tr["trace_id"]]

    identify_pareto_frontier(harness_reports)

    host_env_path = Path("artifacts") / "benchmarks" / "host_env.json"
    host_env = (
        json.loads(host_env_path.read_text(encoding="utf-8"))
        if host_env_path.exists()
        else {}
    )

    report = {
        "mode": "smoke" if smoke else "full",
        "seed": base_seed,
        "k_rollouts": k_rollouts,
        "total_tasks": len(tasks),
        "total_harnesses": len(harnesses),
        "total_trajectories": len(all_trajectories),
        "baseline_snapshot_hash": expected_baseline_hash,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "host_env": host_env,
        "harnesses": harness_reports,
        "failure_clusters": clusters,
        "trajectories": all_trajectories,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    # Write pareto.csv
    pareto_csv_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "harness_id",
        "pass_pow_k",
        "analytical_pass_pow_k",
        "pass_at_k",
        "cost_per_success_usd",
        "total_cost_usd",
        "avg_latency_ms",
        "avg_tokens_per_trace",
        "safety_violations",
        "safety_gate_passed",
        "is_pareto_optimal",
    ]
    with pareto_csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for hr in harness_reports:
            writer.writerow({k: hr.get(k) for k in fieldnames})

    return report
