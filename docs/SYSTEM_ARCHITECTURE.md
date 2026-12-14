# System Architecture — CredResolve AI Sales Agent

## 1. High-Level Architecture
The system is built as a modular, production-ready monorepo with a **Next.js (TypeScript)** command center and a **FastAPI (Python)** orchestration backend backed by **SQLAlchemy (SQLite/PostgreSQL)** and **APScheduler**.

```mermaid
flowchart TB
    UI["Next.js 15 Command Center (TS + Tailwind)<br/>Workspace | Follow-Ups | BI Reports | Evals"]
    API["FastAPI REST API (/api/*)"]
    Agent["End-to-End AI Sales Agent (sales_agent.py)"]
    Router["Multi-Provider LLM Router (llm_router.py)"]
    Groq["Groq Cloud API<br/>(llama-3.3-70b-versatile / 8b-instant)"]
    Ollama["Local Ollama Runtime<br/>(llama3.1:8b / qwen2.5:3b / nomic-embed)"]
    Fallback["Deterministic Grounded Fallback Engine<br/>(Circuit Breaker + Policy Guardrails)"]
    Tools["Grounded Sales Tools (sales_tools.py)<br/>Pricing | Discount Policy | Qualify | Book | Escalate | Opt-Out"]
    RAG["Hybrid Retriever (retrieval.py)<br/>BM25 + Tag Boost + Optional Ollama Embeddings"]
    DB[("SQLite / PostgreSQL<br/>Leads | Messages | ScheduledActions | Reports | Evals")]
    Sched["APScheduler Background Jobs<br/>Follow-Up Sweep | Daily Management Report"]

    UI <--> API
    API --> Agent
    Agent --> RAG
    Agent --> Router
    Router --> Groq
    Router --> Ollama
    Router --> Fallback
    Agent --> Tools
    Tools --> DB
    Agent --> DB
    Sched --> DB
```

## 2. Turn-by-Turn Agent Execution Flow

```mermaid
sequenceDiagram
    participant User as Lender Prospect
    participant Agent as AI Sales Agent
    participant RAG as Hybrid Retriever
    participant LLM as LLM Router (Groq/Ollama/Fallback)
    participant Tools as Grounded Sales Tools
    participant Guard as Grounding & Policy Verifier
    participant DB as SQLite/Postgres

    User->>Agent: Inbound message (channel + lead_id)
    Agent->>Agent: Extract signals (LANs, DPD, discount %, competitor, contradiction, opt-out)
    alt Opt-Out / DND detected
        Agent->>Tools: record_opt_out()
        Tools->>DB: Set opt_out=True, cancel PENDING actions
        Agent-->>User: Concise DND confirmation
    else Normal / Complex Turn
        Agent->>RAG: retrieve_hybrid(query)
        RAG-->>Agent: Top-3 grounded docs + citations
        Agent->>LLM: chat_with_tools(history, lead_memory, rag_context)
        loop Up to 3 tool rounds
            LLM-->>Agent: tool_calls (get_pricing_quote / check_discount_policy / qualify_lead / escalate_to_human)
            Agent->>Tools: execute_tool()
            Tools->>DB: Persist state changes
            Tools-->>LLM: Grounded tool result
        end
        alt External LLM fails or unconfigured
            Agent->>Tools: Run deterministic grounded fallback flow
        end
        Agent->>Guard: _evaluate_grounding(reply, citations)
        Guard->>DB: Persist Message telemetry (latency, tokens, cost, grounded_score, flags)
        Agent-->>User: Grounded response + citations + updated Lead state
    end
```

## 3. Autonomous Follow-Up & Lead State Machine

```mermaid
stateDiagram-v2
    [*] --> NEW
    NEW --> ENGAGED: Inbound / Discovery
    ENGAGED --> QUALIFIED: Score >= 65
    ENGAGED --> NURTURE: Undecided / Follow-up scheduled
    QUALIFIED --> DEMO_BOOKED: Demo scheduled
    QUALIFIED --> PILOT_REQUESTED: 30-Day Sandbox Pilot booked
    ENGAGED --> ESCALATED: Discount > 10% or >= 2 stalled high-value touches
    NURTURE --> CLOSED_LOST: 3 autonomous follow-ups with no conversion
    NEW --> OPTED_OUT: DND / Stop messaging
    ENGAGED --> OPTED_OUT: DND / Stop messaging
    NURTURE --> OPTED_OUT: DND / Stop messaging
```
