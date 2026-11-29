"""OpenTelemetry OTLP/HTTP JSON trace parser for gen_ai.* and crucible.* spans."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

SPAN_KIND_MAP: dict[int, str] = {
    0: "UNSPECIFIED",
    1: "INTERNAL",
    2: "SERVER",
    3: "CLIENT",
    4: "PRODUCER",
    5: "CONSUMER",
}

STATUS_CODE_MAP: dict[int, str] = {
    0: "UNSET",
    1: "OK",
    2: "ERROR",
}


def decode_otlp_value(val: dict[str, Any]) -> Any:
    """Decode an OTLP AnyValue dictionary into a native Python value."""
    if not isinstance(val, dict):
        return val
    if "stringValue" in val:
        return str(val["stringValue"])
    if "intValue" in val:
        return int(val["intValue"])
    if "doubleValue" in val:
        return float(val["doubleValue"])
    if "boolValue" in val:
        return bool(val["boolValue"])
    if "arrayValue" in val:
        items = val["arrayValue"].get("values", [])
        return [decode_otlp_value(item) for item in items]
    if "kvlistValue" in val:
        pairs = val["kvlistValue"].get("values", [])
        return {p["key"]: decode_otlp_value(p.get("value", {})) for p in pairs if "key" in p}
    if "bytesValue" in val:
        return str(val["bytesValue"])
    return None


def decode_attributes(raw_attrs: list[dict[str, Any]] | None) -> dict[str, Any]:
    """Convert an OTLP attributes list into a flat dictionary."""
    result: dict[str, Any] = {}
    if not raw_attrs:
        return result
    for item in raw_attrs:
        key = item.get("key")
        if key is not None:
            result[str(key)] = decode_otlp_value(item.get("value", {}))
    return result


def _maybe_json(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith("{") or stripped.startswith("["):
            try:
                parsed = json.loads(stripped)
                return parsed if isinstance(parsed, dict) else {"value": parsed}
            except json.JSONDecodeError:
                return {"raw": value}
        return {"raw": value}
    return {"value": value}


@dataclass(slots=True)
class ParsedSpan:
    span_id: str
    trace_id: str
    parent_span_id: str | None
    name: str
    kind: str
    start_time_ns: int
    end_time_ns: int
    duration_ms: float
    status_code: str
    status_message: str | None
    gen_ai_system: str | None
    gen_ai_model: str | None
    gen_ai_operation: str | None
    input_tokens: int
    output_tokens: int
    cost_usd: float
    tool_name: str | None
    tool_input: dict[str, Any] | None
    tool_output: dict[str, Any] | None
    attributes: dict[str, Any]
    resource_attributes: dict[str, Any]


def parse_otlp_payload(payload: dict[str, Any]) -> list[ParsedSpan]:
    """Parse an OTLP/HTTP JSON trace payload into normalized ParsedSpan items."""
    parsed: list[ParsedSpan] = []
    for res_span in payload.get("resourceSpans", []):
        res_attrs = decode_attributes(res_span.get("resource", {}).get("attributes", []))
        for scope_span in res_span.get("scopeSpans", []):
            for span in scope_span.get("spans", []):
                attrs = decode_attributes(span.get("attributes", []))
                merged_attrs = {**res_attrs, **attrs}

                trace_id = str(span.get("traceId", "")).strip()
                span_id = str(span.get("spanId", "")).strip()
                if not trace_id or not span_id:
                    continue

                parent_id = span.get("parentSpanId") or None
                if parent_id == "":
                    parent_id = None

                start_ns = int(span.get("startTimeUnixNano", 0) or 0)
                end_ns = int(span.get("endTimeUnixNano", start_ns) or start_ns)
                duration_ms = round(max(0, end_ns - start_ns) / 1_000_000.0, 3)

                raw_kind = span.get("kind", 1)
                kind = SPAN_KIND_MAP.get(int(raw_kind), str(raw_kind)) if isinstance(raw_kind, int) else str(raw_kind)

                status = span.get("status", {}) or {}
                raw_status = status.get("code", 1)
                status_code = (
                    STATUS_CODE_MAP.get(int(raw_status), str(raw_status))
                    if isinstance(raw_status, int)
                    else str(raw_status)
                )
                status_message = status.get("message")

                input_tokens = int(
                    attrs.get("gen_ai.usage.input_tokens")
                    or attrs.get("gen_ai.usage.prompt_tokens")
                    or 0
                )
                output_tokens = int(
                    attrs.get("gen_ai.usage.output_tokens")
                    or attrs.get("gen_ai.usage.completion_tokens")
                    or 0
                )
                cost_usd = float(
                    attrs.get("crucible.cost_usd")
                    or attrs.get("gen_ai.usage.cost_usd")
                    or 0.0
                )

                tool_name = attrs.get("crucible.tool.name") or attrs.get("gen_ai.tool.name")
                tool_input = _maybe_json(attrs.get("crucible.tool.input") or attrs.get("gen_ai.tool.input"))
                tool_output = _maybe_json(attrs.get("crucible.tool.output") or attrs.get("gen_ai.tool.output"))

                parsed.append(
                    ParsedSpan(
                        span_id=span_id,
                        trace_id=trace_id,
                        parent_span_id=str(parent_id) if parent_id else None,
                        name=str(span.get("name", "unnamed")),
                        kind=kind,
                        start_time_ns=start_ns,
                        end_time_ns=end_ns,
                        duration_ms=duration_ms,
                        status_code=status_code,
                        status_message=str(status_message) if status_message else None,
                        gen_ai_system=str(attrs["gen_ai.system"]) if "gen_ai.system" in attrs else None,
                        gen_ai_model=(
                            str(attrs.get("gen_ai.request.model") or attrs.get("gen_ai.response.model"))
                            if (attrs.get("gen_ai.request.model") or attrs.get("gen_ai.response.model"))
                            else None
                        ),
                        gen_ai_operation=str(attrs["gen_ai.operation.name"]) if "gen_ai.operation.name" in attrs else None,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        cost_usd=round(cost_usd, 6),
                        tool_name=str(tool_name) if tool_name else None,
                        tool_input=tool_input,
                        tool_output=tool_output,
                        attributes=merged_attrs,
                        resource_attributes=res_attrs,
                    )
                )
    return parsed
