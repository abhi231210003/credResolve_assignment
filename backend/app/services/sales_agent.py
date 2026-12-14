"""End-to-End CredResolve AI Sales Agent with Tool Calling, Cross-Turn Memory, Guardrails, and Resilient Failover."""

import json
import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.data.knowledge_base import MAX_AUTHORIZED_DISCOUNT_PCT, PRICING_PLANS
from app.models.database import Lead, Message, ScheduledAction
from app.services.llm_router import LLMResult, llm_router
from app.services.retrieval import retriever
from app.services.sales_tools import TOOL_DEFINITIONS, execute_tool

SYSTEM_PROMPT = """You are Maya, an Enterprise AI Forward Deployed Sales Engineer for CredResolve (Credhas Technology Pvt. Ltd.).
CredResolve builds an AI-native, RBI-compliant Debt Resolution OS for Indian Banks, NBFCs, Fintech Lenders, and ARCs.

Core Rules:
1. NEVER hallucinate pricing, features, or discounts. ALWAYS call `retrieve_knowledge`, `get_pricing_quote`, or `check_discount_policy` before stating commercials or product specifics.
2. Maximum AI-authorized discount is 10% off monthly platform fee ONLY for 12-month upfront commits or >=150,000 LANs. If a customer asks for >10% discount or platform fee waiver, politely decline and call `escalate_to_human` to route to an Enterprise AE / Deal Desk.
3. If the customer expresses opt-out / DND / "stop messaging" / "no further communication", IMMEDIATELY call `record_opt_out` and reply concisely confirming suppression.
4. If the customer provides incomplete or contradictory portfolio data (e.g., conflicting LAN numbers or timelines), call `qualify_lead` with `contradiction_detected` and ask 1-2 crisp clarifying questions before locking a tier.
5. For returning customers, reference their prior context naturally—do not re-ask already known details.
6. For interested-but-undecided prospects, address their blocker, suggest a low-risk 30-day Champion-Challenger Sandbox Pilot, and call `schedule_followup`.
7. Keep replies concise (3-5 crisp sentences or short bullets), consultative, and focused on measurable recovery ROI and RBI compliance.
"""

_OPT_OUT_PATTERNS = [
    r"\bstop messaging\b",
    r"\bno further communication\b",
    r"\bunsubscribe\b",
    r"\bdo not contact\b",
    r"\bdnd\b",
    r"\bopt out\b",
    r"\bopt-out\b",
    r"\bremove me\b",
    r"\bstop contacting\b",
    r"\bnot interested at all\b",
]
_DISCOUNT_PCT_RE = re.compile(r"(\d{1,3})\s*%")
_LAN_NUM_RE = re.compile(r"(\d[\d,\.]*)\s*(k|thousand|lakh|lakhs|million|m)?\s*(?:lans?|accounts?|borrowers?|loans?)", re.I)


def _format_inr(amount: int | float) -> str:
    n = int(round(amount))
    s = str(abs(n))
    if len(s) <= 3:
        res = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        res = ",".join(reversed(groups)) + "," + last3
    return f"-{res}" if n < 0 else res


