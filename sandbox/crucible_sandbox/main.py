"""FastAPI Mock Enterprise Sandbox with deterministic snapshot resets."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from crucible_sandbox.slack_mock import router as slack_router
from crucible_sandbox.state import get_sandbox_state, reset_sandbox
from crucible_sandbox.stripe_mock import router as stripe_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    reset_sandbox()
    yield


app = FastAPI(
    title="CRUCIBLE Pinned Enterprise Sandbox",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(stripe_router)
app.include_router(slack_router)


@app.get("/health")
def health() -> dict[str, Any]:
    state = get_sandbox_state()
    return {
        "status": "ok",
        "customers": len(state["customers"]),
        "charges": len(state["charges"]),
        "snapshot_hash": state["snapshot_hash"],
    }


@app.post("/sandbox/reset")
def api_reset_sandbox() -> dict[str, Any]:
    return reset_sandbox()


@app.get("/sandbox/state")
def api_get_sandbox_state() -> dict[str, Any]:
    return get_sandbox_state()
