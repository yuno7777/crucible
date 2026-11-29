# ADR 003: Pinned Enterprise Sandbox with Deterministic State-Assertion Verifiers

## Context
LLM-as-a-Judge grading of chat transcripts frequently rewards polite responses even when the agent mutated the wrong database row or silently violated billing policy.

## Decision
Run agents against a containerized Mock Enterprise Sandbox (Stripe + Slack backed by PostgreSQL) that resets transactionally before every rollout (`snapshot_hash=343f04edba84ea2e...`) and grade outcomes by asserting exact final database state.

## Consequences
- Objective correctness is 100% deterministic, zero-cost, and immune to judge sycophancy.
- Subjective communication quality is isolated to a separate calibrated decision judge (Cohen's kappa = `0.9296`).

## Alternatives Considered
- Pure LLM-as-a-Judge grading (rejected due to false positives on silent DB errors).
- Calling live Stripe/Slack test sandboxes (rejected due to rate limits, network flakiness, and API key requirements).
