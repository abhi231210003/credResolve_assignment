# Business Problem & Solution Documentation — CredResolve AI Sales Agent

## 1. Business Understanding: CredResolve
**CredResolve** (*Credhas Technology Pvt. Ltd.*) is an AI-native, compliance-first Debt Resolution Operating System built for Indian **Banks, NBFCs, Fintech Lenders, and Asset Reconstruction Companies (ARCs)**.

### Product Offerings
| Module / Tier | Core Capability | Target Bucket / Use Case |
| :--- | :--- | :--- |
| **Aayudh (Strategy Engine)** | Predictive borrower connectivity scoring, propensity-to-pay, micro-segmentation across millions of LANs | Pre-engagement optimization across all buckets |
| **Aastra (Autonomous Playbooks)** | Digitized top-collector workflows with dynamic channel switching (WhatsApp → Voice AI → Human → Field) | DPD 0–180+ orchestration |
| **Chakra (Voice AI & Outbound)** | Multilingual conversational Voice AI (8+ Indian languages) + mid-call UPI payment links + audit logs | DPD 0–90 high-volume digital recovery |
| **Field & Digital Legal Suite** | Geo-fenced field recovery app, Sec 138 NI Act / SARFAESI notices, Online Dispute Resolution (ODR) | DPD 90–180+ & ARC write-off pools |

### Commercial Pricing & Authorized Discount Boundaries
- **Starter Fintech (≤50k LANs):** ₹75,000/mo + ₹4.00/LAN (7–10 day go-live)
- **Growth NBFC (50k–250k LANs):** ₹1,80,000/mo + ₹3.25/LAN (2–3 week go-live)
- **Enterprise Bank / ARC (250k+ LANs):** ₹4,50,000/mo + ₹2.50/LAN or hybrid recovery fee (4–6 week go-live, Mumbai VPC / On-prem Ollama option)
- **Discount Policy Guardrail:** AI Agent is strictly capped at **≤10% off monthly platform fee** (only on 12-month upfront commits or ≥150,000 LANs). Any higher concession or platform-fee waiver MUST escalate to a Human Enterprise AE / Deal Desk.

## 2. Target Customer Segments
1. **Digital Fintech Lenders (10k–50k active LANs):** Need rapid 7–10 day API go-live and low-cost early-bucket digital nudges.
2. **Mid-to-Large Retail/MSME NBFCs (50k–250k LANs):** Struggling with telecaller churn, low contactability, and fragmented vendors; prime buyers for Aayudh + Chakra.
3. **Scheduled Banks & Small Finance Banks (250k+ LANs):** Require strict RBI Fair Practices Code compliance, India data localization (AWS Mumbai `ap-south-1`), or air-gapped on-premise LLM deployment.
4. **Asset Reconstruction Companies (ARCs):** Focus on DPD 90–180+ recovery, geo-fenced field tracking, and automated Section 138 / SARFAESI legal resolution.

## 3. Existing Sales Journey, Pain Points & Common Objections
- **Existing Journey:** Outbound SDR / inbound inquiry → Discovery (LAN volume, DPD mix, LMS stack) → Architecture & Compliance check → Competitor comparison → Commercial proposal → 30-day Champion-Challenger Sandbox Pilot → Contract.
- **Buyer Pain Points:**
  - Traditional call centers cost ₹120–₹250 per resolved early-bucket LAN with 65–75% wasted dialer attempts.
  - Fragmented vendors across DPD 0–30, 31–90, and Legal lose borrower context at every handoff.
  - Strict RBI enforcement (08:00–19:00 IST contact window, DND/opt-out, anti-harassment audits).
- **Common Objections:**
  - *"We already use Credgenics / Spocto / an in-house call center."*
  - *"LMS integration (Finflux, FinnOne, Pennant) will take months."*
  - *"Can borrower PII stay inside our VPC / on-premise?"*
  - *"Give us a 25–35% discount or waive the platform fee."*

## 4. Definition of Successful Conversion
A lead reaches **Conversion** when the AI Sales Agent autonomously qualifies the lender (`qualification_score >= 65`, capturing LAN volume + DPD focus + stack) and drives one of:
1. **`DEMO_BOOKED`**: Scheduled live architecture & product walkthrough.
2. **`PILOT_REQUESTED`**: Scheduled 30-day Champion-Challenger Sandbox Pilot (5,000–10,000 LANs).
3. **`ESCALATED` (Qualified Commercial Handoff)**: High-value enterprise account routed with full portfolio brief to an Enterprise AE when custom terms (>10% discount) are requested.

## 5. Where AI Creates Measurable Business Value
- **<1s Lead Response 24/7** across Web Chat, WhatsApp, Email, and Voice callbacks (eliminates SDR response lag).
- **Zero-Hallucination Commercial Accuracy** via hybrid RAG + deterministic INR pricing & discount policy tools.
- **Autonomous Nurture & Follow-up Discipline:** Eliminates dropped pipeline leads while enforcing 100% opt-out/DND compliance.
- **Automated Management Intelligence:** Turns raw conversations into daily funnel diagnostics, product demand signals, competitor pressure alerts, and AI unit economics without manual CRM hygiene.
