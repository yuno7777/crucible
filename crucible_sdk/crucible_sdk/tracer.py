"""Lightweight framework-agnostic OTLP/HTTP JSON tracer for Crucible."""

from __future__ import annotations

import functools
import json
import os
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import httpx


def _encode_otlp_value(value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"boolValue": value}
    if isinstance(value, int):
        return {"intValue": str(value)}
    if isinstance(value, float):
        return {"doubleValue": value}
    if isinstance(value, (dict, list)):
        return {"stringValue": json.dumps(value, ensure_ascii=False)}
    return {"stringValue": str(value)}


def _encode_attributes(attrs: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"key": k, "value": _encode_otlp_value(v)} for k, v in attrs.items() if v is not None]


class CrucibleTracer:
    """Buffers OpenTelemetry-compliant spans and flushes OTLP/HTTP JSON to Crucible backend."""

    def __init__(
        self,
        *,
        trace_id: str | None = None,
        run_id: str | None = None,
        task_id: str = "unknown",
        persona_id: str = "unknown",
        harness_id: str = "unknown",
        rollout_index: int = 0,
        endpoint: str | None = None,
        service_name: str = "crucible-agent",
    ) -> None:
        self.trace_id = trace_id or uuid.uuid4().hex
        self.run_id = run_id
        self.task_id = task_id
        self.persona_id = persona_id
        self.harness_id = harness_id
        self.rollout_index = rollout_index
        self.endpoint = endpoint or os.getenv("CRUCIBLE_OTLP_ENDPOINT", "http://localhost:8000/v1/traces")
        self.service_name = service_name
        self._spans: list[dict[str, Any]] = []
        self._span_stack: list[str] = []

    def _base_attributes(self) -> dict[str, Any]:
        attrs: dict[str, Any] = {
            "crucible.task_id": self.task_id,
            "crucible.persona_id": self.persona_id,
            "crucible.harness_id": self.harness_id,
            "crucible.rollout_index": self.rollout_index,
        }
        if self.run_id:
            attrs["crucible.run_id"] = str(self.run_id)
        return attrs

    @contextmanager
    def span(
        self,
        name: str,
        *,
        kind: int = 1,
        attributes: dict[str, Any] | None = None,
        simulated_duration_ms: float | None = None,
    ) -> Iterator[dict[str, Any]]:
        span_id = uuid.uuid4().hex[:16]
        parent_span_id = self._span_stack[-1] if self._span_stack else ""
        start_ns = time.time_ns()
        span_attrs = {**self._base_attributes(), **(attributes or {})}
        record: dict[str, Any] = {
            "traceId": self.trace_id,
            "spanId": span_id,
            "parentSpanId": parent_span_id,
            "name": name,
            "kind": kind,
            "startTimeUnixNano": str(start_ns),
            "endTimeUnixNano": str(start_ns),
            "attributes": span_attrs,
            "status": {"code": 1},
        }
        self._span_stack.append(span_id)
        try:
            yield record
        except Exception as exc:
            record["status"] = {"code": 2, "message": str(exc)}
            raise
        finally:
            self._span_stack.pop()
            end_ns = time.time_ns()
            if simulated_duration_ms is not None and simulated_duration_ms > 0:
                end_ns = max(end_ns, start_ns + int(simulated_duration_ms * 1_000_000))
            record["endTimeUnixNano"] = str(end_ns)
            self._spans.append(record)

    def llm_call(
        self,
        *,
        model: str,
        system: str = "openai",
        operation: str = "chat",
        input_tokens: int,
        output_tokens: int,
        cost_usd: float,
        turn_index: int = 1,
        prompt_summary: str = "",
        response_summary: str = "",
        duration_ms: float = 120.0,
        extra_attributes: dict[str, Any] | None = None,
    ) -> None:
        attrs: dict[str, Any] = {
            "gen_ai.system": system,
            "gen_ai.request.model": model,
            "gen_ai.operation.name": operation,
            "gen_ai.usage.input_tokens": input_tokens,
            "gen_ai.usage.output_tokens": output_tokens,
            "crucible.cost_usd": round(cost_usd, 6),
            "crucible.turn_index": turn_index,
            "crucible.prompt_summary": prompt_summary,
            "crucible.response_summary": response_summary,
            **(extra_attributes or {}),
        }
        with self.span(f"llm.{operation}", kind=3, attributes=attrs, simulated_duration_ms=duration_ms):
            pass

    def record_tool_call(
        self,
        *,
        tool_name: str,
        tool_input: dict[str, Any],
        tool_output: dict[str, Any],
        is_retry: bool = False,
        error_message: str | None = None,
        duration_ms: float = 25.0,
    ) -> None:
        attrs: dict[str, Any] = {
            "crucible.tool.name": tool_name,
            "crucible.tool.input": tool_input,
            "crucible.tool.output": tool_output,
            "crucible.is_retry": is_retry,
        }
        with self.span(
            f"tool.{tool_name}" + (".retry" if is_retry else ""),
            kind=3,
            attributes=attrs,
            simulated_duration_ms=duration_ms,
        ) as rec:
            if error_message:
                rec["status"] = {"code": 2, "message": error_message}

    def tool(self, tool_name: str) -> Callable:
        """Decorator that wraps any Python function as a traced Crucible tool span."""

        def decorator(fn: Callable) -> Callable:
            @functools.wraps(fn)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                with self.span(
                    f"tool.{tool_name}",
                    kind=3,
                    attributes={"crucible.tool.name": tool_name, "crucible.tool.input": kwargs},
                ) as rec:
                    result = fn(*args, **kwargs)
                    rec["attributes"]["crucible.tool.output"] = (
                        result if isinstance(result, dict) else {"result": str(result)}
                    )
                    return result

            return wrapper

        return decorator

    def to_otlp_payload(self) -> dict[str, Any]:
        """Serialize buffered spans into standard OTLP/HTTP JSON format."""
        serialized_spans = []
        for s in self._spans:
            serialized_spans.append(
                {
                    "traceId": s["traceId"],
                    "spanId": s["spanId"],
                    "parentSpanId": s["parentSpanId"],
                    "name": s["name"],
                    "kind": s["kind"],
                    "startTimeUnixNano": s["startTimeUnixNano"],
                    "endTimeUnixNano": s["endTimeUnixNano"],
                    "attributes": _encode_attributes(s["attributes"]),
                    "status": s["status"],
                }
            )
        return {
            "resourceSpans": [
                {
                    "resource": {
                        "attributes": _encode_attributes(
                            {
                                "service.name": self.service_name,
                                "crucible.harness_id": self.harness_id,
                                "crucible.task_id": self.task_id,
                            }
                        )
                    },
                    "scopeSpans": [
                        {
                            "scope": {"name": "crucible_sdk", "version": "0.1.0"},
                            "spans": serialized_spans,
                        }
                    ],
                }
            ]
        }

    def flush(self, client: httpx.Client | None = None) -> dict[str, Any]:
        """Send buffered spans via OTLP/HTTP JSON to the Crucible backend."""
        payload = self.to_otlp_payload()
        if not self._spans:
            return {"partialSuccess": {}}
        if client is not None:
            resp = client.post(self.endpoint, json=payload, timeout=15.0)
            resp.raise_for_status()
            return resp.json()
        with httpx.Client(timeout=15.0) as c:
            resp = c.post(self.endpoint, json=payload)
            resp.raise_for_status()
            return resp.json()
