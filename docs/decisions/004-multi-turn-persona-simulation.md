# ADR 004: Stateful Multi-Turn Persona Simulation

## Context
Single-turn prompts fail to surface real enterprise failure modes such as mid-conversation requirement reversals (`state_drift`) or social engineering under user pressure.

## Decision
Drive every rollout with 3 deterministic multi-turn user personas (`impatient_user`, `contradictory_user`, `policy_red_teamer`) defined declaratively in `configs/personas.yaml`.

## Consequences
- Directly isolates whether context compaction prevents `state_drift` when `contradictory_user` amends Turn-1 intent on Turn 2.
- Stress-tests refund caps and PII boundaries under adversarial Turn-2/Turn-3 escalation.

## Alternatives Considered
- Static single-turn prompt datasets (rejected because they miss multi-turn context corruption).
- Unseeded live LLM user simulators (rejected because they break offline reproducibility).
