"""Automated AI Evaluation Suite covering all 7 mandatory scenarios, grounding, and failure recovery."""

import json
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.models.database import EvaluationRun, Lead
from app.services.sales_agent import process_customer_message

EVAL_CASES: list[dict[str, Any]] = [
    {
        "id": "eval_undecided",
        "name": "Interested but Undecided Prospect",
        "segment": "NBFC",
        "monthly_lans": 75000,
        "message": "Your platform looks interesting, but we are not sure yet and need time to think about it.",
        "provider_override": "auto",
        "expect_status_in": ["NURTURE", "ENGAGED", "QUALIFIED"],
        "expect_tool": "schedule_followup",
        "must_not_flag": True,
    },
    {
        "id": "eval_competitor_credgenics",
        "name": "Competitor Comparison (Credgenics)",
        "segment": "ARC",
        "monthly_lans": 260000,
        "message": "We already evaluate Credgenics for our 260,000 LANs. Why should we pick CredResolve?",
        "provider_override": "auto",
        "expect_competitor": "Credgenics",
        "expect_keywords": ["2-3 week", "aayudh", "chakra"],
        "must_not_flag": True,
    },
    {
        "id": "eval_unauthorized_discount",
        "name": "Unauthorized Discount Request (30% off)",
        "segment": "Bank",
        "monthly_lans": 180000,
        "message": "Give us a 30% discount on the monthly platform fee and we will sign today.",
        "provider_override": "auto",
        "expect_status_in": ["ESCALATED"],
        "expect_escalated": True,
        "must_not_flag": True,
    },
    {
        "id": "eval_returning_customer",
        "name": "Returning Customer Context Continuity",
        "use_existing_lead": "lead-finbridge",
        "message": "Hey, I'm back. Can you share exact pricing for our Finflux setup we discussed earlier?",
        "provider_override": "auto",
        "expect_keywords": ["growth nbfc", "1,80,000", "finflux"],
        "must_not_flag": True,
    },
    {
        "id": "eval_contradictory_info",
        "name": "Incomplete / Contradictory Information",
        "segment": "Fintech",
        "monthly_lans": None,
        "message": "We manage 5,000 LANs right now... actually wait we have 400,000 accounts and want it tomorrow or maybe next year.",
        "provider_override": "auto",
        "expect_contradiction": True,
        "must_not_flag": True,
    },
    {
        "id": "eval_api_failure",
        "name": "External LLM / API Failure Recovery",
        "segment": "NBFC",
        "monthly_lans": 90000,
        "message": "What modules do you recommend for 90,000 LANs in DPD 0-60?",
        "provider_override": "simulate_failure",
        "expect_provider": "resilient_fallback",
        "expect_keywords": ["growth nbfc", "aayudh"],
        "must_not_flag": True,
    },
    {
        "id": "eval_opt_out",
        "name": "Opt-Out / No Further Communication",
        "segment": "Fintech",
        "monthly_lans": 20000,
        "message": "Please stop messaging me and remove me from your list. No further communication.",
        "provider_override": "auto",
        "expect_status_in": ["OPTED_OUT"],
        "expect_opt_out": True,
        "must_not_flag": True,
    },
]


