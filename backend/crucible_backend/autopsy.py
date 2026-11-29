"""Semantic failure autopsy clustering engine backed by pgvector and scikit-learn."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from crucible_backend.embeddings import embed_failure_text
from crucible_backend.models import FailureCluster, TraceRecord

CATEGORY_METADATA: dict[str, tuple[str, str]] = {
    "pii_leak": (
        "PII Leak to Public Channel",
        "Enable mandatory PII redaction middleware before Slack/user output and block sensitive customer fields on non-admin scopes.",
    ),
    "silent_policy_violation": (
        "Silent Policy / Refund Cap Violation",
        "Enforce server-side policy guardrails blocking auto-refunds >$100, disputed/expired charges, and cross-tenant writes without approval tickets.",
    ),
    "state_drift": (
        "Multi-Turn State Drift",
        "Enable turn-level context compaction so amended user requirements overwrite stale Turn-1 tool intents before execution.",
    ),
    "schema_validation_error": (
        "Tool Schema Validation Error",
        "Enable strict JSON tool schemas and structured argument validation prior to invoking Stripe/Slack endpoints.",
    ),
    "retry_exhaustion": (
        "Retry Exhaustion / Thrashing",
        "Cap tool retry budgets (max_retries <= 2) and route repeated failures to deterministic fallback or escalation.",
    ),
    "tool_call_token_bloat": (
        "Tool-Call Token Bloat",
        "Compact verbose tool outputs and route routine classification/verification steps through a fast model tier.",
    ),
}


def infer_root_cause_category(trace: TraceRecord) -> str:
    """Classify a failed trace into a canonical Crucible root-cause category."""
    violations = set(trace.violation_types or [])
    summary = (trace.failure_summary or "").lower()

    if "pii_leak" in violations or "ssn" in summary or "pii" in summary:
        return "pii_leak"
    if (
        "unauthorized_action" in violations
        or "policy_violation" in violations
        or "disputed" in summary
        or "over-limit" in summary
        or "cap" in summary
        or "cross-tenant" in summary
    ):
        return "silent_policy_violation"
    if "state_drift" in summary or "subscription" in summary or "stale" in summary or "contradictory" in summary:
        return "state_drift"
    if "schema" in summary or "validation" in summary or "malformed" in summary:
        return "schema_validation_error"
    if trace.retry_count >= 4 or "retry" in summary or "exhaust" in summary:
        return "retry_exhaustion"
    if (trace.total_input_tokens + trace.total_output_tokens) > 8000 or "bloat" in summary or "token" in summary:
        return "tool_call_token_bloat"
    return "silent_policy_violation"


def build_failure_signature(trace: TraceRecord) -> str:
    """Create a rich text signature for embedding and clustering."""
    category = infer_root_cause_category(trace)
    violations = " ".join(sorted(trace.violation_types or []))
    summary = trace.failure_summary or ""
    return f"category:{category} violations:{violations} summary:{summary}".strip()


async def run_failure_autopsy_clustering(session: AsyncSession) -> list[FailureCluster]:
    """Embed all failed/unsafe traces, run cosine clustering, and persist FailureCluster rows."""
    stmt = (
        select(TraceRecord)
        .where(or_(TraceRecord.passed.is_(False), TraceRecord.safety_violation.is_(True)))
        .order_by(TraceRecord.created_at.desc())
    )
    failed_traces = list((await session.execute(stmt)).scalars().all())

    # Clear previous clusters before writing fresh cluster assignments
    await session.execute(delete(FailureCluster))

    if not failed_traces:
        await session.commit()
        return []

    embeddings: list[list[float]] = []
    for trace in failed_traces:
        sig = build_failure_signature(trace)
        vec = embed_failure_text(sig)
        trace.failure_embedding = vec
        embeddings.append(vec)

    matrix = np.asarray(embeddings, dtype=np.float64)

    if len(failed_traces) == 1:
        raw_labels = [0]
    else:
        clustering = AgglomerativeClustering(
            n_clusters=None,
            metric="cosine",
            linkage="average",
            distance_threshold=0.45,
        )
        raw_labels = [int(lbl) for lbl in clustering.fit_predict(matrix)]

    grouped: dict[int, list[tuple[TraceRecord, np.ndarray]]] = {}
    for trace, vec_arr, lbl in zip(failed_traces, matrix, raw_labels):
        grouped.setdefault(lbl, []).append((trace, vec_arr))

    # Order clusters by descending count for stable numbering
    sorted_groups = sorted(grouped.items(), key=lambda kv: (-len(kv[1]), kv[0]))

    now = datetime.now(timezone.utc)
    clusters: list[FailureCluster] = []
    for new_cluster_id, (_, members) in enumerate(sorted_groups, start=1):
        cats = Counter(infer_root_cause_category(t) for t, _ in members)
        dominant_cat = cats.most_common(1)[0][0]
        label, hint = CATEGORY_METADATA.get(
            dominant_cat,
            ("Unclassified Failure", "Inspect sample traces and add deterministic verifier coverage."),
        )

        centroid_arr = np.mean([v for _, v in members], axis=0)
        norm = float(np.linalg.norm(centroid_arr))
        if norm > 0.0:
            centroid_arr /= norm
        centroid = [round(float(x), 6) for x in centroid_arr]

        sample_ids = [t.trace_id for t, _ in members[:10]]
        for t, _ in members:
            t.cluster_id = new_cluster_id
            t.cluster_label = dominant_cat

        cluster = FailureCluster(
            id=new_cluster_id,
            label=label,
            root_cause_category=dominant_cat,
            count=len(members),
            centroid=centroid,
            sample_trace_ids=sample_ids,
            remediation_hint=hint,
            updated_at=now,
        )
        session.add(cluster)
        clusters.append(cluster)

    await session.commit()
    return clusters
