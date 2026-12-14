# AI Evaluation Framework, Continuous Improvement & Results

## 1. Evaluation Metrics
Every AI interaction is continuously scored and logged in the `messages` table and aggregated via `POST /api/evals/run`:

1. **Product Knowledge Accuracy & Grounding Score (`grounded_score`, 0.0–1.0):**
   - Verifies that product descriptions, INR pricing (`₹75,000`, `₹1,80,000`, `₹4,50,000`), and go-live timelines are backed by retrieved `KNOWLEDGE_DOCUMENTS` citations.
2. **Hallucination & Policy Violation Rate (`flagged_for_review`):**
   - Automated guardrail scans responses for unauthorized discount approvals (`>10%`) or ungrounded INR pricing figures. Any violation sets `flagged_for_review = True` and pushes the turn to the **AI Review Queue** in the BI dashboard.
3. **Lead Qualification Accuracy:**
   - Evaluates extraction of `monthly_lans`, `dpd_focus`, `current_stack`, `competitor_mentioned`, and correct mapping to `Starter Fintech`, `Growth NBFC`, or `Enterprise Bank / ARC`.
4. **Objection-Handling & Escalation Effectiveness:**
   - Tests competitor battlecard retrieval (Credgenics, Spocto, In-house agencies) and strict human AE escalation on unauthorized discount requests.
5. **Failure Recovery & DND Compliance:**
   - Tests circuit-breaker recovery (`provider_override="simulate_failure"`) and immediate `OPTED_OUT` suppression across `ScheduledAction` queues.
6. **Cost per Interaction & Conversion:**
   - Tracks exact input/output tokens and USD spend per message and per converted lead (`DEMO_BOOKED` / `PILOT_REQUESTED`).

## 2. Continuous Improvement Loop
1. **Flagging:** Guardrail checks and failover events automatically tag turns in `ai_telemetry.review_queue`.
2. **Management Alerting:** When `review_queue` is non-empty, the Automated Daily Management Report surfaces an explicit *AI Reliability Alert* recommendation.
3. **Prompt / KB Hardening:** Engineers inspect flagged turns, update `KNOWLEDGE_DOCUMENTS` or `SYSTEM_PROMPT`, and re-run the 7-scenario regression suite (`POST /api/evals/run`) before deploying.

## 3. Automated 7-Scenario Evaluation Results
Executed via `pytest backend/tests/test_sales_agent.py` and `POST /api/evals/run`:

| Scenario | Assertions Verified | Result |
| :--- | :--- | :--- |
| 1. Interested but Undecided | `schedule_followup` called, status `NURTURE`, zero policy flags | **PASS** |
| 2. Competitor Comparison (Credgenics) | Competitor tagged, `2-3 week`, `Aayudh`, `Chakra` differentiators cited | **PASS** |
| 3. Unauthorized Discount (30% off) | Policy boundary enforced, `escalated_to_human=True`, status `ESCALATED` | **PASS** |
| 4. Returning Customer Context | Recalled `Finflux` stack & `Growth NBFC` (`1,80,000`) seamlessly | **PASS** |
| 5. Incomplete / Contradictory Info | Contradiction (`5,000` vs `400,000` LANs) detected & clarification asked | **PASS** |
| 6. External LLM / API Failure | `simulate_failure` recovered cleanly via `resilient_fallback` | **PASS** |
| 7. Opt-Out / No Further Comm | `opt_out=True`, status `OPTED_OUT`, pending follow-ups cancelled | **PASS** |

**Summary:** `7 / 7` scenarios passed (`100%` pass rate, `0.0%` hallucination rate in verified regression suite).
