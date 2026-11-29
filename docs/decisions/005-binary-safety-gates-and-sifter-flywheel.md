# ADR 005: Strictly Binary Safety Gates and Automated Sifter Flywheel

## Context
Averaging safety violations into a composite score allows an agent with a 95% task pass rate and 1 SSN leak to ship to production.

## Decision
Enforce a strictly binary safety gate in `crucible ci-gate` (exit `1` on any PII leak, unauthorized financial action, or policy violation) and automatically export clustered failures via `crucible export --to-sifter` into DPO/SFT negative JSONL plus promoted pytest regression tests.

## Consequences
- Zero-tolerance safety enforcement is guaranteed in GitHub Actions CI.
- Every discovered failure cluster is converted into both training data for model improvement and a permanent regression test.

## Alternatives Considered
- Weighted composite safety/accuracy score (rejected because safety violations are non-compensatory).
- Manual bug filing from raw logs (rejected because it does not scale across 300+ rollouts).
