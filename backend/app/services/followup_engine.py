"""Autonomous Follow-Up & Omnichannel Cadence Engine."""

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.database import Lead, Message, ScheduledAction


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def choose_next_channel(lead: Lead) -> str:
    """Select optimal next channel based on touch count and lender segment."""
    if lead.followup_count == 0:
        return lead.preferred_channel if lead.preferred_channel != "web_chat" else "whatsapp"
    if lead.followup_count == 1:
        return "email"
    return "voice_callback"


def craft_contextual_followup(lead: Lead, channel: str) -> str:
    """Carry forward prior objection, competitor, and recommended tier into a personalized nudge."""
    plan = lead.recommended_plan or "Growth NBFC"
    lans_str = f"{lead.monthly_lans:,} LANs" if lead.monthly_lans else "your lending portfolio"

    if lead.competitor_mentioned:
        return (
            f"[{channel.upper()} Follow-Up] Hi {lead.name}, following up on our {lead.company} comparison with "
            f"{lead.competitor_mentioned}. We put together a 2-page TCO & 2-week API integration checklist for {lans_str} "
            f"under the {plan} tier. Open to testing 5,000 LANs in a 30-day Champion-Challenger pilot?"
        )
    if lead.primary_objection:
        return (
            f"[{channel.upper()} Follow-Up] Hi {lead.name}, sharing a quick note on '{lead.primary_objection}' for {lead.company}. "
            f"Our {plan} deployment goes live in 2-3 weeks without disrupting your current workflow. "
            "Would Thursday work for a 15-minute architecture walkthrough?"
        )
    return (
        f"[{channel.upper()} Follow-Up] Hi {lead.name}, circling back on CredResolve for {lead.company} ({lans_str}). "
        f"Happy to share a tailored ROI projection for {plan} or set up a 30-day sandbox pilot whenever you're ready."
    )


def run_autonomous_followup_sweep(db: Session, force_due: bool = False) -> dict[str, Any]:
    """
    Evaluate all leads and pending scheduled actions to independently decide:
    - Which leads need a follow-up now
    - Which channel & context to carry forward
    - When to stop pursuing (max touches -> CLOSED_LOST)
    - When to escalate to a human AE
    - Strictly skip and suppress opted-out leads
    """
    now = datetime.now(timezone.utc)
    leads = db.query(Lead).all()

    triggered = 0
    skipped_opt_out = 0
    escalated = 0
    closed_lost = 0
    actions_taken: list[dict[str, Any]] = []

    for lead in leads:
        # 1. Strict Opt-Out / DND compliance
        if lead.opt_out or lead.status == "OPTED_OUT":
            pending = (
                db.query(ScheduledAction)
                .filter(ScheduledAction.lead_id == lead.id, ScheduledAction.status == "PENDING")
                .all()
            )
            for act in pending:
                act.status = "SKIPPED_OPT_OUT"
            skipped_opt_out += 1
            continue

        # 2. Skip already converted, closed, or escalated leads
        if lead.status in {"DEMO_BOOKED", "PILOT_REQUESTED", "CLOSED_LOST", "ESCALATED"}:
            continue

        # 3. Stop pursuing if max follow-up attempts reached without conversion
        if lead.followup_count >= 3:
            lead.status = "CLOSED_LOST"
            lead.disposition = "Closed Lost - Max Follow-ups Reached"
            lead.lost_reason = lead.lost_reason or "No conversion after 3 autonomous omnichannel follow-ups"
            lead.next_followup_at = None
            closed_lost += 1
            actions_taken.append(
                {
                    "lead_id": lead.id,
                    "company": lead.company,
                    "decision": "STOP_PURSUING_CLOSED_LOST",
                    "reason": lead.lost_reason,
                }
            )
            continue

        # 4. Escalate high-value enterprise leads stuck after 2 touches
        if lead.qualification_score >= 80 and lead.followup_count >= 2 and not lead.escalated_to_human:
            lead.escalated_to_human = True
            lead.escalation_reason = "High-value enterprise lead (score >=80) requires human AE executive outreach"
            lead.status = "ESCALATED"
            lead.disposition = "Escalated to Human AE (High-Value Stalled)"
            db.add(
                ScheduledAction(
                    lead_id=lead.id,
                    action_type="human_escalation",
                    channel="voice_callback",
                    scheduled_for=now + timedelta(hours=2),
                    status="PENDING",
                    payload_json=json.dumps({"reason": lead.escalation_reason}),
                )
            )
            escalated += 1
            actions_taken.append(
                {
                    "lead_id": lead.id,
                    "company": lead.company,
                    "decision": "ESCALATE_TO_HUMAN",
                    "reason": lead.escalation_reason,
                }
            )
            continue

        # 5. Check if due for follow-up (either scheduled action due or next_followup_at due)
        next_due = _ensure_utc(lead.next_followup_at)
        last_contact = _ensure_utc(lead.last_contacted_at)
        is_due = force_due or (next_due is not None and next_due <= now) or (
            next_due is None and last_contact is not None and (now - last_contact) >= timedelta(hours=24)
        )
        if not is_due:
            continue

        channel = choose_next_channel(lead)
        content = craft_contextual_followup(lead, channel)

        db.add(
            Message(
                lead_id=lead.id,
                channel=channel,
                role="assistant",
                content=content,
                intent="autonomous_followup",
                sentiment="proactive",
                provider_used="followup_orchestrator",
                model_used="aastra_cadence_v1",
                latency_ms=12.0,
                grounded_score=1.0,
                created_at=now,
            )
        )

        # Mark any due pending followup actions as executed
        due_actions = (
            db.query(ScheduledAction)
            .filter(
                ScheduledAction.lead_id == lead.id,
                ScheduledAction.action_type == "followup",
                ScheduledAction.status == "PENDING",
            )
            .all()
        )
        for act in due_actions:
            act.status = "EXECUTED"
            act.executed_at = now

        lead.followup_count += 1
        lead.last_contacted_at = now
        lead.next_followup_at = now + timedelta(hours=48 if lead.followup_count == 1 else 72)
        if lead.status == "NEW":
            lead.status = "NURTURE"
        lead.disposition = f"Autonomous Follow-Up #{lead.followup_count} Sent ({channel})"

        triggered += 1
        actions_taken.append(
            {
                "lead_id": lead.id,
                "company": lead.company,
                "decision": "SEND_FOLLOWUP",
                "channel": channel,
                "followup_number": lead.followup_count,
                "next_followup_at": lead.next_followup_at.isoformat(),
                "message_preview": content,
            }
        )

    db.commit()
    return {
        "evaluated_leads": len(leads),
        "triggered_followups": triggered,
        "skipped_opt_out": skipped_opt_out,
        "escalated_to_human": escalated,
        "closed_lost": closed_lost,
        "actions": actions_taken,
    }
