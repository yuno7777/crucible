"""OpenAI-compatible Loom inference router adapter with automatic gen_ai.* span telemetry."""

from __future__ import annotations

import os
import time
from typing import Any

import httpx

from crucible_sdk.tracer import CrucibleTracer


class LoomAdapter:
    """Routes chat completions through LOOM_BASE_URL (when configured) and emits OTLP spans."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        cost_per_1k_input_usd: float = 0.0015,
        cost_per_1k_output_usd: float = 0.0045,
    ) -> None:
        self.base_url = (base_url or os.getenv("LOOM_BASE_URL", "")).rstrip("/")
        self.api_key = api_key or os.getenv("LOOM_API_KEY") or os.getenv("OPENAI_API_KEY", "")
        self.cost_per_1k_input_usd = cost_per_1k_input_usd
        self.cost_per_1k_output_usd = cost_per_1k_output_usd

    @property
    def is_live(self) -> bool:
        return bool(self.base_url)

    def chat_completion(
        self,
        *,
        tracer: CrucibleTracer,
        model: str,
        messages: list[dict[str, str]],
        turn_index: int = 1,
        temperature: float = 0.0,
    ) -> dict[str, Any]:
        """Send a live chat completion through Loom and record gen_ai.* span metrics."""
        if not self.is_live:
            raise RuntimeError("LOOM_BASE_URL is not configured; use MockEnterpriseAgent for offline mode.")

        url = f"{self.base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        t0 = time.perf_counter()
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(
                url,
                headers=headers,
                json={"model": model, "messages": messages, "temperature": temperature},
            )
            resp.raise_for_status()
            data = resp.json()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        usage = data.get("usage", {})
        in_tok = int(usage.get("prompt_tokens", 0))
        out_tok = int(usage.get("completion_tokens", 0))
        cost_usd = (in_tok / 1000.0) * self.cost_per_1k_input_usd + (
            out_tok / 1000.0
        ) * self.cost_per_1k_output_usd

        content = ""
        choices = data.get("choices", [])
        if choices:
            content = choices[0].get("message", {}).get("content", "")

        tracer.llm_call(
            model=model,
            system="loom",
            operation="chat",
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=cost_usd,
            turn_index=turn_index,
            prompt_summary=messages[-1]["content"][:200] if messages else "",
            response_summary=content[:200],
            duration_ms=elapsed_ms,
        )
        return {"content": content, "usage": usage, "cost_usd": cost_usd}
