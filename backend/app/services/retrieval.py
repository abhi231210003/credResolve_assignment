"""Hybrid BM25 + Tag-Weighted Local Knowledge Retrieval (with optional Ollama dense embeddings)."""

import math
import re
import time
from collections import Counter
from typing import Any

import httpx

from app.core.config import settings
from app.data.knowledge_base import KNOWLEDGE_DOCUMENTS

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


class KnowledgeRetriever:
    """Fast, grounded BM25 + tag retriever over CredResolve product, pricing, compliance, and battlecard docs."""

    def __init__(self, docs: list[dict[str, Any]] | None = None) -> None:
        self.docs = docs or KNOWLEDGE_DOCUMENTS
        self.doc_tokens: list[list[str]] = []
        self.doc_freqs: list[Counter[str]] = []
        self.idf: dict[str, float] = {}
        self.avgdl: float = 1.0
        self._dense_cache: dict[str, list[float]] = {}
        self._ollama_backoff_until: float = 0.0
        self._build_index()

    def _build_index(self) -> None:
        df: Counter[str] = Counter()
        total_len = 0
        for doc in self.docs:
            text = f"{doc['title']} {' '.join(doc['tags'])} {doc['category']} {doc['content']}"
            tokens = _tokenize(text)
            self.doc_tokens.append(tokens)
            counts = Counter(tokens)
            self.doc_freqs.append(counts)
            total_len += len(tokens)
            for term in counts:
                df[term] += 1

        n_docs = max(len(self.docs), 1)
        self.avgdl = total_len / n_docs if total_len else 1.0
        for term, freq in df.items():
            self.idf[term] = math.log(1 + (n_docs - freq + 0.5) / (freq + 0.5))

    def _bm25_score(self, query_tokens: list[str], idx: int, k1: float = 1.5, b: float = 0.75) -> float:
        doc_len = len(self.doc_tokens[idx]) or 1
        freqs = self.doc_freqs[idx]
        score = 0.0
        for term in query_tokens:
            if term not in freqs:
                continue
            tf = freqs[term]
            idf = self.idf.get(term, 0.0)
            denom = tf + k1 * (1 - b + b * (doc_len / self.avgdl))
            score += idf * ((tf * (k1 + 1)) / denom)

        # Tag boost for high-precision domain entities (e.g. aayudh, credgenics, discount, rbi)
        tags = set(self.docs[idx]["tags"])
        for term in query_tokens:
            if term in tags:
                score += 1.4
        return score

    async def _try_ollama_embedding(self, text: str) -> list[float] | None:
        now_mono = time.monotonic()
        if now_mono < self._ollama_backoff_until:
            return None
        try:
            timeout = httpx.Timeout(1.5, connect=0.4)
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(
                    f"{settings.ollama_base_url}/api/embeddings",
                    json={"model": settings.ollama_embed_model, "prompt": text},
                )
                if resp.status_code == 200:
                    emb = resp.json().get("embedding")
                    if isinstance(emb, list) and emb:
                        return emb
        except Exception:
            self._ollama_backoff_until = now_mono + 30.0
            return None
        self._ollama_backoff_until = now_mono + 30.0
        return None

    @staticmethod
    def _cosine(a: list[float], b: list[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)

    def retrieve(self, query: str, top_k: int = 3, category: str | None = None) -> list[dict[str, Any]]:
        query_tokens = _tokenize(query)
        scored: list[tuple[float, dict[str, Any]]] = []
        for idx, doc in enumerate(self.docs):
            if category and doc["category"] != category:
                continue
            s = self._bm25_score(query_tokens, idx)
            if s > 0:
                scored.append((s, doc))

        scored.sort(key=lambda x: x[0], reverse=True)
        if not scored:
            # Always return platform overview + pricing as safe baseline context
            fallback = [d for d in self.docs if d["id"] in {"prod_overview", "pricing_tiers"}][:top_k]
            return [{"score": 0.25, **d} for d in fallback]

        max_s = scored[0][0] or 1.0
        return [
            {
                "id": doc["id"],
                "category": doc["category"],
                "title": doc["title"],
                "content": doc["content"],
                "score": round(min(score / max_s, 1.0), 3),
            }
            for score, doc in scored[:top_k]
        ]

    async def retrieve_hybrid(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        bm25_results = self.retrieve(query, top_k=len(self.docs))
        q_emb = await self._try_ollama_embedding(query)
        if not q_emb:
            return bm25_results[:top_k]

        reranked: list[tuple[float, dict[str, Any]]] = []
        for item in bm25_results:
            doc_id = item["id"]
            if doc_id not in self._dense_cache:
                d_emb = await self._try_ollama_embedding(f"{item['title']}\n{item['content']}")
                if d_emb:
                    self._dense_cache[doc_id] = d_emb
            d_emb = self._dense_cache.get(doc_id)
            dense_score = self._cosine(q_emb, d_emb) if d_emb else 0.0
            blended = 0.65 * item["score"] + 0.35 * max(dense_score, 0.0)
            reranked.append((blended, {**item, "score": round(blended, 3)}))

        reranked.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in reranked[:top_k]]


retriever = KnowledgeRetriever()
