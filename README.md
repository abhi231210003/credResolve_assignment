# CredResolve End-to-End AI Sales Agent & Revenue Intelligence OS

An end-to-end AI-powered B2B Sales Agent built for **CredResolve** (AI-native Debt Resolution & Credit Collections OS for Banks, NBFCs, Fintech Lenders, and ARCs).

## Key Capabilities
- **End-to-End AI Sales Agent (`Maya`)**: Non-scripted tool-calling sales engineer supporting **Groq** (`llama-3.3-70b-versatile`), local **Ollama** (`llama3.1:8b` / `qwen2.5:3b` + `nomic-embed-text`), and a deterministic **Grounded Fallback Engine** with automatic circuit-breaker recovery.
- **Grounded Hybrid RAG + Commercial Guardrails**: BM25 + tag-boosted (+ optional Ollama dense embeddings) retrieval across CredResolve modules (**Aayudh**, **Aastra**, **Chakra**, **Field & Digital Legal Suite**), INR pricing tiers, RBI compliance, and competitor battlecards (**Credgenics**, **Spocto**, In-house Call Centers). Enforces the 10% AI discount cap and routes unauthorized concessions to Human AEs.
- **Autonomous Follow-Up Orchestrator**: APScheduler + on-demand cadence engine deciding next outreach time, channel rotation (`WhatsApp` → `Email` → `Voice Callback`), context carryover, auto `CLOSED_LOST` after 3 touches, human escalation, and strict DND/opt-out suppression.
- **Automated BI & Daily Management Reports**: Real-time funnel conversion metrics, product demand, competitor pressure, objection/lost-sale analysis, AI latency/cost telemetry, Review Queue, and automated daily management briefings exportable as Markdown.
- **7-Scenario Evaluation & Benchmarking Suite**: Automated verification across all mandatory edge cases.

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLite + APScheduler)
```bash
cd backend
.venv\Scripts\activate  # or: python -m venv .venv && .venv\Scripts\pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
*(Optional: copy `.env.example` to `.env` and set `GROQ_API_KEY` or run `ollama serve` locally. Without external keys, the Grounded Fallback Engine runs automatically.)*

### 2. Frontend (Next.js 15 + TypeScript + Tailwind)
```bash
cd frontend
npm install
npm run dev
```
Open **http://localhost:3000** in your browser.

### 3. Docker Compose (Production / Deployment)
```bash
docker compose up --build
```

## Verification, Tests & Benchmarks
```bash
# End-to-end pytest suite (covers API, all 7 mandatory scenarios, follow-ups, reporting, evals)
backend\.venv\Scripts\pytest.exe backend\tests\test_sales_agent.py -v

# Run 7-scenario CLI eval suite
backend\.venv\Scripts\python.exe evals\run_evals.py

# Run model benchmark comparison (Groq vs Ollama vs Resilient Fallback)
backend\.venv\Scripts\python.exe evals\benchmark_models.py
```

## Documentation Deliverables
- [Business Problem & Solution](docs/BUSINESS_PROBLEM_AND_SOLUTION.md)
- [System Architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Model Selection & Benchmarks](docs/MODEL_SELECTION_AND_BENCHMARKS.md)
- [AI Evaluation Framework & Results](docs/AI_EVALUATION_FRAMEWORK.md)
- [Sample Automated Daily Management Report](docs/SAMPLE_DAILY_MANAGEMENT_REPORT.md)
- [Estimated Unit Economics](docs/UNIT_ECONOMICS.md)
- [Known Limitations & Roadmap](docs/LIMITATIONS_AND_ROADMAP.md)