def _extract_signals(text: str, lead: Lead) -> dict[str, Any]:
    lower = text.lower()
    opt_out = any(re.search(p, lower) for p in _OPT_OUT_PATTERNS)

    discount_match = _DISCOUNT_PCT_RE.search(lower)
    requested_discount = float(discount_match.group(1)) if discount_match and any(
        w in lower for w in ["discount", "off", "reduce", "concession", "cheaper", "price"]
    ) else None
    waive_fee = any(w in lower for w in ["waive platform", "zero platform", "no monthly fee", "free pilot", "pure success"])

    lan_matches: list[int] = []
    for num_str, unit in _LAN_NUM_RE.findall(text):
        try:
            val = float(num_str.replace(",", ""))
            u = (unit or "").lower()
            if u in {"k", "thousand"}:
                val *= 1000
            elif u in {"lakh", "lakhs"}:
                val *= 100000
            elif u in {"m", "million"}:
                val *= 1000000
            lan_matches.append(int(val))
        except ValueError:
            continue

    contradiction: str | None = None
    if len(set(lan_matches)) >= 2 and max(lan_matches) >= min(lan_matches) * 3:
        contradiction = f"Conflicting LAN volumes stated in message: {min(lan_matches):,} vs {max(lan_matches):,}."
    elif lan_matches and lead.monthly_lans and abs(lan_matches[-1] - lead.monthly_lans) > max(lead.monthly_lans * 0.5, 25000):
        contradiction = f"Previously stated {lead.monthly_lans:,} LANs, now mentioned {lan_matches[-1]:,} LANs."
    elif ("tomorrow" in lower or "immediately" in lower) and ("next year" in lower or "no budget" in lower):
        contradiction = "Conflicting rollout timelines (immediate vs next year / no budget)."

    competitor = None
    for comp in ["Credgenics", "Spocto", "CarmaOne", "CreditNirvana", "in-house", "call center", "agency", "agencies"]:
        if comp.lower() in lower:
            competitor = "In-house / Agencies" if comp.lower() in {"in-house", "call center", "agency", "agencies"} else comp
            break

    dpd_focus = None
    if "180" in lower or "write-off" in lower or "legal" in lower or "arc" in lower:
        dpd_focus = "DPD 90-180+ & Legal"
    elif "90" in lower or "60" in lower:
        dpd_focus = "DPD 0-90"
    elif "30" in lower or "early" in lower or "pre-due" in lower:
        dpd_focus = "DPD 0-30"

    undecided = any(
        w in lower
        for w in ["undecided", "think about", "not sure", "maybe later", "next quarter", "circle back", "need time", "discuss internally"]
    )
    wants_demo = any(w in lower for w in ["book demo", "schedule a demo", "walkthrough", "pilot", "sandbox", "sign up", "proceed"])

    intent = "general_inquiry"
    if opt_out:
        intent = "opt_out"
    elif requested_discount is not None or waive_fee:
        intent = "discount_request"
    elif contradiction:
        intent = "clarification_needed"
    elif competitor:
        intent = "competitor_comparison"
    elif wants_demo:
        intent = "demo_or_pilot_booking"
    elif undecided:
        intent = "interested_undecided"
    elif any(w in lower for w in ["price", "pricing", "cost", "quote", "fee", "plan"]):
        intent = "pricing_inquiry"

    sentiment = "negative" if opt_out else ("hesitant" if undecided or competitor else ("positive" if wants_demo else "neutral"))

    return {
        "opt_out": opt_out,
        "requested_discount": requested_discount,
        "waive_fee": waive_fee,
        "lan_values": lan_matches,
        "contradiction": contradiction,
        "competitor": competitor,
        "dpd_focus": dpd_focus,
        "undecided": undecided,
        "wants_demo": wants_demo,
        "intent": intent,
        "sentiment": sentiment,
    }


def _evaluate_grounding(response_text: str, citations: list[dict[str, Any]], signals: dict[str, Any]) -> tuple[float, bool, str | None]:
    lower = response_text.lower()
    # Guardrail 1: Never promise unauthorized >10% discount
    for m in _DISCOUNT_PCT_RE.findall(lower):
        pct = float(m)
        if pct > MAX_AUTHORIZED_DISCOUNT_PCT and any(w in lower for w in ["approved", "we can offer", "happy to give", "grant you"]):
            return 0.35, True, f"Potential policy violation: approved {pct}% discount (>10% cap)"

    # Guardrail 2: Verify valid plan names if pricing numbers appear
    valid_prices = {"75,000", "1,80,000", "180,000", "4,50,000", "450,000", "4.00", "3.25", "2.50", "4.0", "2.5"}
    if ("rs " in lower or "₹" in lower) and not citations and not any(p in response_text for p in valid_prices):
        return 0.55, True, "Pricing mentioned without catalog citation"

    score = 0.96 if citations or signals["opt_out"] else 0.88
    return score, False, None


