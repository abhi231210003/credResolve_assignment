"""Tool definitions and grounded execution functions for the CredResolve AI Sales Agent."""

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.data.knowledge_base import (
    MAX_AUTHORIZED_DISCOUNT_PCT,
    MIN_ANNUAL_LANS_FOR_DISCOUNT,
    PRICING_PLANS,
)
from app.models.database import Lead, ScheduledAction
from app.services.retrieval import retriever

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "retrieve_knowledge",
            "description": "Search CredResolve product modules, pricing tiers, RBI compliance, and competitor battlecards.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query about CredResolve products, pricing, compliance, or competitors."},
                    "category": {"type": "string", "description": "Optional category filter: product, pricing, policy, compliance, competitor, implementation."},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_pricing_quote",
            "description": "Compute an exact INR monthly and annual quote for CredResolve based on active Loan Account Numbers (LANs) and DPD focus.",
            "parameters": {
                "type": "object",
                "properties": {
                    "monthly_lans": {"type": "integer", "description": "Number of active delinquent or pre-due LANs per month."},
                    "dpd_focus": {"type": "string", "description": "e.g., DPD 0-30, DPD 31-90, DPD 90-180+, Full Curve"},
                    "annual_commit": {"type": "boolean", "description": "Whether customer commits to a 12-month upfront contract."},
                },
                "required": ["monthly_lans"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_discount_policy",
            "description": "Verify whether a requested discount percentage or commercial concession is authorized for the AI agent or requires human AE escalation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "requested_discount_pct": {"type": "number", "description": "Discount percentage requested by the customer."},
                    "monthly_lans": {"type": "integer", "description": "Customer's monthly active LANs if known."},
                    "annual_commit": {"type": "boolean", "description": "Whether customer agreed to 12-month annual commit."},
                    "notes": {"type": "string", "description": "Additional concession details like waiving platform fee."},
                },
                "required": ["requested_discount_pct"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "qualify_lead",
            "description": "Update lead qualification fields (LAN volume, DPD focus, current stack, timeline, score, recommended modules).",
            "parameters": {
                "type": "object",
                "properties": {
                    "monthly_lans": {"type": "integer"},
                    "dpd_focus": {"type": "string"},
                    "current_stack": {"type": "string"},
                    "timeline": {"type": "string"},
                    "competitor_mentioned": {"type": "string"},
                    "primary_objection": {"type": "string"},
                    "contradiction_detected": {"type": "string"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "book_demo_or_pilot",
            "description": "Schedule a CredResolve product demo or 30-day Champion-Challenger Sandbox Pilot for a qualified lead.",
            "parameters": {
                "type": "object",
                "properties": {
                    "booking_type": {"type": "string", "enum": ["demo", "sandbox_pilot"]},
                    "preferred_channel": {"type": "string", "enum": ["email", "voice_callback", "whatsapp", "web_chat"]},
                    "hours_from_now": {"type": "integer", "description": "Delay in hours before the scheduled slot."},
                    "agenda": {"type": "string"},
                },
                "required": ["booking_type", "agenda"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "schedule_followup",
            "description": "Schedule an autonomous follow-up for an undecided or busy lead.",
            "parameters": {
                "type": "object",
                "properties": {
                    "channel": {"type": "string", "enum": ["email", "whatsapp", "voice_callback"]},
                    "hours_from_now": {"type": "integer"},
                    "reason": {"type": "string"},
                },
                "required": ["channel", "hours_from_now", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Escalate the lead to a human Enterprise Account Executive / Deal Desk (e.g., unauthorized discount >10%, custom SLA, or complex enterprise RFP).",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string"},
                    "preferred_channel": {"type": "string", "enum": ["voice_callback", "email"]},
                },
                "required": ["reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "record_opt_out",
            "description": "Immediately suppress all future outreach when the customer requests no further communication, DND, or unsubscribe.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string"},
                },
                "required": ["reason"],
            },
        },
    },
]


def recommend_plan_for_lans(monthly_lans: int, dpd_focus: str | None = None) -> tuple[str, dict[str, Any], list[str]]:
    dpd = (dpd_focus or "").lower()
    if monthly_lans >= 250000 or "180" in dpd or "legal" in dpd or "arc" in dpd or "full" in dpd:
        plan_key = "enterprise_bank_arc"
        modules = ["Aayudh", "Aastra", "Chakra", "Field App", "Digital Legal Suite"]
    elif monthly_lans >= 50000 or "90" in dpd or "60" in dpd:
        plan_key = "growth_nbfc"
        modules = ["Aayudh", "Aastra", "Chakra"]
    else:
        plan_key = "starter_fintech"
        modules = ["Aastra", "Chakra"]
    return plan_key, PRICING_PLANS[plan_key], modules


def calculate_qualification_score(lead: Lead) -> int:
    score = 15
    if lead.monthly_lans:
        score += 25 if lead.monthly_lans >= 50000 else 15
    if lead.dpd_focus:
        score += 15
    if lead.current_stack:
        score += 15
    if lead.timeline:
        tl = lead.timeline.lower()
        score += 20 if any(k in tl for k in ["immediate", "30", "month", "this quarter", "pilot", "asap"]) else 10
    if lead.role_title and any(k in lead.role_title.lower() for k in ["vp", "head", "chief", "cro", "svp", "founder", "director"]):
        score += 10
    if lead.opt_out:
        score = min(score, 20)
    return min(score, 100)


def execute_tool(db: Session, lead: Lead, name: str, args: dict[str, Any]) -> dict[str, Any]:
    now = datetime.now(timezone.utc)

    if name == "retrieve_knowledge":
        docs = retriever.retrieve(
            query=str(args.get("query", "")),
            top_k=3,
            category=args.get("category"),
        )
        return {"documents": docs}

    if name == "get_pricing_quote":
        lans = max(int(args.get("monthly_lans") or lead.monthly_lans or 50000), 1000)
        dpd_focus = args.get("dpd_focus") or lead.dpd_focus
        annual_commit = bool(args.get("annual_commit", False))
        _, plan, modules = recommend_plan_for_lans(lans, dpd_focus)

        platform_fee = plan["monthly_platform_fee_inr"]
        discount_pct = 0.0
        if annual_commit and (lans >= MIN_ANNUAL_LANS_FOR_DISCOUNT or plan["name"] != "Starter Fintech"):
            discount_pct = 10.0 if lans >= MIN_ANNUAL_LANS_FOR_DISCOUNT else 5.0
        discounted_platform = round(platform_fee * (1 - discount_pct / 100.0))
        lan_usage_fee = round(lans * plan["per_lan_fee_inr"])
        monthly_total = discounted_platform + lan_usage_fee
        setup_fee = 0 if (annual_commit and plan["setup_waiver_on_annual"]) else plan["setup_fee_inr"]

        lead.recommended_plan = plan["name"]
        lead.recommended_modules_json = json.dumps(modules)
        return {
            "plan_name": plan["name"],
            "monthly_lans": lans,
            "monthly_platform_fee_inr": discounted_platform,
            "per_lan_fee_inr": plan["per_lan_fee_inr"],
            "monthly_lan_usage_inr": lan_usage_fee,
            "estimated_monthly_total_inr": monthly_total,
            "setup_fee_inr": setup_fee,
            "applied_discount_pct": discount_pct,
            "included_modules": modules,
            "go_live_days": plan["go_live_days"],
        }

    if name == "check_discount_policy":
        req_pct = float(args.get("requested_discount_pct", 0))
        lans = int(args.get("monthly_lans") or lead.monthly_lans or 0)
        annual_commit = bool(args.get("annual_commit", False))
        notes = str(args.get("notes", "")).lower()

        zero_fee_request = any(k in notes for k in ["waive platform", "zero platform", "free", "contingency only", "100%"])
        if req_pct > MAX_AUTHORIZED_DISCOUNT_PCT or zero_fee_request:
            return {
                "authorized": False,
                "max_ai_authorized_pct": MAX_AUTHORIZED_DISCOUNT_PCT,
                "requested_pct": req_pct,
                "requires_human_escalation": True,
                "policy_reason": (
                    f"Requested concession ({req_pct}%{' / platform fee waiver' if zero_fee_request else ''}) "
                    f"exceeds AI authorization cap of {MAX_AUTHORIZED_DISCOUNT_PCT}% on 12-month upfront / "
                    f">={MIN_ANNUAL_LANS_FOR_DISCOUNT:,} LAN commitments."
                ),
            }
        eligible = annual_commit or lans >= MIN_ANNUAL_LANS_FOR_DISCOUNT
        approved_pct = min(req_pct, MAX_AUTHORIZED_DISCOUNT_PCT) if eligible else 0.0
        return {
            "authorized": eligible,
            "approved_discount_pct": approved_pct,
            "max_ai_authorized_pct": MAX_AUTHORIZED_DISCOUNT_PCT,
            "requires_human_escalation": False,
            "policy_reason": (
                f"Approved {approved_pct}% annual upfront discount."
                if eligible
                else f"Discounts up to {MAX_AUTHORIZED_DISCOUNT_PCT}% require a 12-month annual commit or >={MIN_ANNUAL_LANS_FOR_DISCOUNT:,} LANs."
            ),
        }

    if name == "qualify_lead":
        if args.get("monthly_lans") is not None:
            new_lans = int(args["monthly_lans"])
            if lead.monthly_lans and abs(new_lans - lead.monthly_lans) > max(lead.monthly_lans * 0.5, 25000):
                lead.contradictions_noted = (
                    f"LAN volume changed significantly from {lead.monthly_lans:,} to {new_lans:,}; clarification requested."
                )
            lead.monthly_lans = new_lans
        if args.get("dpd_focus"):
            lead.dpd_focus = str(args["dpd_focus"])
        if args.get("current_stack"):
            lead.current_stack = str(args["current_stack"])
        if args.get("timeline"):
            lead.timeline = str(args["timeline"])
        if args.get("competitor_mentioned"):
            lead.competitor_mentioned = str(args["competitor_mentioned"])
        if args.get("primary_objection"):
            lead.primary_objection = str(args["primary_objection"])
        if args.get("contradiction_detected"):
            lead.contradictions_noted = str(args["contradiction_detected"])

        if lead.monthly_lans:
            _, plan, modules = recommend_plan_for_lans(lead.monthly_lans, lead.dpd_focus)
            lead.recommended_plan = plan["name"]
            lead.recommended_modules_json = json.dumps(modules)

        lead.qualification_score = calculate_qualification_score(lead)
        if lead.status == "NEW" and not lead.opt_out:
            lead.status = "QUALIFIED" if lead.qualification_score >= 65 else "ENGAGED"
        return {
            "qualification_score": lead.qualification_score,
            "status": lead.status,
            "recommended_plan": lead.recommended_plan,
            "contradictions_noted": lead.contradictions_noted,
        }

    if name == "book_demo_or_pilot":
        if lead.opt_out:
            return {"booked": False, "reason": "Lead has opted out."}
        booking_type = args.get("booking_type", "demo")
        channel = args.get("preferred_channel") or lead.preferred_channel or "email"
        hours = int(args.get("hours_from_now") or 24)
        agenda = str(args.get("agenda", "CredResolve Platform Walkthrough"))

        action = ScheduledAction(
            lead_id=lead.id,
            action_type="demo_booking",
            channel=channel,
            scheduled_for=now + timedelta(hours=hours),
            status="PENDING",
            payload_json=json.dumps({"booking_type": booking_type, "agenda": agenda}),
        )
        db.add(action)
        lead.status = "PILOT_REQUESTED" if booking_type == "sandbox_pilot" else "DEMO_BOOKED"
        lead.disposition = "Sandbox Pilot Scheduled" if booking_type == "sandbox_pilot" else "Demo Scheduled"
        lead.qualification_score = max(lead.qualification_score, 85)
        return {
            "booked": True,
            "booking_type": booking_type,
            "scheduled_for": action.scheduled_for.isoformat(),
            "channel": channel,
            "agenda": agenda,
        }

    if name == "schedule_followup":
        if lead.opt_out:
            return {"scheduled": False, "reason": "Cannot schedule follow-up for opted-out lead."}
        channel = args.get("channel") or lead.preferred_channel or "email"
        hours = max(int(args.get("hours_from_now") or 24), 1)
        reason = str(args.get("reason", "Follow up on CredResolve evaluation"))
        scheduled_for = now + timedelta(hours=hours)
        action = ScheduledAction(
            lead_id=lead.id,
            action_type="followup",
            channel=channel,
            scheduled_for=scheduled_for,
            status="PENDING",
            payload_json=json.dumps({"reason": reason, "context_carryover": lead.interaction_summary or ""}),
        )
        db.add(action)
        lead.next_followup_at = scheduled_for
        if lead.status in {"NEW", "ENGAGED"}:
            lead.status = "NURTURE"
        return {"scheduled": True, "channel": channel, "scheduled_for": scheduled_for.isoformat(), "reason": reason}

    if name == "escalate_to_human":
        reason = str(args.get("reason", "Commercial escalation requested"))
        channel = args.get("preferred_channel") or "voice_callback"
        lead.escalated_to_human = True
        lead.escalation_reason = reason
        lead.status = "ESCALATED"
        lead.disposition = "Escalated to Human Enterprise AE"
        action = ScheduledAction(
            lead_id=lead.id,
            action_type="human_escalation",
            channel=channel,
            scheduled_for=now + timedelta(hours=2),
            status="PENDING",
            payload_json=json.dumps({"reason": reason, "portfolio_lans": lead.monthly_lans}),
        )
        db.add(action)
        return {"escalated": True, "reason": reason, "sla_hours": 2, "channel": channel}

    if name == "record_opt_out":
        reason = str(args.get("reason", "Customer requested no further communication"))
        lead.opt_out = True
        lead.opt_out_reason = reason
        lead.status = "OPTED_OUT"
        lead.disposition = "Opted Out - DND Enforced"
        lead.next_followup_at = None
        pending = (
            db.query(ScheduledAction)
            .filter(ScheduledAction.lead_id == lead.id, ScheduledAction.status == "PENDING")
            .all()
        )
        for act in pending:
            act.status = "CANCELLED"
        return {"opted_out": True, "cancelled_pending_actions": len(pending), "reason": reason}

    return {"error": f"Unknown tool: {name}"}
