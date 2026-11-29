"""Shared pytest fixtures for Crucible backend, sandbox, and eval tests."""

from __future__ import annotations

import os

import pytest

# Ensure deterministic offline test defaults pointing to local Docker postgres
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://crucible:crucible@localhost:5432/crucible"
)
os.environ.setdefault(
    "SANDBOX_DATABASE_URL",
    "postgresql+psycopg://crucible:crucible@localhost:5432/crucible_sandbox",
)
os.environ.setdefault("CRUCIBLE_EMBEDDING_BACKEND", "deterministic")


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"
