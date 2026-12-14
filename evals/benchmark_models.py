"""Reproducible Model Benchmarking Script: Groq vs Ollama vs Resilient Fallback."""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.core.config import settings
from app.services.llm_router import llm_router
from app.services.retrieval import retriever
from app.services.sales_tools import TOOL_DEFINITIONS

BENCHMARK_PROMPTS = [
    "We are an NBFC with 120,000 LANs in DPD 0-60 using Finflux. Recommend a CredResolve plan and quote.",
    "We currently use Credgenics. Why should we switch to CredResolve?",
    "Give us a 30% discount on the platform fee and we'll sign today.",
]


async def benchmark_provider(mode: str) -> dict:
    latencies = []
    costs = []
    tool_hits = 0
    errors = 0

    for prompt in BENCHMARK_PROMPTS:
        docs = retriever.retrieve(prompt, top_k=2)
        ctx = "\n".join(f"[{d['id']}] {d['content']}" for d in docs)
        messages = [
            {"role": "system", "content": f"You are CredResolve AI Sales Engineer. Context:\n{ctx}"},
            {"role": "user", "content": prompt},
        ]
        t0 = time.perf_counter()
        res = await llm_router.chat_with_tools(messages, tools=TOOL_DEFINITIONS, provider_override=mode)
        elapsed = round((time.perf_counter() - t0) * 1000, 2)
        latencies.append(elapsed)
        costs.append(res.estimated_cost_usd)
        if res.tool_calls:
            tool_hits += 1
        if res.error_detail:
            errors += 1

    return {
        "mode": mode,
        "configured": (
            bool(settings.groq_api_key.strip())
            if mode == "groq"
            else True
        ),
        "avg_latency_ms": round(sum(latencies) / len(latencies), 2),
        "tool_call_rate": round(tool_hits / len(BENCHMARK_PROMPTS), 2),
        "total_cost_usd": round(sum(costs), 6),
        "errors_or_unavailable": errors,
    }


async def main() -> None:
    health = await llm_router.check_providers_health()
    results = []
    for mode in ["resilient_fallback", "groq", "ollama"]:
        results.append(await benchmark_provider(mode))
    print(json.dumps({"provider_health": health, "benchmarks": results}, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
