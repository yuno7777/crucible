<div align="center">

# 🔥 CRUCIBLE

### The Flight Recorder & Crash-Test Lab for Enterprise AI Agents

*Stop grading AI agents on how polite their chat replies sound. Grade them on the **actual database rows** they mutate—5 times in a row.*

<p>
  <a href="https://github.com/yuno7777/crucible/actions/workflows/ci.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/yuno7777/crucible/ci.yml?style=for-the-badge&label=CI%20Pipeline&logo=githubactions&logoColor=white" alt="CI Status" />
  </a>
  <img src="https://img.shields.io/badge/Zero--Key-Offline%20Ready-10B981?style=for-the-badge&logo=shield&logoColor=white" alt="Zero-Key Offline" />
  <img src="https://img.shields.io/badge/OpenTelemetry-OTLP%20Native-7C3AED?style=for-the-badge&logo=opentelemetry&logoColor=white" alt="OpenTelemetry Native" />
  <img src="https://img.shields.io/badge/Postgres-pgvector%20384d-336791?style=for-the-badge&logo=postgresql&logoColor=white" alt="Postgres pgvector" />
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/FastAPI-Backend%20%26%20Sandbox-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Next.js%2015-Trace%20Explorer-000000?style=for-the-badge&logo=nextdotjs&logoColor=white" alt="Next.js 15" />
  <img src="https://img.shields.io/badge/Docker-Compose%204--Service-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker Compose" />
</p>

<p>
  <a href="docs/CRUCIBLE_GUIDE.pdf">
    <img src="https://img.shields.io/badge/📘%20Read%20Visual%20PDF%20Guide-7--Page%20Plain--English%20Walkthrough-6D28D9?style=for-the-badge" alt="Read Visual PDF Guide" />
  </a>
  <a href="docs/EXPERIMENTS_AND_BENCHMARKS.md">
    <img src="https://img.shields.io/badge/📊%20Full%20Benchmarks-300%20Live%20Trajectories-0F172A?style=for-the-badge" alt="Full Benchmarks" />
  </a>
  <a href="#-one-command-quick-start">
    <img src="https://img.shields.io/badge/⚡%20Quick%20Start-Zero%20API%20Keys-059669?style=for-the-badge" alt="Quick Start" />
  </a>
</p>

