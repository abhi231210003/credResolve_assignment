"""Multi-provider AI Model Router: Groq (cloud fast) + Ollama (local open-source) + Circuit-Breaker Fallback."""

import json
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.core.config import settings

# Estimated USD cost per 1M tokens (input, output)
MODEL_COSTS_PER_1M: dict[str, tuple[float, float]] = {
    "llama-3.3-70b-versatile": (0.59, 0.79),
    "llama-3.1-8b-instant": (0.05, 0.08),
    "llama3.1:8b": (0.0, 0.0),  # Local Ollama (compute amortized ~$0.0001/req)
    "qwen2.5:3b": (0.0, 0.0),
    "resilient_fallback_v1": (0.0, 0.0),
}


@dataclass
class LLMResult:
    content: str | None
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    provider_used: str = "resilient_fallback"
    model_used: str = "resilient_fallback_v1"
    latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0
    fallback_triggered: bool = False
    error_detail: str | None = None


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    in_rate, out_rate = MODEL_COSTS_PER_1M.get(model, (0.0, 0.0))
    return round((input_tokens * in_rate + output_tokens * out_rate) / 1_000_000, 6)


class LLMRouter:
    """Routes chat + tool-calling requests across Groq, Ollama, and deterministic resilient fallback."""

    def __init__(self) -> None:
        self._groq_consecutive_failures = 0
        self._ollama_consecutive_failures = 0
        self._ollama_backoff_until: float = 0.0

    async def check_providers_health(self) -> dict[str, Any]:
        groq_configured = bool(settings.groq_api_key.strip())
        ollama_reachable = False
        ollama_models: list[str] = []
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                r = await client.get(f"{settings.ollama_base_url}/api/tags")
                if r.status_code == 200:
                    ollama_reachable = True
                    ollama_models = [m.get("name", "") for m in r.json().get("models", [])]
        except Exception:
            ollama_reachable = False

        return {
            "configured_mode": settings.ai_provider_mode,
            "groq": {
                "configured": groq_configured,
                "reasoning_model": settings.groq_reasoning_model,
                "fast_model": settings.groq_fast_model,
                "consecutive_failures": self._groq_consecutive_failures,
            },
            "ollama": {
                "base_url": settings.ollama_base_url,
                "reachable": ollama_reachable,
                "installed_models": ollama_models,
                "reasoning_model": settings.ollama_reasoning_model,
                "fast_model": settings.ollama_fast_model,
            },
        }

    async def _call_groq(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None,
        model: str,
        temperature: float = 0.25,
    ) -> LLMResult:
        if not settings.groq_api_key.strip():
            raise RuntimeError("GROQ_API_KEY not configured")

        t0 = time.perf_counter()
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 700,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        async with httpx.AsyncClient(timeout=settings.ai_request_timeout_seconds) as client:
            resp = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.groq_api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            if resp.status_code >= 400:
                raise RuntimeError(f"Groq HTTP {resp.status_code}: {resp.text[:240]}")
            data = resp.json()

        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        choice = data["choices"][0]["message"]
        usage = data.get("usage", {})
        in_tok = int(usage.get("prompt_tokens", 0))
        out_tok = int(usage.get("completion_tokens", 0))

        parsed_calls: list[dict[str, Any]] = []
        for tc in choice.get("tool_calls") or []:
            fn = tc.get("function", {})
            raw_args = fn.get("arguments", "{}")
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            except json.JSONDecodeError:
                args = {}
            parsed_calls.append({"id": tc.get("id", ""), "name": fn.get("name", ""), "arguments": args})

        self._groq_consecutive_failures = 0
        return LLMResult(
            content=choice.get("content"),
            tool_calls=parsed_calls,
            provider_used="groq",
            model_used=model,
            latency_ms=latency_ms,
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated_cost_usd=estimate_cost_usd(model, in_tok, out_tok),
        )

    async def _call_ollama(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None,
        model: str,
        temperature: float = 0.25,
    ) -> LLMResult:
        t0 = time.perf_counter()
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if tools:
            payload["tools"] = tools

        timeout = httpx.Timeout(settings.ai_request_timeout_seconds, connect=0.6)
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                f"{settings.ollama_base_url}/api/chat",
                json=payload,
            )
            if resp.status_code >= 400:
                raise RuntimeError(f"Ollama HTTP {resp.status_code}: {resp.text[:240]}")
            data = resp.json()

        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        msg = data.get("message", {})
        in_tok = int(data.get("prompt_eval_count", 0))
        out_tok = int(data.get("eval_count", 0))

        parsed_calls: list[dict[str, Any]] = []
        for idx, tc in enumerate(msg.get("tool_calls") or []):
            fn = tc.get("function", {})
            raw_args = fn.get("arguments", {})
            args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            parsed_calls.append({"id": f"ollama_tc_{idx}", "name": fn.get("name", ""), "arguments": args})

        self._ollama_consecutive_failures = 0
        return LLMResult(
            content=msg.get("content"),
            tool_calls=parsed_calls,
            provider_used="ollama",
            model_used=model,
            latency_ms=latency_ms,
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated_cost_usd=estimate_cost_usd(model, in_tok, out_tok),
        )

    async def chat_with_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        provider_override: str = "auto",
        use_fast_model: bool = False,
    ) -> LLMResult:
        """Attempt configured provider chain; cleanly indicate error so caller can engage resilient fallback."""
        mode = provider_override if provider_override != "auto" else settings.ai_provider_mode

        if mode == "simulate_failure":
            return LLMResult(
                content=None,
                provider_used="resilient_fallback",
                model_used="resilient_fallback_v1",
                fallback_triggered=True,
                error_detail="Simulated external LLM API outage (503 Service Unavailable)",
            )

        if mode == "resilient_fallback":
            return LLMResult(
                content=None,
                provider_used="resilient_fallback",
                model_used="resilient_fallback_v1",
                fallback_triggered=False,
            )

        errors: list[str] = []

        if mode in {"auto", "groq"} and settings.groq_api_key.strip():
            model = settings.groq_fast_model if use_fast_model else settings.groq_reasoning_model
            try:
                return await self._call_groq(messages, tools, model=model)
            except Exception as exc:
                self._groq_consecutive_failures += 1
                errors.append(f"groq: {exc}")
                if mode == "groq":
                    return LLMResult(
                        content=None,
                        provider_used="resilient_fallback",
                        model_used="resilient_fallback_v1",
                        fallback_triggered=True,
                        error_detail="; ".join(errors),
                    )

        if mode in {"auto", "ollama"}:
            now_mono = time.monotonic()
            if mode == "ollama" or now_mono >= self._ollama_backoff_until:
                model = settings.ollama_fast_model if use_fast_model else settings.ollama_reasoning_model
                try:
                    return await self._call_ollama(messages, tools, model=model)
                except Exception as exc:
                    self._ollama_consecutive_failures += 1
                    self._ollama_backoff_until = now_mono + 30.0
                    errors.append(f"ollama: {exc}")

        return LLMResult(
            content=None,
            provider_used="resilient_fallback",
            model_used="resilient_fallback_v1",
            fallback_triggered=bool(errors),
            error_detail="; ".join(errors) if errors else "No external LLM configured; running local resilient engine",
        )


llm_router = LLMRouter()
