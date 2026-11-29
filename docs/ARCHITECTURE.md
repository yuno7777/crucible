# CRUCIBLE System Architecture

## Service Topology

CRUCIBLE is organized as a 4-container Docker Compose monorepo that runs in zero-key offline mode by default and optionally routes inference through Loom or external judges when credentials are supplied:

| Service | Port | Technology | Responsibility |
| :--- | :---: | :--- | :--- |
| `postgres` | `5432` | `pgvector/pgvector:pg16` | Stores `crucible` trace/cluster tables (`Vector(384)`) and `crucible_sandbox` enterprise fixtures |
| `sandbox` | `8001` | FastAPI + psycopg3 | Pinned Mock Enterprise APIs (Stripe + Slack), transactional `POST /sandbox/reset`, SHA-256 snapshot hashing |
| `backend` | `8000` | FastAPI + SQLAlchemy 2.0 + `pgvector` | OTLP/HTTP trace ingestion (`POST /v1/traces`), Pareto analytics, semantic failure autopsy clustering |
| `web` | `3000` | Next.js 15 + Tailwind CSS + Recharts | Dark-mode Trace Explorer, Pareto frontier chart, Binary Safety Banner, and Failure Autopsy |

## OTLP/HTTP Ingestion Pipeline

1. Agents (via `CrucibleTracer` or any standard OpenTelemetry SDK) emit `gen_ai.*` and `crucible.*` spans to `POST /v1/traces`.
2. `otlp_parser.py` decodes OTLP `AnyValue` variants (`stringValue`, `intValue`, `doubleValue`, `boolValue`, `arrayValue`, `kvlistValue`).
3. Spans are persisted in `span_records` and parent `trace_records` aggregates (`total_input_tokens`, `total_output_tokens`, `total_cost_usd`, `latency_ms`, `retry_count`) are recomputed atomically.

## `pgvector` Semantic Failure Autopsy

Failed or unsafe traces (`passed=False` or `safety_violation=True`) are embedded into a deterministic, L2-normalized 384-dimensional vector (`Vector(384)`) via `embeddings.py` (with an optional `CRUCIBLE_EMBEDDING_BACKEND=hf` hook). `POST /api/v1/autopsy/cluster` runs cosine-metric `AgglomerativeClustering(distance_threshold=0.45, linkage="average")` and stores cluster centroids, counts, sample trace IDs, and remediation hints in `failure_clusters`.

In the latest 300-trajectory benchmark run, **7** distinct failure cluster(s) were automatically isolated with baseline sandbox hash `343f04edba84ea2e...`.

## Loom & Sifter Integration Contracts

- **Loom Inference Routing (`crucible_sdk.loom_adapter.LoomAdapter`):** When `LOOM_BASE_URL` is configured, chat completions route through OpenAI-compatible Loom endpoints with automatic `gen_ai.*` token and cost telemetry.
- **Sifter Data Flywheel (`crucible export --to-sifter`):** Converts every failed trajectory into JSONL records tagged `sifter_target_format: "dpo_or_sft_negative"` and promotes permanent pytest guards into `tests/regressions/test_promoted_clusters.py`.
