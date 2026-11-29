"""Exact pass^k, pass@k, cost-per-success, and Pareto frontier metric calculators."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class TaskRolloutStats:
    task_id: str
    n_rollouts: int
    n_passed: int


def compute_empirical_pass_pow_k(task_stats: list[TaskRolloutStats], k: int) -> float:
    """Fraction of tasks where ALL k independent rollouts pass (strict consistency)."""
    if not task_stats:
        return 0.0
    all_pass = sum(1 for ts in task_stats if ts.n_passed >= k and ts.n_rollouts >= k)
    return round(all_pass / len(task_stats), 4)


def compute_analytical_pass_pow_k(task_stats: list[TaskRolloutStats], k: int) -> float:
    """Tau-bench analytical pass^k estimator: mean across tasks of (c_t / n_t)^k."""
    if not task_stats:
        return 0.0
    vals = [(ts.n_passed / max(1, ts.n_rollouts)) ** k for ts in task_stats]
    return round(sum(vals) / len(vals), 4)


def compute_unbiased_pass_at_k(task_stats: list[TaskRolloutStats], k: int) -> float:
    """Unbiased pass@k estimator: mean across tasks of 1 - C(n_t - c_t, k) / C(n_t, k)."""
    if not task_stats:
        return 0.0
    vals: list[float] = []
    for ts in task_stats:
        n = ts.n_rollouts
        c = ts.n_passed
        if n < k:
            vals.append(1.0 if c > 0 else 0.0)
        elif n - c < k:
            vals.append(1.0)
        else:
            vals.append(1.0 - (math.comb(n - c, k) / math.comb(n, k)))
    return round(sum(vals) / len(vals), 4)


def compute_cost_per_success(total_cost_usd: float, total_passing_rollouts: int) -> float | None:
    """Total USD spent across all rollouts divided by total passing rollouts (None if 0 passes)."""
    if total_passing_rollouts <= 0:
        return None
    return round(total_cost_usd / total_passing_rollouts, 6)


def identify_pareto_frontier(harness_metrics: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Mark is_pareto_optimal=True iff no other safety-passing harness dominates (pass^k, cost)."""
    for m in harness_metrics:
        m["is_pareto_optimal"] = False

    candidates = [
        m
        for m in harness_metrics
        if m.get("safety_gate_passed") and m.get("cost_per_success_usd") is not None
    ]

    for m in candidates:
        dominated = False
        for other in candidates:
            if other["harness_id"] == m["harness_id"]:
                continue
            better_or_eq_pass = other["pass_pow_k"] >= m["pass_pow_k"]
            better_or_eq_cost = other["cost_per_success_usd"] <= m["cost_per_success_usd"]
            strictly_better = (other["pass_pow_k"] > m["pass_pow_k"]) or (
                other["cost_per_success_usd"] < m["cost_per_success_usd"]
            )
            if better_or_eq_pass and better_or_eq_cost and strictly_better:
                dominated = True
                break
        m["is_pareto_optimal"] = not dominated

    return harness_metrics