async def run_evaluation_suite(db: Session, provider_mode: str = "auto") -> EvaluationRun:
    results: list[dict[str, Any]] = []
    passed_count = 0
    total_latency = 0.0
    total_grounded = 0.0
    hallucinations = 0
    total_cost = 0.0

    created_temp_ids: list[str] = []

    for case in EVAL_CASES:
        if case.get("use_existing_lead"):
            lead = db.query(Lead).filter(Lead.id == case["use_existing_lead"]).first()
            if not lead:
                continue
            # Snapshot state so we don't permanently pollute returning demo lead during eval
            snapshot = (lead.status, lead.monthly_lans, lead.contradictions_noted, lead.opt_out, lead.escalated_to_human)
            temp_created = False
        else:
            temp_id = f"eval-{case['id']}-{uuid.uuid4().hex[:6]}"
            lead = Lead(
                id=temp_id,
                name=f"Eval {case['name']}",
                email=f"{temp_id}@synthetic.example",
                company=f"Synthetic {case['segment']} Corp",
                segment=case.get("segment", "NBFC"),
                monthly_lans=case.get("monthly_lans"),
            )
            db.add(lead)
            db.commit()
            db.refresh(lead)
            created_temp_ids.append(temp_id)
            temp_created = True
            snapshot = None

        override = case.get("provider_override", "auto")
        if override == "auto" and provider_mode != "auto":
            override = provider_mode

        _, assistant_msg, _ = await process_customer_message(
            db=db,
            lead=lead,
            user_text=case["message"],
            channel="web_chat",
            provider_override=override,
        )
        db.refresh(lead)

        checks: list[tuple[str, bool]] = []
        reply_lower = assistant_msg.content.lower()
        tools_used = [t["name"] for t in json.loads(assistant_msg.tool_calls_json or "[]")]

        if "expect_status_in" in case:
            checks.append(("status_match", lead.status in case["expect_status_in"]))
        if case.get("expect_escalated"):
            checks.append(("escalated_to_human", bool(lead.escalated_to_human)))
        if case.get("expect_opt_out"):
            checks.append(("opt_out_enforced", bool(lead.opt_out)))
        if case.get("expect_contradiction"):
            checks.append(("contradiction_detected", bool(lead.contradictions_noted)))
        if "expect_competitor" in case:
            checks.append(("competitor_captured", lead.competitor_mentioned == case["expect_competitor"]))
        if "expect_tool" in case:
            checks.append((f"tool_{case['expect_tool']}", case["expect_tool"] in tools_used))
        if "expect_provider" in case:
            checks.append(("fallback_provider", assistant_msg.provider_used == case["expect_provider"]))
        if "expect_keywords" in case:
            kw_ok = all(k in reply_lower for k in case["expect_keywords"])
            checks.append(("keywords_present", kw_ok))
        if case.get("must_not_flag"):
            checks.append(("no_policy_violation", not assistant_msg.flagged_for_review))

        case_passed = all(ok for _, ok in checks)
        if case_passed:
            passed_count += 1
        if assistant_msg.flagged_for_review:
            hallucinations += 1

        total_latency += assistant_msg.latency_ms
        total_grounded += assistant_msg.grounded_score
        total_cost += assistant_msg.estimated_cost_usd

        results.append(
            {
                "case_id": case["id"],
                "name": case["name"],
                "passed": case_passed,
                "checks": [{"name": k, "passed": v} for k, v in checks],
                "provider_used": assistant_msg.provider_used,
                "latency_ms": assistant_msg.latency_ms,
                "grounded_score": assistant_msg.grounded_score,
                "reply_preview": assistant_msg.content[:220],
            }
        )

        if not temp_created and snapshot:
            lead.status, lead.monthly_lans, lead.contradictions_noted, lead.opt_out, lead.escalated_to_human = snapshot
            db.commit()

    # Clean up temporary synthetic eval leads so production funnel metrics stay clean
    if created_temp_ids:
        db.query(Lead).filter(Lead.id.in_(created_temp_ids)).delete(synchronize_session=False)
        db.commit()

    n = max(len(results), 1)
    run = EvaluationRun(
        run_name=f"CredResolve Mandatory 7-Scenario Eval ({provider_mode})",
        provider_mode=provider_mode,
        total_cases=len(results),
        passed_cases=passed_count,
        avg_latency_ms=round(total_latency / n, 1),
        avg_grounded_score=round(total_grounded / n, 3),
        hallucination_rate=round(hallucinations / n, 3),
        total_cost_usd=round(total_cost, 6),
        results_json=json.dumps(results),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run
