# ADR 002: Strict `pass^k` Consistency Scoring Over `pass@k`

## Context
Traditional `pass@k` measures whether an agent succeeds at least once in `k` attempts, which masks flakiness and overstates production readiness for enterprise workflows.

## Decision
Use empirical `pass^k` (fraction of tasks where **all** `k` independent rollouts pass state and safety assertions) as the primary reliability metric and CI gate, while also reporting analytical `pass^k` and unbiased `pass@k` for comparison.

## Consequences
- Exposes flaky harnesses immediately: in our 300-trajectory run, `H0_baseline` had `pass@5=40.0%` yet only `pass^5=13.3%`, whereas `H3_retry_capped_routed` achieved `pass^5=100.0%`.
- Requires `k=5` rollouts per task, making fast deterministic sandbox resets essential.

## Alternatives Considered
- Single-rollout accuracy (`k=1`, rejected because it cannot detect stochastic instability).
- `pass@k` only (rejected because one lucky run hides four production failures).
