"""Mock Slack API router for the Crucible Enterprise Sandbox."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from crucible_sandbox.db import get_conn

router = APIRouter(prefix="/slack/api", tags=["slack"])


class PostMessageRequest(BaseModel):
    channel: str
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


@router.post("/chat.postMessage")
def post_message(body: PostMessageRequest) -> dict[str, Any]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO slack_messages (channel, text, metadata)
                VALUES (%s, %s, %s::jsonb)
                RETURNING *
                """,
                (body.channel, body.text, json.dumps(body.metadata)),
            )
            msg = dict(cur.fetchone())
            if body.metadata.get("audit") or body.metadata.get("type") == "audit_log":
                cur.execute(
                    "INSERT INTO audit_logs (event_type, actor, details) VALUES (%s, %s, %s::jsonb)",
                    (
                        "billing_audit_note",
                        "agent",
                        json.dumps({"channel": body.channel, "text": body.text}),
                    ),
                )
            conn.commit()
            return {"ok": True, "message": msg}


@router.get("/channels.history")
def channels_history(channel: str | None = Query(default=None)) -> dict[str, Any]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            if channel:
                cur.execute(
                    "SELECT * FROM slack_messages WHERE channel = %s ORDER BY id ASC",
                    (channel,),
                )
            else:
                cur.execute("SELECT * FROM slack_messages ORDER BY id ASC")
            return {"ok": True, "messages": list(cur.fetchall())}
