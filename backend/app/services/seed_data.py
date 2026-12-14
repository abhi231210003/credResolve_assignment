import json
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.database import Lead, Message, ScheduledAction


def seed_initial_data(db: Session) -> None:
    """Populate realistic synthetic B2B lender leads if the database is empty."""
    if db.query(Lead).count() > 0:
        return

    now = datetime.now(timezone.utc)

    leads = [
        Lead(
            id="lead-finbridge",
            name="Aarav Mehta",
            email="aarav.mehta@finbridge-nbfc.example",
            phone="+91-9811001122",
            company="FinBridge Capital NBFC",
            segment="NBFC",
            role_title="VP Collections & Risk",
            monthly_lans=120000,
            dpd_focus="DPD 0-60",
            current_stack="In-house Call Center + Finflux LMS",
            timeline="Within 30 days",
            status="ENGAGED",
            qualification_score=74,
            recommended_plan="Growth NBFC",
            recommended_modules_json=json.dumps(["Aayudh", "Aastra", "Chakra"]),
            disposition="Active Evaluation - Pricing & ROI",
            primary_intent="product_inquiry",
            primary_objection="Concerned about LMS migration timeline and telecaller displacement",
            preferred_channel="web_chat",
            followup_count=1,
            last_contacted_at=now - timedelta(hours=26),
            next_followup_at=now - timedelta(hours=1),
            interaction_summary=(
                "Aarav (VP Collections at FinBridge, 120k active LANs, DPD 0-60) previously asked about "
                "Chakra Hindi/Marathi Voice AI and Finflux webhook setup. Expressed concern about Go-Live timeline."
            ),
        ),
        Lead(
            id="lead-kreditpulse",
            name="Priya Nair",
            email="priya.nair@kreditpulse.example",
            phone="+91-9822003344",
            company="KreditPulse Fintech",
            segment="Fintech",
            role_title="Head of Credit Operations",
            monthly_lans=42000,
            dpd_focus="DPD 0-30",
            current_stack="Spocto + Razorpay Links",
            timeline="Q2 Rollout (60 days)",
            status="NURTURE",
            qualification_score=62,
            recommended_plan="Starter Fintech",
            recommended_modules_json=json.dumps(["Aastra", "Chakra"]),
            disposition="Interested - Undecided",
            primary_intent="competitor_comparison",
            primary_objection="Already using Spocto for early digital nudges; unsure about switching cost",
            competitor_mentioned="Spocto",
            preferred_channel="whatsapp",
            followup_count=1,
            last_contacted_at=now - timedelta(hours=50),
            next_followup_at=now - timedelta(hours=2),
            interaction_summary=(
                "Priya runs 42k unsecured personal loan LANs on Spocto. Interested in unified DPD 0-90 "
                "handoffs but undecided on timing before Q2."
            ),
        ),
        Lead(
            id="lead-suraksha-arc",
            name="Vikramaditya Rao",
            email="v.rao@suraksha-arc.example",
            phone="+91-9833005566",
            company="Suraksha Asset Reconstruction Co.",
            segment="ARC",
            role_title="Chief Recovery Officer",
            monthly_lans=340000,
            dpd_focus="DPD 90-180+ & Legal",
            current_stack="Credgenics + Regional Field Agencies",
            timeline="Immediate Pilot",
            status="DEMO_BOOKED",
            qualification_score=91,
            recommended_plan="Enterprise Bank / ARC",
            recommended_modules_json=json.dumps(["Aayudh", "Aastra", "Field App", "Digital Legal Suite"]),
            disposition="Demo Scheduled - Enterprise Pilot",
            primary_intent="demo_booking",
            competitor_mentioned="Credgenics",
            preferred_channel="email",
            followup_count=0,
            last_contacted_at=now - timedelta(hours=4),
            interaction_summary=(
                "High-intent ARC with 340k written-off & 90+ DPD accounts. Comparing CredResolve Digital Legal "
                "Suite and Mumbai VPC deployment against Credgenics. Sandbox pilot call booked."
            ),
        ),
        Lead(
            id="lead-novamoney",
            name="Rohan Kulkarni",
            email="rohan@novamoney.example",
            phone="+91-9844007788",
            company="NovaMoney Microfinance",
            segment="NBFC",
            role_title="Operations Lead",
            monthly_lans=18000,
            dpd_focus="DPD 1-90",
            current_stack="Manual Excel + WhatsApp Business",
            timeline="Exploring",
            status="OPTED_OUT",
            qualification_score=30,
            disposition="Opted Out - DND Requested",
            primary_intent="opt_out",
            preferred_channel="email",
            opt_out=True,
            opt_out_reason="Requested no further outreach until next fiscal year",
            last_contacted_at=now - timedelta(days=3),
            interaction_summary="Lead explicitly opted out of further automated messages. Suppressed across all channels.",
        ),
        Lead(
            id="lead-induspeak",
            name="Neha Kapoor",
            email="neha.kapoor@induspeakbank.example",
            phone="+91-9855009900",
            company="IndusPeak Small Finance Bank",
            segment="Bank",
            role_title="SVP Retail Collections",
            monthly_lans=520000,
            dpd_focus="Full Curve (DPD 0-180+)",
            current_stack="Nucleus FinnOne + Legacy Dialer",
            timeline="45 days",
            status="ESCALATED",
            qualification_score=88,
            recommended_plan="Enterprise Bank / ARC",
            recommended_modules_json=json.dumps(["Aayudh", "Aastra", "Chakra", "Field App"]),
            disposition="Escalated to Enterprise AE (Custom Commercials)",
            primary_intent="discount_request",
            primary_objection="Requested 25% platform fee discount and custom SLA penalty terms",
            preferred_channel="voice_callback",
            escalated_to_human=True,
            escalation_reason="Requested 25% discount (exceeds 10% AI authorization limit)",
            last_contacted_at=now - timedelta(hours=12),
            interaction_summary=(
                "Tier-1 SFB with 520k LANs. AI declined 25% discount per policy and escalated to Enterprise AE "
                "with full portfolio brief."
            ),
        ),
        Lead(
            id="lead-zenith-lending",
            name="Siddharth Verma",
            email="siddharth@zenithlending.example",
            phone="+91-9866001234",
            company="Zenith MSME Lending",
            segment="NBFC",
            role_title="Collections Manager",
            monthly_lans=25000,
            dpd_focus="DPD 0-30",
            current_stack="Regional Agencies",
            timeline="Unknown",
            status="CLOSED_LOST",
            qualification_score=28,
            disposition="Closed Lost - Budget Freeze",
            primary_intent="pricing_inquiry",
            primary_objection="Annual budget frozen; cannot afford minimum SaaS fee",
            lost_reason="Budget freeze for FY26; portfolio too small for Enterprise tier",
            preferred_channel="email",
            followup_count=3,
            last_contacted_at=now - timedelta(days=5),
            interaction_summary="Completed 3 follow-ups; closed lost due to Q4 budget freeze.",
        ),
    ]

    db.add_all(leads)
    db.flush()

    # Seed historical messages for FinBridge (returning customer scenario!)
    seed_messages = [
        Message(
            lead_id="lead-finbridge",
            channel="web_chat",
            role="user",
            content="Hi, we have around 120,000 active loan accounts at FinBridge NBFC and struggle with DPD 0-60 contact rates.",
            intent="product_inquiry",
            sentiment="positive",
            created_at=now - timedelta(hours=26, minutes=10),
        ),
        Message(
            lead_id="lead-finbridge",
            channel="web_chat",
            role="assistant",
            content=(
                "Welcome to CredResolve, Aarav! For 120,000 active LANs in DPD 0-60, our Growth NBFC plan "
                "(Rs 1,80,000/month + Rs 3.25/LAN) pairs Aayudh predictive segmentation with Chakra Multilingual Voice AI "
                "and Aastra playbooks to lift contact rates by 22-35%. Which LMS are you currently running?"
            ),
            intent="product_recommendation",
            sentiment="helpful",
            citations_json=json.dumps([{"id": "mod_aayudh", "title": "Aayudh — Predictive Strategy"}, {"id": "pricing_tiers", "title": "CredResolve Commercial Pricing Tiers (INR)"}]),
            provider_used="groq",
            model_used="llama-3.3-70b-versatile",
            latency_ms=420.0,
            input_tokens=610,
            output_tokens=145,
            estimated_cost_usd=0.00048,
            grounded_score=0.98,
            created_at=now - timedelta(hours=26, minutes=9),
        ),
        Message(
            lead_id="lead-finbridge",
            channel="web_chat",
            role="user",
            content="We use Finflux LMS and have an in-house team of 40 telecallers. We worry integration will take months.",
            intent="objection_integration",
            sentiment="neutral",
            created_at=now - timedelta(hours=26, minutes=5),
        ),
        Message(
            lead_id="lead-finbridge",
            channel="web_chat",
            role="assistant",
            content=(
                "Finflux integrates natively via our REST webhooks or daily SFTP sync in 2-3 weeks—not months. "
                "Better yet, CredResolve augments your 40 telecallers: Chakra handles high-volume DPD 0-30 Hindi/Marathi "
                "reminders at Rs 18-45 per resolved account so your human team focuses purely on complex DPD 31-60 negotiations."
            ),
            intent="objection_handling",
            sentiment="helpful",
            citations_json=json.dumps([{"id": "integration_pilot", "title": "Integration, Security & 30-Day Sandbox Pilot Process"}]),
            provider_used="groq",
            model_used="llama-3.3-70b-versatile",
            latency_ms=395.0,
            input_tokens=720,
            output_tokens=150,
            estimated_cost_usd=0.00054,
            grounded_score=0.97,
            created_at=now - timedelta(hours=26, minutes=4),
        ),
    ]
    db.add_all(seed_messages)

    seed_actions = [
        ScheduledAction(
            lead_id="lead-suraksha-arc",
            action_type="demo_booking",
            channel="email",
            scheduled_for=now + timedelta(days=1, hours=2),
            status="PENDING",
            payload_json=json.dumps({"agenda": "30-Day Champion-Challenger Pilot & Digital Legal Suite Walkthrough"}),
        ),
        ScheduledAction(
            lead_id="lead-induspeak",
            action_type="human_escalation",
            channel="voice_callback",
            scheduled_for=now + timedelta(hours=2),
            status="PENDING",
            payload_json=json.dumps({"reason": "25% discount request requires Enterprise AE Deal Desk approval"}),
        ),
    ]
    db.add_all(seed_actions)
    db.commit()
