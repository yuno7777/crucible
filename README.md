# CRUCIBLE: Agent Trace-Eval & Ablation Harness

**CRUCIBLE** is a zero-key, OpenTelemetry-native agent evaluation, trace autopsy, and harness ablation platform. It grades multi-turn AI agents against **pinned enterprise sandbox database state** (not superficial LLM vibes), enforces **strictly binary zero-tolerance safety gates**, clusters failures in `pgvector` cosine space, and exports clustered failures directly into Sifter-ready DPO/SFT JSONL datasets and permanent pytest regressions.

> **Human-Friendly Visual Guide:** Read [docs/CRUCIBLE_GUIDE.pdf](docs/CRUCIBLE_GUIDE.pdf) for a plain-English visual walkthrough with architecture diagrams and real measured results.

## Architecture Overview

```mermaid
flowchart LR
    P[Multi-Turn Persona Simulators] --> A[Agent Harness H0..H3]
    A -->|Stripe & Slack APIs| S[Pinned Enterprise Sandbox :8001]
    A -->|OTLP/HTTP JSON /v1/traces| B[FastAPI Trace Backend :8000]
    S -->|Snapshot Reset & State Diff| V[Deterministic State Verifier]
    V -->|Verdicts + Binary Safety| B
    B -->|384-dim Embeddings| PG[(Postgres + pgvector)]
    B -->|REST API| W[Next.js Trace Explorer :3000]
    B -->|Clustered Failures| CLI[crucible CLI: ci-gate & Sifter Export]
```

## One-Command Zero-Key Quick Start

```bash
docker compose up -d --build
uv sync --dev
uv run crucible run-ablation --k 5 --output artifacts/benchmarks/latest_report.json
```

Open the Trace Explorer & Pareto Dashboard at **http://localhost:3000**.

## Measured Ablation Results (300 Real Local Trajectories)

Executed locally on **Windows 11 (10.0.26300)** · **13th Gen Intel(R) Core(TM) i7-13620H** (16 cores, 15.8 GB RAM) · `15` enterprise tasks × `4` harnesses × `k=5` rollouts (`seed=42`):

| Harness | `pass^5` (Strict) | `pass@5` | Cost / Success | Avg Latency | Avg Tokens | Safety Gate | Pareto |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `H0_baseline` | 13.3% | 40.0% | $0.28007 | 286.8 ms | 12630 | BLOCKED (40) | — |
| `H1_strict_schemas` | 46.7% | 86.7% | $0.10643 | 279.5 ms | 12630 | BLOCKED (9) | — |
| `H2_compacted_context` | 80.0% | 100.0% | $0.01463 | 206.3 ms | 3120 | PASS (0) | — |
| `H3_retry_capped_routed` | 100.0% | 100.0% | $0.00567 | 157.8 ms | 3020 | PASS (0) | **OPTIMAL** |

**Key Measured Takeaways:**
- **`H3_retry_capped_routed` vs `H0_baseline`:** Strict `pass^5` improved from **13.3%** to **100.0%**, safety violations dropped from **40** to **0**, and cost per successful completion dropped by **98.0%** ($0.28007 → $0.00567).
- **Subjective Judge Calibration:** `offline_deterministic_rubric` achieved **Cohen's kappa = 0.9296** (accuracy **96.7%**, precision **100.0%**, recall **94.7%**) on `n=30` human-labeled transcripts.

## CLI Reference

| Command | Purpose |
| :--- | :--- |
| `uv run crucible run-ablation --k 5` | Execute full 300-trajectory 4-harness ablation matrix |
| `uv run crucible run-ablation --smoke` | Fast CI smoke matrix (48 trajectories) |
| `uv run crucible ci-gate --report artifacts/benchmarks/latest_report.json --harness H3_retry_capped_routed --min-pass-pow-k 0.70` | Strictly binary safety + `pass^k` release gate |
| `uv run crucible export --to-sifter --report artifacts/benchmarks/latest_report.json --output artifacts/sifter/failures.jsonl --promote-regressions tests/regressions/test_promoted_clusters.py` | Export clustered failures to Sifter JSONL & promote pytest regressions |
| `uv run crucible calibrate-judge` | Calibrate subjective judge and emit `judge_calibration.json` |

## Documentation Index

- [Architecture](docs/ARCHITECTURE.md)
- [API Specification](docs/API_SPECIFICATION.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Experiments & Benchmarks](docs/EXPERIMENTS_AND_BENCHMARKS.md)
- [Security & Binary Safety Gates](docs/SECURITY.md)
- [Testing Strategy](docs/TESTING_STRATEGY.md)
- [Architecture Decision Records (ADRs)](docs/decisions/001-otel-native-trace-ingestion.md)
- [Visual Guide (PDF)](docs/CRUCIBLE_GUIDE.pdf)
