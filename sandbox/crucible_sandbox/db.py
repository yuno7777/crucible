"""Synchronous psycopg3 connection helper for the Crucible Mock Enterprise Sandbox."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row


def get_sandbox_dsn() -> str:
    raw = os.getenv(
        "SANDBOX_DATABASE_URL",
        "postgresql+psycopg://crucible:crucible@localhost:5432/crucible_sandbox",
    )
    # Normalize SQLAlchemy-style scheme to libpq/psycopg DSN
    return raw.replace("postgresql+psycopg://", "postgresql://").replace(
        "postgresql+asyncpg://", "postgresql://"
    )


@contextmanager
def get_conn() -> Iterator[psycopg.Connection]:
    with psycopg.connect(get_sandbox_dsn(), row_factory=dict_row) as conn:
        yield conn
