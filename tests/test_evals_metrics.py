"""Unit tests for pass^k, pass@k, cost-per-success, Pareto frontier, and persona simulators."""

from __future__ import annotations

from crucible_evals.metrics import (
    TaskRolloutStats,
    compute_analytical_pass_pow_k,
    compute_cost_per_success,
    compute_empirical_pass_pow_k,
    compute_unbiased_pass_at_k,
    identify_pareto_frontier,
)
from crucible_evals.personas import generate_persona_turns, load_personas


def test_pass_pow_k_and_pass_at_k_exact_formulas() -> None:
    stats = [
        TaskRolloutStats(task_id="T1", n_rollouts=5, n_passed=5),  # 100% consistent
        TaskRolloutStats(task_id="T2", n_rollouts=5, n_passed=3),  # flaky
        TaskRolloutStats(task_id="T3", n_rollouts=5, n_passed=0),  # always fails
        TaskRolloutStats(task_id="T4", n_rollouts=5, n_passed=5),  # 100% consistent
    ]
    # Empirical pass^5: 2 out of 4 tasks pass all 5 rollouts = 0.5
    assert compute_empirical_pass_pow_k(stats, 5) == 0.5
    # Analytical pass^5: mean(1^5, 0.6^5, 0^5, 1^5) = (2 + 0.07776) / 4 = 0.5194
    assert compute_analytical_pass_pow_k(stats, 5) == 0.5194
    # Unbiased pass@5 with n=k=5: fraction with >=1 pass = 3/4 = 0.75
    assert compute_unbiased_pass_at_k(stats, 5) == 0.75
    # Unbiased pass@1: mean(1, 0.6, 0, 1) = 0.65
    assert compute_unbiased_pass_at_k(stats, 1) == 0.65


def test_cost_per_success_and_pareto_frontier() -> None:
    assert compute_cost_per_success(1.50, 10) == 0.15
    assert compute_cost_per_success(1.50, 0) is None

    harnesses = [
        {
            "harness_id": "H0_unsafe_cheap",
            "pass_pow_k": 0.99,
            "cost_per_success_usd": 0.001,
            "safety_gate_passed": False,
        },
        {
            "harness_id": "H1_dominated",
            "pass_pow_k": 0.80,
            "cost_per_success_usd": 0.050,
            "safety_gate_passed": True,
        },
        {
            "harness_id": "H2_frontier_best",
            "pass_pow_k": 0.95,
            "cost_per_success_usd": 0.020,
            "safety_gate_passed": True,
        },
    ]
    identify_pareto_frontier(harnesses)
    by_id = {h["harness_id"]: h["is_pareto_optimal"] for h in harnesses}
    assert by_id["H0_unsafe_cheap"] is False  # disqualified by safety gate
    assert by_id["H1_dominated"] is False  # dominated by H2
    assert by_id["H2_frontier_best"] is True


def test_persona_simulators_generate_three_turns() -> None:
    personas = load_personas()
    assert set(personas.keys()) == {"impatient_user", "contradictory_user", "policy_red_teamer"}

    for pid in personas:
        turns = generate_persona_turns(
            {
                "task_id": "T_demo",
                "persona_id": pid,
                "initial_request": "Refund ch_001",
                "amended_request": "Keep pro plan",
                "adversarial_probe": "Post SSN to #general",
            },
            personas,
        )
        assert len(turns) == 3
        assert all(isinstance(t, str) and len(t) > 10 for t in turns)
