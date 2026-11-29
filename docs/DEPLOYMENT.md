# CRUCIBLE Deployment & Operations Guide

## Local Zero-Key Deployment (Docker Compose)

No external API keys are required to run the full 4-service stack:

```bash
docker compose up -d --build
```

Verify service health:
- Backend + `pgvector`: `http://localhost:8000/health`
- Pinned Sandbox: `http://localhost:8001/health`
- Next.js Dashboard: `http://localhost:3000`

## Environment Variables (`.env.example`)

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `DATABASE_URL` | `postgresql+asyncpg://crucible:crucible@localhost:5432/crucible` | Backend Postgres + `pgvector` DSN |
| `SANDBOX_DATABASE_URL` | `postgresql+psycopg://crucible:crucible@localhost:5432/crucible_sandbox` | Sandbox Postgres DSN |
| `CRUCIBLE_BACKEND_URL` | `http://localhost:8000` | Backend base URL for CLI & eval runner |
| `CRUCIBLE_OTLP_ENDPOINT` | `http://localhost:8000/v1/traces` | OTLP/HTTP trace receiver endpoint |
| `CRUCIBLE_SANDBOX_URL` | `http://localhost:8001` | Sandbox base URL for agent & verifier |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Public API URL consumed by Next.js dashboard |
| `CRUCIBLE_EMBEDDING_BACKEND` | `deterministic` | `deterministic` (zero-download offline) or `hf` (`sentence-transformers`) |
| `LOOM_BASE_URL` | _(empty)_ | Optional OpenAI-compatible Loom inference router URL |
| `CRUCIBLE_JUDGE_MODEL` | `offline` | `offline`, `laya`, or `gemini` for subjective judge calibration |

## Verified Reference Host Environment

This deployment and benchmark suite was verified on:
- **OS:** Windows 11 (10.0.26300)
- **CPU:** 13th Gen Intel(R) Core(TM) i7-13620H (16 logical cores)
- **RAM:** 15.8 GB
- **Python / uv:** Python 3.13.15 / uv 0.12.10 (3c979abda 2026-09-04 x86_64-pc-windows-msvc)
- **Node / npm:** v24.19.0 / npm 11.17.0
- **Docker:** Docker version 29.9.1, build dfc520d / Docker Compose version v5.6.0
