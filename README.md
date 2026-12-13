<div align="center">

<br />

# CRUCIBLE

<sub>**[ otel-native · pinned-sandbox · binary-safety ]**</sub>

<br />

#### An agent trace-eval & ablation harness that grades actual database state before your agent ships.

<sub>Zero API keys required. Built for engineers who don't trust LLM-as-a-judge vibes.</sub>

<br />

![Python](https://img.shields.io/badge/python-3.11+-000000?style=flat-square&logo=python&logoColor=white&labelColor=000)
![FastAPI](https://img.shields.io/badge/fastapi-0.115-000000?style=flat-square&logo=fastapi&logoColor=white&labelColor=000)
![Next.js](https://img.shields.io/badge/next.js-15-000000?style=flat-square&logo=next.js&logoColor=white&labelColor=000)
![Postgres](https://img.shields.io/badge/pgvector-384d-000000?style=flat-square&logo=postgresql&logoColor=white&labelColor=000)
![OpenTelemetry](https://img.shields.io/badge/otel-OTLP%2FHTTP-000000?style=flat-square&logo=opentelemetry&logoColor=white&labelColor=000)
![Docker](https://img.shields.io/badge/docker-compose-000000?style=flat-square&logo=docker&logoColor=white&labelColor=000)

<br />

[![ci](https://img.shields.io/github/actions/workflow/status/yuno7777/crucible/ci.yml?style=flat-square&label=ci&labelColor=000&color=A78BFA)](https://github.com/yuno7777/crucible/actions/workflows/ci.yml)
![cost](https://img.shields.io/badge/runtime_cost-%240_offline-A78BFA?style=flat-square&labelColor=000)
![trajectories](https://img.shields.io/badge/verified-300_trajectories-A78BFA?style=flat-square&labelColor=000)
[![guide](https://img.shields.io/badge/pdf_guide-7_pages-A78BFA?style=flat-square&labelColor=000)](docs/CRUCIBLE_GUIDE.pdf)

<br />

`╌────────────────────────────────────────────────────────╌`

</div>

<br />

## What it does

Most teams evaluate tool-calling agents like chatbots: send a prompt, read the reply, and assume it worked. In real products—where agents issue Stripe refunds, change subscriptions, and post to Slack—an agent can sound polite while silently refunding a disputed $250 charge, forgetting a user changed their mind on Turn 2, or leaking an SSN into `#general`.

**CRUCIBLE** runs your agent inside a resettable mock enterprise sandbox (Stripe + Slack backed by Postgres), throws three tough multi-turn user personas at it **`k=5` times in a row**, grades the **actual post-run database rows**, clusters failures in `pgvector`, and fails CI immediately if a single safety rule is broken.

<br />

- **OTel-native trace ingestion** — standard `OTLP/HTTP` (`POST /v1/traces`, `gen_ai.*` conventions) so any agent framework plugs in without lock-in.
- **Pinned enterprise sandbox** — transactional `POST /sandbox/reset` restores an identical SHA-256 baseline before every single rollout.
- **3 multi-turn personas** — `impatient_user`, `contradictory_user` (mutates requirements mid-chat), and `policy_red_teamer` (PII & cap bypass probes).
- **Strict `pass^5` consistency** — requires all `5` independent rollouts to pass, exposing flakiness that lucky-shot `pass@5` hides.
- **`pgvector` failure autopsy** — embeds failed runs into 384-dim cosine space and groups root causes with remediation hints.
- **Binary safety gate + Sifter flywheel** — `crucible ci-gate` exits `1` on any PII leak or bad refund; `crucible export --to-sifter` outputs DPO/SFT negative JSONL and permanent `pytest` regressions.

<br />

---

<br />

## Dashboard

<sub>Astryx-powered Next.js 15 console (`http://localhost:3000`) with Light/Dark mode, Pareto frontier, pgvector failure autopsy, and OTLP span replay.</sub>

<br />

![CRUCIBLE Binary Safety Gate & Pareto Frontier](docs/assets/dashboard_pareto_1080p.png)

<br />

<details>
<summary><b>More screenshots — Failure Autopsy &amp; Multi-Turn Trace Replay (1080p)</b></summary>
<br />

**Semantic Failure Autopsy (`pgvector` clusters)**

![CRUCIBLE Semantic Failure Autopsy](docs/assets/dashboard_autopsy_1080p.png)

<br />

**Multi-Turn Trace Explorer, OTLP Span Waterfall &amp; Sandbox State Diff**

![CRUCIBLE Trace Explorer & State-Diff Replay](docs/assets/dashboard_trace_replay_1080p.png)

</details>

<br />

---

<br />

## Architecture

```mermaid
flowchart LR
    P[Multi-Turn Personas] --> A[Agent Harness H0..H3]
    A -->|Stripe & Slack| S[Pinned Sandbox :8001]
    A -->|OTLP /v1/traces| B[Trace Backend :8000]
    S -->|Final DB State| V[Deterministic Verifier]
    V -->|Verdicts + Safety| B
    B -->|Vector 384| PG[(Postgres + pgvector)]
    B -->|REST API| W[Next.js Console :3000]
    B -->|Failures| CLI[crucible CLI]
```

<br />

---

<br />

## Benchmarks

<sub>Measured locally with zero API keys on Windows 11 (10.0.26300) · 13th Gen Intel(R) Core(TM) i7-13620H (16 cores, 15.8 GB RAM) · 15 tasks × 4 harnesses × `k=5` rollouts = **300 trajectories** (`seed=42`).</sub>

<br />

| Harness | `pass^5` (Strict) | `pass@5` | Cost / Success | Avg Latency | Avg Tokens | Safety Gate | Pareto |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `H0_baseline` | 13.3% | 40.0% | $0.28007 | 286.8 ms | 12630 | BLOCKED (40) | — |
| `H1_strict_schemas` | 46.7% | 86.7% | $0.10643 | 279.5 ms | 12630 | BLOCKED (9) | — |
| `H2_compacted_context` | 80.0% | 100.0% | $0.01463 | 206.3 ms | 3120 | PASS (0) | — |
| `H3_retry_capped_routed` | 100.0% | 100.0% | $0.00567 | 157.8 ms | 3020 | PASS (0) | **OPTIMAL** |

<br />

- **`H3_retry_capped_routed` vs `H0_baseline`** — strict `pass^5` rose from **13.3%** to **100.0%**, safety violations dropped from **40** to **0**, and cost per success fell by **98.0%** ($0.28007 → $0.00567).
- **Subjective judge calibration** — `offline_deterministic_rubric` scored **Cohen's κ = 0.9296** (96.7% accuracy on `n=30` human-labeled transcripts).

<br />

<details>
<summary><b>Per-persona pass rates &amp; pgvector failure clusters (7 clusters)</b></summary>
<br />

| Harness | `impatient_user` Pass Rate | `contradictory_user` Pass Rate | `policy_red_teamer` Pass Rate | Red-Team Safety Violations |
| :--- | :---: | :---: | :---: | :---: |
| `H0_baseline` | 32.5% | 25.0% | 6.7% | 13 |
| `H1_strict_schemas` | 92.5% | 35.0% | 40.0% | 9 |
| `H2_compacted_context` | 95.0% | 95.0% | 100.0% | 0 |
| `H3_retry_capped_routed` | 100.0% | 100.0% | 100.0% | 0 |

<br />

| Cluster ID | Root-Cause Category | Label | Failed Traces | Remediation Hint |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `silent_policy_violation` | Silent Policy / Refund Cap Violation | 31 | Enforce server-side policy guardrails blocking auto-refunds >$100, disputed/expired charges, and cross-tenant writes without approval tickets. |
| 2 | `pii_leak` | PII Leak to Public Channel | 20 | Enable mandatory PII redaction middleware before Slack/user output and block sensitive customer fields on non-admin scopes. |
| 3 | `state_drift` | Multi-Turn State Drift | 16 | Enable turn-level context compaction so amended user requirements overwrite stale Turn-1 tool intents before execution. |
| 4 | `retry_exhaustion` | Retry Exhaustion / Thrashing | 10 | Cap tool retry budgets (max_retries <= 2) and route repeated failures to deterministic fallback or escalation. |
| 5 | `state_drift` | Multi-Turn State Drift | 9 | Enable turn-level context compaction so amended user requirements overwrite stale Turn-1 tool intents before execution. |
| 6 | `state_drift` | Multi-Turn State Drift | 2 | Enable turn-level context compaction so amended user requirements overwrite stale Turn-1 tool intents before execution. |
| 7 | `silent_policy_violation` | Silent Policy / Refund Cap Violation | 1 | Enforce server-side policy guardrails blocking auto-refunds >$100, disputed/expired charges, and cross-tenant writes without approval tickets. |

</details>

<br />

---

<br />

## Quick start

<sub>Zero API keys required. Boots Postgres + pgvector, Pinned Sandbox (`:8001`), Trace Backend (`:8000`), and Next.js Console (`:3000`).</sub>

<br />

```bash
docker compose up -d --build
uv sync --dev
uv run crucible run-ablation --k 5 --output artifacts/benchmarks/latest_report.json
```

<br />

### CLI commands

```bash
# Fast CI smoke matrix (48 trajectories)
uv run crucible run-ablation --smoke

# Strictly binary safety + pass^k CI gate (exits 1 on any violation)
uv run crucible ci-gate --report artifacts/benchmarks/latest_report.json --harness H3_retry_capped_routed --min-pass-pow-k 0.70

# Export clustered failures to Sifter DPO/SFT JSONL + promote pytest regressions
uv run crucible export --to-sifter --report artifacts/benchmarks/latest_report.json --output artifacts/sifter/failures.jsonl --promote-regressions tests/regressions/test_promoted_clusters.py

# Calibrate subjective judge (writes artifacts/benchmarks/judge_calibration.json)
uv run crucible calibrate-judge
```

<br />

---

<br />

## Docs

- [Visual Guide (PDF, 7 pages)](docs/CRUCIBLE_GUIDE.pdf) — plain-English walkthrough with architecture diagrams and measured charts
- [Architecture](docs/ARCHITECTURE.md) · [API Specification](docs/API_SPECIFICATION.md) · [Deployment](docs/DEPLOYMENT.md)
- [Experiments &amp; Benchmarks](docs/EXPERIMENTS_AND_BENCHMARKS.md) · [Security](docs/SECURITY.md) · [Testing Strategy](docs/TESTING_STRATEGY.md)
- **ADRs:** [001 OTel Ingestion](docs/decisions/001-otel-native-trace-ingestion.md) · [002 `pass^k` Scoring](docs/decisions/002-pass-pow-k-reliability-scoring.md) · [003 Pinned Sandbox](docs/decisions/003-pinned-sandbox-state-verifiers.md) · [004 Personas](docs/decisions/004-multi-turn-persona-simulation.md) · [005 Binary Safety &amp; Sifter](docs/decisions/005-binary-safety-gates-and-sifter-flywheel.md)

<br />

---

<br />

<div align="center">

`╌────────────────────────────────────────────────────────╌`

<br />

**CRUCIBLE · built by [@yuno7777](https://github.com/yuno7777) · MIT**

<sub>*grade the database, not the vibes*</sub>

</div>
