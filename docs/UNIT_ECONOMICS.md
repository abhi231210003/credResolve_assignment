# Estimated Unit Economics — CredResolve AI Sales Agent

## 1. AI Infrastructure Cost per Interaction
Assuming primary reasoning on **Groq `llama-3.3-70b-versatile`** ($0.59 / 1M input tokens, $0.79 / 1M output tokens) and deterministic/local hybrid BM25 retrieval ($0.00):
- Average prompt context (system prompt + lead memory + 3 RAG chunks + conversation history): **~1,200 input tokens** → `$0.000708`
- Average agent response + tool call JSON: **~250 output tokens** → `$0.000198`
- **Total AI Cost per Conversational Turn:** **~$0.00091 USD (₹0.076 INR)**
- Using local **Ollama (`llama3.1:8b`)** on a single L4/A10G GPU or VPC node: **$0.00 API cost** (~₹0.02 amortized compute/turn).

## 2. Funnel Cost per Conversion (Illustrative B2B Lender Funnel)
- Average turns to qualify & book a Sandbox Pilot / Demo: **6 turns** → `$0.0055` (₹0.46)
- Autonomous omnichannel follow-ups (avg 2 nudges across 60% of leads): **~$0.0011**
- Assuming **18% lead-to-pilot conversion rate** across inbound/outbound lender leads (~5.5 leads per conversion):
  - **AI Cost per Qualified Conversion (Demo / Sandbox Pilot):** **~$0.036 USD (~₹3.00 INR)**
  - Even adding Twilio/WhatsApp Business API ($0.01/template × 2 nudges × 5.5 leads = $0.11): **~$0.15 USD (~₹12.50 INR) all-in per booked pilot**.

## 3. ROI vs Traditional Human SDR Team
| Metric | Traditional B2B SDR Team | CredResolve AI Sales Agent | Impact |
| :--- | :--- | :--- | :--- |
| **First-Response Time** | 15 min – 4 hours (business hours) | **< 1 second (24/7)** | Eliminates inbound drop-off |
| **Cost per Qualified Demo/Pilot** | ₹1,800 – ₹4,500 (SDR salary + dialer) | **~₹12.50 (AI + messaging)** | **>99% marginal outreach cost reduction** |
| **CRM Hygiene & Reporting** | Manual updates; end-of-week spreadsheets | **Real-time DB + automated daily briefings** | 100% attribution & auditability |
| **Commercial Value per Closed Deal** | Growth NBFC ACV ~₹60L–₹95L/yr | Accelerates top-of-funnel & AE focus on Deal Desk | **1 closed NBFC deal pays for >100,000 AI conversations** |
