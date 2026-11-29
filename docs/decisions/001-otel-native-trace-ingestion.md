# ADR 001: OpenTelemetry-Native OTLP/HTTP Trace Ingestion

## Context
Agent frameworks emit telemetry in incompatible proprietary formats, creating vendor lock-in and breaking cross-framework harness comparisons.

## Decision
Adopt OpenTelemetry OTLP/HTTP JSON (`POST /v1/traces`) with `gen_ai.*` semantic conventions as the sole trace ingestion wire protocol, paired with a lightweight zero-dependency `CrucibleTracer` SDK.

## Consequences
- Any OTel-instrumented agent (LangGraph, CrewAI, custom Python) can stream traces directly to Crucible without adapter rewrites.
- Exact span waterfalls, token counts, retries, and costs are normalized uniformly in PostgreSQL.

## Alternatives Considered
- Custom proprietary JSON log ingestion (rejected due to framework lock-in).
- Third-party hosted observability SaaS (rejected because it violates the zero-key offline guarantee).
