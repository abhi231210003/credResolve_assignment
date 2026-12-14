"""Automated Reporting, Funnel Analytics, and Daily Management Intelligence Layer."""

import json
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.database import DailyReport, Lead, Message, ScheduledAction


def compute_analytics(db: Session) -> dict[str, Any]:
    leads = db.query(Lead).all()
    messages = db.query(Message).all()
    actions = db.query(ScheduledAction).all()

    total_leads = len(leads)
    status_counts = Counter(l.status for l in leads)
    segment_counts = Counter(l.segment for l in leads)
    intent_counts = Counter(l.primary_intent for l in leads if l.primary_intent)
    competitor_counts = Counter(l.competitor_mentioned for l in leads if l.competitor_mentioned)

    # Product module demand
    module_counts: Counter[str] = Counter()
    plan_counts: Counter[str] = Counter()
    objections: list[dict[str, str]] = []
    lost_reasons: list[dict[str, str]] = []
    followup_recommendations: list[dict[str, Any]] = []

    for l in leads:
        try:
            mods = json.loads(l.recommended_modules_json or "[]")
        except json.JSONDecodeError:
            mods = []
        for m in mods:
            module_counts[m] += 1
        if l.recommended_plan:
            plan_counts[l.recommended_plan] += 1
        if l.primary_objection:
            objections.append({"company": l.company, "objection": l.primary_objection, "status": l.status})
        if l.status == "CLOSED_LOST" and l.lost_reason:
            lost_reasons.append({"company": l.company, "reason": l.lost_reason})
        if not l.opt_out and l.status in {"ENGAGED", "NURTURE", "QUALIFIED"}:
            followup_recommendations.append(
                {
                    "lead_id": l.id,
                    "company": l.company,
                    "status": l.status,
                    "score": l.qualification_score,
                    "recommended_channel": l.preferred_channel,
                    "followup_count": l.followup_count,
                    "next_step": (
                        "Offer 30-day Champion-Challenger Sandbox Pilot"
                        if l.qualification_score >= 65
                        else "Send ROI & RBI compliance brief"
                    ),
                }
            )

    converted_statuses = {"DEMO_BOOKED", "PILOT_REQUESTED"}
    converted_count = sum(1 for l in leads if l.status in converted_statuses)
    qualified_count = sum(1 for l in leads if l.qualification_score >= 65)
    conversion_rate_pct = round((converted_count / total_leads) * 100, 1) if total_leads else 0.0
    qualification_rate_pct = round((qualified_count / total_leads) * 100, 1) if total_leads else 0.0

    # AI performance, latency, cost & grounding metrics
    assistant_msgs = [m for m in messages if m.role == "assistant"]
    latencies = [m.latency_ms for m in assistant_msgs if m.latency_ms > 0]
    avg_latency_ms = round(sum(latencies) / len(latencies), 1) if latencies else 0.0
    sorted_lat = sorted(latencies)
    p95_latency_ms = round(sorted_lat[int(0.95 * (len(sorted_lat) - 1))], 1) if sorted_lat else 0.0

    total_cost_usd = round(sum(m.estimated_cost_usd for m in assistant_msgs), 6)
    cost_per_interaction_usd = round(total_cost_usd / len(assistant_msgs), 6) if assistant_msgs else 0.0
    cost_per_conversion_usd = round(total_cost_usd / converted_count, 6) if converted_count else total_cost_usd

    avg_grounded = (
        round(sum(m.grounded_score for m in assistant_msgs) / len(assistant_msgs), 3)
        if assistant_msgs
        else 1.0
    )
    flagged_msgs = [
        {
            "message_id": m.id,
            "lead_id": m.lead_id,
            "reason": m.flag_reason,
            "grounded_score": m.grounded_score,
            "provider": m.provider_used,
            "preview": m.content[:140],
        }
        for m in assistant_msgs
        if m.flagged_for_review or (m.flag_reason and "Recovered" in m.flag_reason)
    ]

    provider_breakdown = Counter(m.provider_used or "unknown" for m in assistant_msgs)

    lead_summaries = [
        {
            "lead_id": l.id,
            "name": l.name,
            "company": l.company,
            "segment": l.segment,
            "status": l.status,
            "disposition": l.disposition,
            "qualification_score": l.qualification_score,
            "recommended_plan": l.recommended_plan,
            "opt_out": l.opt_out,
            "escalated_to_human": l.escalated_to_human,
            "summary": l.interaction_summary,
        }
        for l in leads
    ]

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "funnel": {
            "total_leads": total_leads,
            "qualified_leads": qualified_count,
            "converted_leads": converted_count,
            "escalated_leads": status_counts.get("ESCALATED", 0),
            "opted_out_leads": status_counts.get("OPTED_OUT", 0),
            "closed_lost_leads": status_counts.get("CLOSED_LOST", 0),
            "qualification_rate_pct": qualification_rate_pct,
            "conversion_rate_pct": conversion_rate_pct,
            "status_breakdown": dict(status_counts),
            "segment_breakdown": dict(segment_counts),
        },
        "demand": {
            "product_modules": dict(module_counts),
            "pricing_plans": dict(plan_counts),
            "top_intents": dict(intent_counts),
            "competitors_mentioned": dict(competitor_counts),
        },
        "objections": objections,
        "lost_sales": lost_reasons,
        "followup_recommendations": followup_recommendations,
        "pending_scheduled_actions": sum(1 for a in actions if a.status == "PENDING"),
        "ai_telemetry": {
            "total_assistant_turns": len(assistant_msgs),
            "avg_latency_ms": avg_latency_ms,
            "p95_latency_ms": p95_latency_ms,
            "total_cost_usd": total_cost_usd,
            "cost_per_interaction_usd": cost_per_interaction_usd,
            "cost_per_conversion_usd": cost_per_conversion_usd,
            "avg_grounded_score": avg_grounded,
            "provider_breakdown": dict(provider_breakdown),
            "review_queue": flagged_msgs,
        },
        "lead_summaries": lead_summaries,
    }


