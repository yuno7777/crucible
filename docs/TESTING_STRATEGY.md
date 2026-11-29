# CRUCIBLE Testing & Verification Strategy

## Test Pyramid

| Suite | File | Scope |
| :--- | :--- | :--- |
| OTLP & `pgvector` Backend | `tests/test_otlp_backend.py` | Multi-span OTLP ingestion, exact token/latency/cost sums, `pgvector` cosine clustering (`>= 2` clusters) |
| Sandbox & State Verifiers | `tests/test_sandbox_verifiers.py` | Transactional `POST /sandbox/reset` SHA-256 determinism, valid refund pass, state-drift detection, binary SSN & `$250` safety detection |
| Metrics & Personas | `tests/test_evals_metrics.py` | Exact empirical `pass^k`, analytical `pass^k`, unbiased `pass@k`, `cost_per_success_usd`, Pareto frontier, 3-turn persona generation |
| CLI & Sifter Flywheel | `tests/test_cli_and_flywheel.py` | Binary CI gate blocking on 1 PII leak even at 95% `pass^k`, valid Sifter JSONL export, promoted regression generation |
| Promoted Regressions | `tests/regressions/test_promoted_clusters.py` | Auto-generated pytest assertions locking every discovered failure cluster against regression on `H3_retry_capped_routed` |

## Continuous Integration (`.github/workflows/ci.yml`)

Every push and pull request runs:
1. **Python Job:** Spins up `pgvector/pgvector:pg16`, runs `uv run ruff check .`, `uv run pytest -v`, boots local Sandbox & Backend, executes `crucible run-ablation --smoke` (48 trajectories), and asserts `H3_retry_capped_routed` passes `ci-gate` (`exit 0`) while `H0_baseline` is blocked (`exit 1`).
2. **Web Job:** Runs `npm install`, `npm run lint`, and `npm run build` in `web/`.
