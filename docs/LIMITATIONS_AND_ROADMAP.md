# Known Limitations & Improvement Opportunities

## Current Known Limitations
1. **Omnichannel Delivery Simulation:** WhatsApp, Email, and Voice Callback follow-ups are orchestrated, logged, and persisted in SQLite/Postgres with channel-specific formatting, rather than connected to live paid Twilio/SendGrid/Meta WhatsApp Business webhooks (intentional per synthetic-data safety guidelines).
2. **Retrieval Corpus Scale:** The current knowledge base uses 12 curated domain documents indexed via in-memory BM25 + tag boosting (with optional Ollama `nomic-embed-text` dense reranking). Scaling to 1,000+ PDFs/RBI circulars will benefit from `pgvector` or Qdrant persistence.
3. **Deterministic Fallback vs Nuanced Paraphrasing:** When no external LLM key (`GROQ_API_KEY`) or local Ollama daemon is active, the resilient fallback engine guarantees 100% policy/catalog accuracy and tool execution, though conversational phrasing is more structured than Groq Llama-3.3-70B.
4. **Authentication & Multi-Tenant RBAC:** Designed as a single-tenant FDE showcase; production multi-team rollout requires JWT/SSO auth and per-AE territory routing.

## Improvement Roadmap
1. **Live Telephony & Voice AI Integration:** Connect `voice_callback` channel to Deepgram Nova-2 (STT) + Cartesia/ElevenLabs (TTS) for real-time Indian English/Hindi voice sales calls.
2. **CRM Two-Way Sync:** Push `DEMO_BOOKED`, `PILOT_REQUESTED`, and `ESCALATED` briefs directly to HubSpot / Salesforce Deals via webhooks.
3. **Calibrated Conversion Prediction Model:** Train a gradient-boosted propensity model (XGBoost/LightGBM) on historical lender funnel outcomes to weight `qualification_score` dynamically.
4. **Automated Prompt & RAG Regression CI:** Run `evals/run_evals.py` on every GitHub PR to block prompt changes that degrade grounding below 0.95 or introduce policy leaks.