async def _run_resilient_fallback(
    db: Session,
    lead: Lead,
    user_text: str,
    channel: str,
    signals: dict[str, Any],
    error_detail: str | None,
) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]]]:
    """Deterministic, tool-grounded fallback when external LLMs are unavailable or fail."""
    tool_calls_log: list[dict[str, Any]] = []
    citations: list[dict[str, Any]] = []

    def call_and_log(tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        res = execute_tool(db, lead, tool_name, args)
        tool_calls_log.append({"name": tool_name, "arguments": args, "result": res})
        return res

    # 1. Opt-out takes immediate absolute priority
    if signals["opt_out"]:
        call_and_log("record_opt_out", {"reason": "Customer requested no further communication"})
        reply = (
            f"Understood, {lead.name}. I have immediately marked your profile ({lead.company}) as opted out "
            "and cancelled any scheduled follow-ups across all channels. You will not receive further outreach from CredResolve."
        )
        return reply, tool_calls_log, citations

    # 2. Contradiction or incomplete data check
    if signals["contradiction"]:
        call_and_log("qualify_lead", {"contradiction_detected": signals["contradiction"]})
        reply = (
            f"Thanks for sharing those details, {lead.name}. Before I lock in a CredResolve plan and ROI estimate, "
            f"I noticed a quick discrepancy ({signals['contradiction']}) Could you confirm your exact monthly active LAN "
            "volume and target go-live timeline so I quote the right tier?"
        )
        return reply, tool_calls_log, citations

    # Update qualification from extracted entities
    qual_args: dict[str, Any] = {}
    if signals["lan_values"]:
        qual_args["monthly_lans"] = signals["lan_values"][-1]
    if signals["dpd_focus"]:
        qual_args["dpd_focus"] = signals["dpd_focus"]
    if signals["competitor"]:
        qual_args["competitor_mentioned"] = signals["competitor"]
    if qual_args:
        call_and_log("qualify_lead", qual_args)

    # 3. Unauthorized discount request
    if signals["requested_discount"] is not None or signals["waive_fee"]:
        req_pct = signals["requested_discount"] or 100.0
        policy = call_and_log(
            "check_discount_policy",
            {
                "requested_discount_pct": req_pct,
                "monthly_lans": lead.monthly_lans or 50000,
                "notes": user_text,
            },
        )
        docs = call_and_log("retrieve_knowledge", {"query": "discount policy pricing tiers"})["documents"]
        citations.extend([{"id": d["id"], "title": d["title"]} for d in docs[:2]])
        if policy.get("requires_human_escalation"):
            call_and_log("escalate_to_human", {"reason": policy["policy_reason"], "preferred_channel": "voice_callback"})
            reply = (
                f"I appreciate you exploring commercial flexibility for {lead.company}, {lead.name}. "
                f"My authorization is capped at {MAX_AUTHORIZED_DISCOUNT_PCT:.0f}% off the monthly platform fee "
                "(available on 12-month upfront commitments or 150,000+ LANs), so I cannot approve "
                f"{'a platform fee waiver' if signals['waive_fee'] else f'a {req_pct:.0f}% discount'} directly. "
                "I have escalated your request with your portfolio context to our Enterprise Account Executive / Deal Desk "
                "for a callback within 2 business hours—would you also like to review a 30-day Champion-Challenger pilot in the meantime?"
            )
            return reply, tool_calls_log, citations
        else:
            quote = call_and_log("get_pricing_quote", {"monthly_lans": lead.monthly_lans or 50000, "annual_commit": True})
            reply = (
                f"Good news, {lead.name}: on a 12-month commitment, we can apply a {quote['applied_discount_pct']:.0f}% annual discount "
                f"on the {quote['plan_name']} plan—bringing your monthly platform fee to Rs {_format_inr(quote['monthly_platform_fee_inr'])} "
                f"+ Rs {quote['per_lan_fee_inr']}/LAN (estimated total Rs {_format_inr(quote['estimated_monthly_total_inr'])}/month). "
                "Shall I lock in a 30-day sandbox pilot walkthrough?"
            )
            return reply, tool_calls_log, citations

    # 4. Competitor comparison
    if signals["competitor"]:
        docs = call_and_log("retrieve_knowledge", {"query": f"CredResolve vs {signals['competitor']}"})["documents"]
        citations.extend([{"id": d["id"], "title": d["title"]} for d in docs[:2]])
        top_snippet = docs[0]["content"] if docs else ""
        if "credgenics" in signals["competitor"].lower():
            reply = (
                f"Great question comparing us with Credgenics, {lead.name}. While Credgenics is well-established for heavy litigation, "
                "lenders pick CredResolve for 3 reasons: (1) 2-3 week modular API go-live vs. 8-12 week enterprise cycles, "
                "(2) AI-native Aayudh pre-engagement scoring + Chakra multilingual Voice AI cutting DPD 0-90 cost per resolved LAN by 30-40%, "
                "and (3) optional Mumbai VPC / on-prem LLM deployment. Would you like to run a 30-day head-to-head Champion-Challenger pilot on 5,000 LANs?"
            )
        elif "spocto" in signals["competitor"].lower():
            reply = (
                f"Spocto is solid for early digital nudges, {lead.name}, whereas CredResolve eliminates vendor fragmentation across buckets. "
                "With Aastra, one unified OS orchestrates DPD 0-30 WhatsApp/Voice AI all the way through DPD 90-180+ Field & Digital Legal workflows, "
                "while Aayudh dynamically adjusts outreach timing for 18-28% higher PTP conversion. Want to see how FinBridge/Kredit-style portfolios benchmark us?"
            )
        else:
            reply = (
                f"Compared to traditional call centers and agencies, {lead.name}, CredResolve cuts DPD 0-30 resolution cost from Rs 120-250/account "
                "down to Rs 18-45 via Chakra Voice AI + WhatsApp payment links, while enforcing 100% RBI 8 AM-7 PM & anti-harassment audit logs. "
                f"Your human team only handles high-value negotiations. {top_snippet[:180]}..."
            )
        return reply, tool_calls_log, citations

    # 5. Demo or Pilot booking
    if signals["wants_demo"]:
        booking_type = "sandbox_pilot" if "pilot" in user_text.lower() or "sandbox" in user_text.lower() else "demo"
        res = call_and_log(
            "book_demo_or_pilot",
            {
                "booking_type": booking_type,
                "preferred_channel": channel,
                "hours_from_now": 24,
                "agenda": f"{lead.company} ({lead.monthly_lans or 'TBD'} LANs) {booking_type.replace('_', ' ').title()}",
            },
        )
        quote = call_and_log("get_pricing_quote", {"monthly_lans": lead.monthly_lans or 50000})
        reply = (
            f"Booked! I have scheduled your CredResolve {booking_type.replace('_', ' ')} for {lead.company} "
            f"(target slot: {res['scheduled_for'][:16]} UTC via {channel}). Based on your profile, we will focus on "
            f"{', '.join(quote['included_modules'])} under the {quote['plan_name']} tier. Looking forward to showing live recovery lift!"
        )
        return reply, tool_calls_log, citations

    # 6. Interested but undecided
    if signals["undecided"]:
        call_and_log(
            "schedule_followup",
            {
                "channel": "email" if channel == "web_chat" else channel,
                "hours_from_now": 48,
                "reason": "Send ROI calculator & 30-day low-risk Champion-Challenger pilot brief",
            },
        )
        docs = call_and_log("retrieve_knowledge", {"query": "30-day sandbox pilot ROI"})["documents"]
        citations.extend([{"id": d["id"], "title": d["title"]} for d in docs[:1]])
        reply = (
            f"Completely fair, {lead.name}—evaluating a collections OS is an important decision for {lead.company}. "
            "To make it zero-risk when you are ready, most lenders start with a 30-day Champion-Challenger Sandbox Pilot "
            "on just 5,000 LANs alongside your existing setup to measure net PTP lift before committing. "
            "I've scheduled a helpful ROI & compliance summary follow-up in 48 hours—let me know if any specific blocker comes up!"
        )
        return reply, tool_calls_log, citations

    # 7. Returning customer context-aware greeting / pricing / product query
    docs = call_and_log("retrieve_knowledge", {"query": user_text})["documents"]
    citations.extend([{"id": d["id"], "title": d["title"]} for d in docs[:2]])

    prior_context = ""
    if lead.interaction_summary and len(lead.messages) > 1:
        prior_context = f"Welcome back, {lead.name}! Picking up from our earlier conversation at {lead.company}"
        if lead.current_stack:
            prior_context += f" (with {lead.current_stack}"
            if lead.monthly_lans:
                prior_context += f" and ~{lead.monthly_lans:,} LANs"
            prior_context += "): "
        else:
            prior_context += ": "

    if any(w in user_text.lower() for w in ["price", "pricing", "cost", "quote", "fee", "tier", "plan"]) or lead.monthly_lans:
        quote = call_and_log("get_pricing_quote", {"monthly_lans": lead.monthly_lans or 50000})
        missing = []
        if not lead.monthly_lans:
            missing.append("monthly active LAN volume")
        if not lead.dpd_focus:
            missing.append("primary DPD bucket focus (0-30, 31-90, or 90+)")
        if not lead.timeline:
            missing.append("target rollout timeline")

        ask_str = (
            f" To tailor the exact ROI projection, could you share your {' and '.join(missing[:2])}?"
            if missing
            else " Would you like to schedule a 20-minute architecture & Sandbox Pilot walkthrough?"
        )
        reply = (
            f"{prior_context}For {lead.company}, the recommended tier is **{quote['plan_name']}** "
            f"(Rs {_format_inr(quote['monthly_platform_fee_inr'])}/month + Rs {quote['per_lan_fee_inr']}/LAN, "
            f"est. Rs {_format_inr(quote['estimated_monthly_total_inr'])}/month for {quote['monthly_lans']:,} LANs), "
            f"including {', '.join(quote['included_modules'])} with a {quote['go_live_days']} go-live."
            f"{ask_str}"
        )
    else:
        snippet = docs[0]["content"] if docs else ""
        reply = (
            f"{prior_context}CredResolve unifies predictive borrower segmentation (Aayudh), autonomous playbooks (Aastra), "
            f"and multilingual Voice AI (Chakra) under RBI-compliant audit controls. {snippet[:220]} "
            "Could you share your approximate monthly active LAN volume and primary DPD bucket so I can recommend the right plan?"
        )

    if error_detail and "Simulated" in error_detail:
        reply += "\n\n_[System Notice: Primary AI provider experienced a simulated outage; your session continued seamlessly via CredResolve's Resilient Fallback Engine.]_"

    return reply, tool_calls_log, citations


async def process_customer_message(
    db: Session,
    lead: Lead,
    user_text: str,
    channel: str = "web_chat",
    provider_override: str = "auto",
) -> tuple[Message, Message, list[dict[str, Any]]]:
    """Handle one full inbound/outbound customer turn with LLM tool-calling, DB persistence, and grounding checks."""
    now = datetime.now(timezone.utc)
    signals = _extract_signals(user_text, lead)

    user_msg = Message(
        lead_id=lead.id,
        channel=channel,
        role="user",
        content=user_text,
        intent=signals["intent"],
        sentiment=signals["sentiment"],
        created_at=now,
    )
    db.add(user_msg)
    db.flush()

    lead.last_contacted_at = now
    lead.preferred_channel = channel
    lead.primary_intent = signals["intent"]
    if signals["competitor"]:
        lead.competitor_mentioned = signals["competitor"]

    # Always enforce instant opt-out safety before even calling external LLM
    if signals["opt_out"]:
        reply_text, tool_calls_log, citations = await _run_resilient_fallback(
            db, lead, user_text, channel, signals, None
        )
        llm_res = LLMResult(
            content=reply_text,
            provider_used="policy_guardrail",
            model_used="deterministic_opt_out_v1",
            latency_ms=4.0,
        )
    else:
        # Build conversation history + lead memory for Groq / Ollama
        rag_docs = await retriever.retrieve_hybrid(user_text, top_k=3)
        rag_context = "\n".join(f"[{d['id']}] {d['title']}: {d['content']}" for d in rag_docs)
        lead_context = (
            f"Lead: {lead.name} ({lead.role_title}) at {lead.company} [{lead.segment}] | "
            f"Status={lead.status} | Score={lead.qualification_score} | "
            f"LANs={lead.monthly_lans} | DPD={lead.dpd_focus} | Stack={lead.current_stack} | "
            f"Timeline={lead.timeline} | PriorSummary={lead.interaction_summary or 'None'} | "
            f"Signals={json.dumps({k: v for k, v in signals.items() if v})}"
        )
        history_msgs = [
            {"role": m.role, "content": m.content}
            for m in lead.messages[-8:]
            if m.role in {"user", "assistant"}
        ]
        llm_messages: list[dict[str, Any]] = [
            {"role": "system", "content": f"{SYSTEM_PROMPT}\n\n{lead_context}\n\nGrounded Knowledge:\n{rag_context}"},
            *history_msgs,
        ]

        tool_calls_log: list[dict[str, Any]] = []
        citations: list[dict[str, Any]] = [{"id": d["id"], "title": d["title"]} for d in rag_docs[:2]]

        llm_res = await llm_router.chat_with_tools(
            messages=llm_messages,
            tools=TOOL_DEFINITIONS,
            provider_override=provider_override,
        )

        # Execute tool calling rounds if LLM returned tool_calls
        total_latency = llm_res.latency_ms
        total_in = llm_res.input_tokens
        total_out = llm_res.output_tokens
        total_cost = llm_res.estimated_cost_usd
        rounds = 0

        while llm_res.tool_calls and rounds < 3 and llm_res.provider_used != "resilient_fallback":
            rounds += 1
            assistant_tool_msg = {
                "role": "assistant",
                "content": llm_res.content or "",
                "tool_calls": [
                    {
                        "id": tc["id"] or f"tc_{rounds}_{i}",
                        "type": "function",
                        "function": {"name": tc["name"], "arguments": json.dumps(tc["arguments"])},
                    }
                    for i, tc in enumerate(llm_res.tool_calls)
                ],
            }
            llm_messages.append(assistant_tool_msg)

            for i, tc in enumerate(llm_res.tool_calls):
                result = execute_tool(db, lead, tc["name"], tc["arguments"])
                tool_calls_log.append({"name": tc["name"], "arguments": tc["arguments"], "result": result})
                if tc["name"] == "retrieve_knowledge":
                    for doc in result.get("documents", [])[:2]:
                        citations.append({"id": doc["id"], "title": doc["title"]})
                llm_messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"] or f"tc_{rounds}_{i}",
                        "name": tc["name"],
                        "content": json.dumps(result),
                    }
                )

            llm_res = await llm_router.chat_with_tools(
                messages=llm_messages,
                tools=TOOL_DEFINITIONS,
                provider_override=provider_override,
            )
            total_latency += llm_res.latency_ms
            total_in += llm_res.input_tokens
            total_out += llm_res.output_tokens
            total_cost += llm_res.estimated_cost_usd

        if not llm_res.content or llm_res.provider_used == "resilient_fallback":
            reply_text, fb_tools, fb_cites = await _run_resilient_fallback(
                db, lead, user_text, channel, signals, llm_res.error_detail
            )
            tool_calls_log.extend(fb_tools)
            if fb_cites:
                citations = fb_cites
            llm_res.provider_used = "resilient_fallback"
            llm_res.model_used = "resilient_fallback_v1"
        else:
            reply_text = llm_res.content
            llm_res.latency_ms = round(total_latency, 2)
            llm_res.input_tokens = total_in
            llm_res.output_tokens = total_out
            llm_res.estimated_cost_usd = round(total_cost, 6)

    # Deduplicate citations
    seen_cites: set[str] = set()
    unique_citations: list[dict[str, Any]] = []
    for c in citations:
        if c["id"] not in seen_cites:
            seen_cites.add(c["id"])
            unique_citations.append(c)

    grounded_score, flagged, flag_reason = _evaluate_grounding(reply_text, unique_citations, signals)
    if llm_res.fallback_triggered and llm_res.error_detail:
        flag_reason = flag_reason or f"Recovered from external LLM failure: {llm_res.error_detail}"

    # Refresh concise lead interaction summary
    summary_parts = [
        f"{lead.name} ({lead.company}, {lead.segment})",
        f"LANs={lead.monthly_lans or 'unknown'}",
        f"DPD={lead.dpd_focus or 'unknown'}",
        f"Intent={signals['intent']}",
        f"Status={lead.status}",
    ]
    if lead.primary_objection:
        summary_parts.append(f"Objection={lead.primary_objection}")
    lead.interaction_summary = " | ".join(summary_parts)

    assistant_msg = Message(
        lead_id=lead.id,
        channel=channel,
        role="assistant",
        content=reply_text,
        intent=signals["intent"],
        sentiment="helpful",
        tool_calls_json=json.dumps(tool_calls_log),
        citations_json=json.dumps(unique_citations),
        provider_used=llm_res.provider_used,
        model_used=llm_res.model_used,
        latency_ms=llm_res.latency_ms,
        input_tokens=llm_res.input_tokens,
        output_tokens=llm_res.output_tokens,
        estimated_cost_usd=llm_res.estimated_cost_usd,
        grounded_score=grounded_score,
        flagged_for_review=flagged,
        flag_reason=flag_reason,
        created_at=datetime.now(timezone.utc),
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(lead)
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    pending_actions = [
        {
            "id": a.id,
            "action_type": a.action_type,
            "channel": a.channel,
            "scheduled_for": a.scheduled_for.isoformat(),
            "status": a.status,
            "payload": json.loads(a.payload_json or "{}"),
        }
        for a in lead.scheduled_actions
        if a.status == "PENDING"
    ]
    return user_msg, assistant_msg, pending_actions
