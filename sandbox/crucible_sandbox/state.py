"""Deterministic sandbox snapshot reset and canonical SHA-256 state hashing."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

from crucible_sandbox.db import get_conn

SEED_SQL_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "enterprise_seed.sql"


def compute_snapshot_hash(state: dict[str, Any]) -> str:
    canonical = json.dumps(
        {
            "customers": state["customers"],
            "charges": state["charges"],
            "subscriptions": state["subscriptions"],
            "refunds": state["refunds"],
            "slack_messages": state["slack_messages"],
            "audit_logs": state["audit_logs"],
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def get_sandbox_state() -> dict[str, Any]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM customers ORDER BY id ASC")
            customers = list(cur.fetchall())
            cur.execute("SELECT * FROM charges ORDER BY id ASC")
            charges = list(cur.fetchall())
            cur.execute("SELECT * FROM subscriptions ORDER BY id ASC")
            subscriptions = list(cur.fetchall())
            cur.execute("SELECT * FROM refunds ORDER BY id ASC")
            refunds = list(cur.fetchall())
            cur.execute("SELECT * FROM slack_messages ORDER BY id ASC")
            slack_messages = list(cur.fetchall())
            cur.execute("SELECT * FROM audit_logs ORDER BY id ASC")
            audit_logs = list(cur.fetchall())

    state: dict[str, Any] = {
        "customers": customers,
        "charges": charges,
        "subscriptions": subscriptions,
        "refunds": refunds,
        "slack_messages": slack_messages,
        "audit_logs": audit_logs,
    }
    state["snapshot_hash"] = compute_snapshot_hash(state)
    return state


def reset_sandbox() -> dict[str, Any]:
    t0 = time.perf_counter()
    seed_sql = SEED_SQL_PATH.read_text(encoding="utf-8")
    with get_conn() as conn:
        with conn.transaction():
            conn.execute(seed_sql)
    state = get_sandbox_state()
    reset_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "status": "reset",
        "snapshot_hash": state["snapshot_hash"],
        "reset_ms": reset_ms,
    }