def generate_daily_management_report(db: Session, generated_by: str = "automated_scheduler") -> DailyReport:
    """Synthesize patterns, risks, bottlenecks, and recommended actions into a persistent Daily Management Report."""
    analytics = compute_analytics(db)
    funnel = analytics["funnel"]
    demand = analytics["demand"]
    telemetry = analytics["ai_telemetry"]
    now = datetime.now(timezone.utc)
    report_date = now.strftime("%Y-%m-%d")

    recommendations: list[str] = []

    if demand["competitors_mentioned"]:
        top_comp = max(demand["competitors_mentioned"], key=demand["competitors_mentioned"].get)
        recommendations.append(
            f"Competitor Pressure ({top_comp}): Deploy a 1-page Champion-Challenger 30-day pilot benchmark deck "
            f"highlighting CredResolve's 2-3 week API integration vs legacy 8-12 week rollouts."
        )
    if funnel["escalated_leads"] > 0:
        recommendations.append(
            f"Commercial Escalations ({funnel['escalated_leads']} enterprise leads): Pre-approve a structured "
            "volume-tiered discount slab (12-15% for >300k LANs on 24-month commits) for Deal Desk to close faster."
        )
    if funnel["opted_out_leads"] > 0:
        recommendations.append(
            f"DND/Opt-out Hygiene ({funnel['opted_out_leads']} suppressed): Audit initial cold outreach messaging "
            "for smaller MFIs (<25k LANs) where Starter pricing may feel steep."
        )
    if telemetry["review_queue"]:
        recommendations.append(
            f"AI Reliability Alert: {len(telemetry['review_queue'])} interaction(s) flagged for review/failover recovery—inspect "
            "Evaluation Review Queue to harden prompt/retrieval rules."
        )
    if not recommendations:
        recommendations.append("Pipeline healthy; continue automated 48-hour Sandbox Pilot nurture cadence on ENGAGED leads.")

    top_module = (
        max(demand["product_modules"], key=demand["product_modules"].get)
        if demand["product_modules"]
        else "Aayudh / Chakra"
    )

    md_lines = [
        f"# CredResolve AI Sales Agent — Daily Management Report ({report_date})",
        "",
        "## 1. Executive Funnel Snapshot",
        f"- **Total Active Leads:** {funnel['total_leads']}",
        f"- **Qualification Rate:** {funnel['qualification_rate_pct']}% ({funnel['qualified_leads']} qualified)",
        f"- **Conversion Rate (Demo / Sandbox Pilot):** {funnel['conversion_rate_pct']}% ({funnel['converted_leads']} converted)",
        f"- **Human AE Escalations:** {funnel['escalated_leads']} | **Opt-Outs (DND):** {funnel['opted_out_leads']} | **Closed Lost:** {funnel['closed_lost_leads']}",
        "",
        "## 2. Product Demand & Competitive Signals",
        f"- **Highest-Demand Module:** {top_module}",
        f"- **Module Breakdown:** {json.dumps(demand['product_modules'])}",
        f"- **Competitors Encountered:** {json.dumps(demand['competitors_mentioned'])}",
        "",
        "## 3. AI Performance, Latency & Unit Economics",
        f"- **Assistant Turns Processed:** {telemetry['total_assistant_turns']}",
        f"- **Latency:** Avg {telemetry['avg_latency_ms']} ms | P95 {telemetry['p95_latency_ms']} ms",
        f"- **Grounding Score:** {telemetry['avg_grounded_score']} (1.0 = fully grounded)",
        f"- **Estimated LLM Spend:** ${telemetry['total_cost_usd']:.6f} total (${telemetry['cost_per_interaction_usd']:.6f}/turn)",
        "",
        "## 4. Key Objections & Lost-Sale Patterns",
    ]
    for obj in analytics["objections"][:5]:
        md_lines.append(f"- **{obj['company']}** ({obj['status']}): {obj['objection']}")
    for lost in analytics["lost_sales"][:5]:
        md_lines.append(f"- **Lost — {lost['company']}:** {lost['reason']}")

    md_lines.append("")
    md_lines.append("## 5. Actionable Management Recommendations")
    for idx, rec in enumerate(recommendations, 1):
        md_lines.append(f"{idx}. {rec}")

    report = DailyReport(
        report_date=report_date,
        summary_markdown="\n".join(md_lines),
        metrics_json=json.dumps(analytics),
        recommendations_json=json.dumps(recommendations),
        generated_by=generated_by,
        created_at=now,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