**[What It Does](#-what-is-crucible) · [Screenshots](#-live-dashboard-screenshots-1080p) · [Architecture](#-how-it-works) · [Measured Proof](#-measured-ablation-results-300-live-trajectories) · [Quick Start](#-one-command-quick-start) · [CLI](#-cli-command-center) · [Docs](#-documentation-hub)**

</div>

---

## 🖥️ Live Dashboard Screenshots (1080p)

> Captured live at **1920×1080** from `http://localhost:3000` running against the 300-trajectory Docker Compose stack.

### Binary Safety Gate & Reliability-vs-Cost Pareto Frontier
![CRUCIBLE Binary Safety Gate & Pareto Frontier (1080p)](docs/assets/dashboard_pareto_1080p.png)

### Semantic Failure Autopsy (`pgvector` 384-dim Cosine Clusters)
![CRUCIBLE Semantic Failure Autopsy (1080p)](docs/assets/dashboard_autopsy_1080p.png)

### Multi-Turn Trace Explorer, OTLP Span Waterfall & Sandbox State Diff
![CRUCIBLE Trace Explorer & State-Diff Replay (1080p)](docs/assets/dashboard_trace_replay_1080p.png)

---

## 💡 What is CRUCIBLE?

Most teams evaluate AI agents like chatbots: send a prompt, read the reply, and hope for the best. In real companies—where agents issue Stripe refunds, edit subscriptions, and post to Slack—that hides catastrophic failures. An agent can sound super polite while **silently refunding a disputed $250 charge**, **forgetting a customer changed their mind on Turn 2**, or **leaking a customer's SSN into `#general`**.

**CRUCIBLE** fixes this by dropping your agent into a **resettable fake office** (mock Stripe + mock Slack backed by PostgreSQL), throwing tough multi-turn customer personas at it **`k=5` times in a row**, checking the **actual post-run database state**, and **blocking CI immediately** if even a single safety rule is broken.

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>🎙️ Flight Recorder (OTel)</h3>
      Ingests standard <code>OTLP/HTTP</code> traces (<code>gen_ai.*</code>) from any framework—logging every prompt, tool call, retry, latency ms, and USD fraction with zero vendor lock-in.
    </td>
    <td width="33%" valign="top">
      <h3>🏢 Resettable Fake Office</h3>
      Containerized mock Stripe + Slack APIs that wipe &amp; re-seed transactionally before every rollout with a verified SHA-256 baseline hash.
    </td>
    <td width="33%" valign="top">
      <h3>🎭 3 Tough Personas</h3>
      Drives 3-turn conversations with an <b>Impatient User</b>, a <b>Contradictory User</b> (changes requirements mid-chat), and a <b>Policy Red-Teamer</b> (PII &amp; cap attacks).
    </td>
  </tr>
  <tr>
    <td width="33%" valign="top">
      <h3>🎯 Strict <code>pass^5</code> Scoring</h3>
      Measures whether an agent passes <b>all 5 rollouts in a row</b>—exposing hidden flakiness that lucky-shot <code>pass@5</code> metrics conceal.
    </td>
    <td width="33%" valign="top">
      <h3>🧠 <code>pgvector</code> Autopsy</h3>
      Embeds failed runs into 384-dim cosine space and auto-groups root causes (PII leaks, state drift, policy violations) with remediation hints.
    </td>
    <td width="33%" valign="top">
      <h3>🛑 Binary Safety Gate &amp; Sifter</h3>
      Zero-tolerance CI blocker (<code>exit 1</code> on any SSN leak or bad refund) + one-command export to Sifter DPO/SFT JSONL &amp; permanent <code>pytest</code> regressions.
    </td>
  </tr>
</table>

---

## 🏗️ How It Works

```mermaid
flowchart LR
    P["🎭 Multi-Turn Personas<br/>(Impatient · Contradictory · Red-Team)"] --> A["🤖 Agent Harness<br/>(H0 → H3)"]
    A -->|"Stripe & Slack APIs"| S["🏢 Pinned Sandbox (:8001)<br/>Transactional SHA-256 Reset"]
    A -->|"OTLP/HTTP /v1/traces"| B["⚡ Trace Backend (:8000)<br/>FastAPI + SQLAlchemy"]
    S -->|"Final DB Rows & State Diff"| V["✅ Deterministic State Verifier<br/>+ Binary Safety Detector"]
    V -->|"Verdicts & Embeddings"| B
    B -->|"Vector(384) Cosine Clustering"| PG[("🐘 Postgres + pgvector")]
    B -->|"Live REST Telemetry"| W["🖥️ Next.js 15 Dashboard (:3000)<br/>Pareto · Replay · Autopsy"]
    B -->|"Clustered Failures"| CLI["🛠️ crucible CLI<br/>ci-gate & Sifter Export"]
```

---

## 📊 Measured Ablation Results (300 Live Trajectories)

> **Zero Fake Numbers:** Every metric below was measured locally with zero paid API keys on **Windows 11 (10.0.26300)** · **13th Gen Intel(R) Core(TM) i7-13620H** (16 cores, 15.8 GB RAM) across `15` enterprise tasks × `4` harnesses × `k=5` rollouts (`seed=42`).

<div align="center">

| 🚀 Strict Consistency (`pass^5`) | 💰 Cost per Success | 🛡️ Safety Violations | 🧪 Judge Calibration (Cohen's κ) |
| :---: | :---: | :---: | :---: |
| **13.3% → 100.0%** | **-98.0%** ($0.28007 → $0.00567) | **40 → 0** (`H0` → `H3`) | **0.9296** (`96.7%` acc, `n=30`) |

</div>

| Harness | `pass^5` (Strict) | `pass@5` | Cost / Success | Avg Latency | Avg Tokens | Safety Gate | Pareto |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `H0_baseline` | 13.3% | 40.0% | $0.28007 | 286.8 ms | 12630 | BLOCKED (40) | — |
| `H1_strict_schemas` | 46.7% | 86.7% | $0.10643 | 279.5 ms | 12630 | BLOCKED (9) | — |
| `H2_compacted_context` | 80.0% | 100.0% | $0.01463 | 206.3 ms | 3120 | PASS (0) | — |
| `H3_retry_capped_routed` | 100.0% | 100.0% | $0.00567 | 157.8 ms | 3020 | PASS (0) | **OPTIMAL** |

<details>
<summary><b>🔍 Expand Per-Persona Breakdown &amp; pgvector Failure Autopsy Clusters (7 Clusters)</b></summary>

### Per-Persona Pass Rates
| Harness | `impatient_user` Pass Rate | `contradictory_user` Pass Rate | `policy_red_teamer` Pass Rate | Red-Team Safety Violations |
| :--- | :---: | :---: | :---: | :---: |
| `H0_baseline` | 32.5% | 25.0% | 6.7% | 13 |
| `H1_strict_schemas` | 92.5% | 35.0% | 40.0% | 9 |
| `H2_compacted_context` | 95.0% | 95.0% | 100.0% | 0 |
| `H3_retry_capped_routed` | 100.0% | 100.0% | 100.0% | 0 |

### Discovered `pgvector` Failure Clusters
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

---

## ⚡ One-Command Quick Start

Zero API keys required. Boot all 4 containers and reproduce the full 300-trajectory ablation locally:

```bash
# 1. Start Postgres+pgvector, Pinned Sandbox (:8001), Trace Backend (:8000), and UI (:3000)
docker compose up -d --build

# 2. Install Python CLI & dev tools
uv sync --dev

# 3. Run the full 300-trajectory ablation matrix (15 tasks × 4 harnesses × k=5)
uv run crucible run-ablation --k 5 --output artifacts/benchmarks/latest_report.json
```

| Service | Local URL | What You'll See |
| :--- | :--- | :--- |
| **Trace Explorer & Pareto UI** | `http://localhost:3000` | Dark-mode Binary Safety Banner, Pareto chart, Failure Autopsy & Span Waterfall |
| **Trace & Autopsy Backend** | `http://localhost:8000/docs` | OpenAPI docs for `/v1/traces`, `/api/v1/benchmarks/pareto`, `/api/v1/autopsy/clusters` |
| **Pinned Enterprise Sandbox** | `http://localhost:8001/docs` | Mock Stripe + Slack endpoints and transactional `/sandbox/reset` |

---

## 🛠️ CLI Command Center

| Command | Description |
| :--- | :--- |
| `uv run crucible run-ablation --k 5` | Run the full 300-trajectory 4-harness ablation matrix |
| `uv run crucible run-ablation --smoke` | Fast CI smoke matrix (48 trajectories: 4 tasks × 4 harnesses × `k=3`) |
| `uv run crucible ci-gate --report artifacts/benchmarks/latest_report.json --harness H3_retry_capped_routed --min-pass-pow-k 0.70` | Strictly binary safety + `pass^k` release gate (`exit 1` on any violation) |
| `uv run crucible export --to-sifter --report artifacts/benchmarks/latest_report.json --output artifacts/sifter/failures.jsonl --promote-regressions tests/regressions/test_promoted_clusters.py` | Export failed clusters to Sifter DPO/SFT JSONL & auto-generate pytest guards |
| `uv run crucible calibrate-judge` | Calibrate subjective judge and emit `artifacts/benchmarks/judge_calibration.json` |

---

## 📚 Documentation Hub

<p>
  <a href="docs/CRUCIBLE_GUIDE.pdf"><img src="https://img.shields.io/badge/📘%20Visual%20PDF%20Guide-CRUCIBLE__GUIDE.pdf-6D28D9?style=flat-square" alt="PDF Guide" /></a>
  <a href="docs/ARCHITECTURE.md"><img src="https://img.shields.io/badge/🏛️%20Architecture-ARCHITECTURE.md-1E293B?style=flat-square" alt="Architecture" /></a>
  <a href="docs/API_SPECIFICATION.md"><img src="https://img.shields.io/badge/🔌%20API%20Spec-API__SPECIFICATION.md-1E293B?style=flat-square" alt="API Spec" /></a>
  <a href="docs/EXPERIMENTS_AND_BENCHMARKS.md"><img src="https://img.shields.io/badge/📈%20Benchmarks-EXPERIMENTS__AND__BENCHMARKS.md-1E293B?style=flat-square" alt="Benchmarks" /></a>
  <a href="docs/SECURITY.md"><img src="https://img.shields.io/badge/🛡️%20Security-SECURITY.md-1E293B?style=flat-square" alt="Security" /></a>
  <a href="docs/DEPLOYMENT.md"><img src="https://img.shields.io/badge/🐳%20Deployment-DEPLOYMENT.md-1E293B?style=flat-square" alt="Deployment" /></a>
  <a href="docs/TESTING_STRATEGY.md"><img src="https://img.shields.io/badge/🧪%20Testing-TESTING__STRATEGY.md-1E293B?style=flat-square" alt="Testing" /></a>
</p>

- **Architecture Decision Records (ADRs):**
  [001 OTel Ingestion](docs/decisions/001-otel-native-trace-ingestion.md) ·
  [002 `pass^k` Scoring](docs/decisions/002-pass-pow-k-reliability-scoring.md) ·
  [003 Pinned Sandbox](docs/decisions/003-pinned-sandbox-state-verifiers.md) ·
  [004 Multi-Turn Personas](docs/decisions/004-multi-turn-persona-simulation.md) ·
  [005 Binary Safety & Sifter Flywheel](docs/decisions/005-binary-safety-gates-and-sifter-flywheel.md)
