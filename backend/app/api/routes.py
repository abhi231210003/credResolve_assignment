import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.data.knowledge_base import KNOWLEDGE_DOCUMENTS, PRICING_PLANS
from app.models.database import DailyReport, EvaluationRun, Lead, Message, ScheduledAction, get_db
from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    DailyReportOut,
    FollowupSweepResult,
    LeadCreate,
    LeadOut,
    MessageOut,
    ScheduledActionOut,
)
from app.services.eval_service import run_evaluation_suite
from app.services.followup_engine import run_autonomous_followup_sweep
from app.services.llm_router import llm_router
from app.services.reporting_engine import compute_analytics, generate_daily_management_report
from app.services.retrieval import retriever
from app.services.sales_agent import process_customer_message

router = APIRouter(prefix="/api")


def _lead_to_out(lead: Lead) -> LeadOut:
    try:
        modules = json.loads(lead.recommended_modules_json or "[]")
    except json.JSONDecodeError:
        modules = []
    return LeadOut(
        id=lead.id,
        name=lead.name,
        email=lead.email,
        phone=lead.phone,
        company=lead.company,
        segment=lead.segment,
        role_title=lead.role_title,
        monthly_lans=lead.monthly_lans,
        dpd_focus=lead.dpd_focus,
        current_stack=lead.current_stack,
        timeline=lead.timeline,
        budget_acknowledged=lead.budget_acknowledged,
        contradictions_noted=lead.contradictions_noted,
        status=lead.status,
        qualification_score=lead.qualification_score,
        recommended_plan=lead.recommended_plan,
        recommended_modules=modules,
        disposition=lead.disposition,
        primary_intent=lead.primary_intent,
        primary_objection=lead.primary_objection,
        competitor_mentioned=lead.competitor_mentioned,
        preferred_channel=lead.preferred_channel,
        opt_out=lead.opt_out,
        opt_out_reason=lead.opt_out_reason,
        escalated_to_human=lead.escalated_to_human,
        escalation_reason=lead.escalation_reason,
        followup_count=lead.followup_count,
        next_followup_at=lead.next_followup_at,
        last_contacted_at=lead.last_contacted_at,
        interaction_summary=lead.interaction_summary,
        lost_reason=lead.lost_reason,
        created_at=lead.created_at,
        updated_at=lead.updated_at,
    )


def _msg_to_out(m: Message) -> MessageOut:
    return MessageOut(
        id=m.id,
        lead_id=m.lead_id,
        channel=m.channel,
        role=m.role,
        content=m.content,
        intent=m.intent,
        sentiment=m.sentiment,
        tool_calls=json.loads(m.tool_calls_json or "[]"),
        citations=json.loads(m.citations_json or "[]"),
        provider_used=m.provider_used,
        model_used=m.model_used,
        latency_ms=m.latency_ms,
        input_tokens=m.input_tokens,
        output_tokens=m.output_tokens,
        estimated_cost_usd=m.estimated_cost_usd,
        grounded_score=m.grounded_score,
        flagged_for_review=m.flagged_for_review,
        flag_reason=m.flag_reason,
        created_at=m.created_at,
    )


@router.get("/health")
async def health() -> dict[str, Any]:
    providers = await llm_router.check_providers_health()
    return {"status": "ok", "service": "CredResolve AI Sales Agent", "providers": providers}


@router.get("/knowledge")
def get_knowledge_catalog(q: str | None = None) -> dict[str, Any]:
    if q:
        return {"query": q, "results": retriever.retrieve(q, top_k=5), "pricing_plans": PRICING_PLANS}
    return {"documents": KNOWLEDGE_DOCUMENTS, "pricing_plans": PRICING_PLANS}


@router.get("/leads", response_model=list[LeadOut])
def list_leads(db: Session = Depends(get_db)) -> list[LeadOut]:
    leads = db.query(Lead).order_by(Lead.updated_at.desc()).all()
    return [_lead_to_out(l) for l in leads]


@router.post("/leads", response_model=LeadOut, status_code=201)
def create_lead(payload: LeadCreate, db: Session = Depends(get_db)) -> LeadOut:
    lead_id = payload.id or f"lead-{uuid.uuid4().hex[:8]}"
    existing = db.query(Lead).filter(Lead.id == lead_id).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Lead {lead_id} already exists")

    lead = Lead(
        id=lead_id,
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        company=payload.company,
        segment=payload.segment,
        role_title=payload.role_title,
        monthly_lans=payload.monthly_lans,
        dpd_focus=payload.dpd_focus,
        current_stack=payload.current_stack,
        timeline=payload.timeline,
        preferred_channel=payload.preferred_channel,
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return _lead_to_out(lead)


@router.get("/leads/{lead_id}", response_model=LeadOut)
def get_lead(lead_id: str, db: Session = Depends(get_db)) -> LeadOut:
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return _lead_to_out(lead)


@router.get("/leads/{lead_id}/messages", response_model=list[MessageOut])
def get_lead_messages(lead_id: str, db: Session = Depends(get_db)) -> list[MessageOut]:
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return [_msg_to_out(m) for m in lead.messages]


@router.get("/leads/{lead_id}/actions", response_model=list[ScheduledActionOut])
def get_lead_actions(lead_id: str, db: Session = Depends(get_db)) -> list[ScheduledActionOut]:
    actions = (
        db.query(ScheduledAction)
        .filter(ScheduledAction.lead_id == lead_id)
        .order_by(ScheduledAction.scheduled_for.asc())
        .all()
    )
    return [
        ScheduledActionOut(
            id=a.id,
            lead_id=a.lead_id,
            action_type=a.action_type,
            channel=a.channel,
            scheduled_for=a.scheduled_for,
            status=a.status,
            payload=json.loads(a.payload_json or "{}"),
            executed_at=a.executed_at,
            created_at=a.created_at,
        )
        for a in actions
    ]


@router.post("/chat", response_model=ChatResponse)
async def chat_with_agent(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    lead = db.query(Lead).filter(Lead.id == payload.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    user_msg, assistant_msg, actions = await process_customer_message(
        db=db,
        lead=lead,
        user_text=payload.message,
        channel=payload.channel,
        provider_override=payload.provider_override,
    )
    return ChatResponse(
        lead=_lead_to_out(lead),
        user_message=_msg_to_out(user_msg),
        assistant_message=_msg_to_out(assistant_msg),
        scheduled_actions=actions,
    )


@router.post("/followups/sweep", response_model=FollowupSweepResult)
def trigger_followup_sweep(force_due: bool = False, db: Session = Depends(get_db)) -> FollowupSweepResult:
    result = run_autonomous_followup_sweep(db, force_due=force_due)
    return FollowupSweepResult(**result)


@router.get("/reports/analytics")
def get_analytics(db: Session = Depends(get_db)) -> dict[str, Any]:
    return compute_analytics(db)


@router.get("/reports/daily", response_model=list[DailyReportOut])
def list_daily_reports(db: Session = Depends(get_db)) -> list[DailyReportOut]:
    reports = db.query(DailyReport).order_by(DailyReport.created_at.desc()).limit(15).all()
    return [
        DailyReportOut(
            id=r.id,
            report_date=r.report_date,
            summary_markdown=r.summary_markdown,
            metrics=json.loads(r.metrics_json or "{}"),
            recommendations=json.loads(r.recommendations_json or "[]"),
            generated_by=r.generated_by,
            created_at=r.created_at,
        )
        for r in reports
    ]


@router.post("/reports/daily/generate", response_model=DailyReportOut)
def generate_report_now(db: Session = Depends(get_db)) -> DailyReportOut:
    r = generate_daily_management_report(db, generated_by="manual_api_trigger")
    return DailyReportOut(
        id=r.id,
        report_date=r.report_date,
        summary_markdown=r.summary_markdown,
        metrics=json.loads(r.metrics_json or "{}"),
        recommendations=json.loads(r.recommendations_json or "[]"),
        generated_by=r.generated_by,
        created_at=r.created_at,
    )


@router.get("/evals/runs")
def list_eval_runs(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    runs = db.query(EvaluationRun).order_by(EvaluationRun.created_at.desc()).limit(10).all()
    return [
        {
            "id": r.id,
            "run_name": r.run_name,
            "provider_mode": r.provider_mode,
            "total_cases": r.total_cases,
            "passed_cases": r.passed_cases,
            "avg_latency_ms": r.avg_latency_ms,
            "avg_grounded_score": r.avg_grounded_score,
            "hallucination_rate": r.hallucination_rate,
            "total_cost_usd": r.total_cost_usd,
            "results": json.loads(r.results_json or "[]"),
            "created_at": r.created_at.isoformat(),
        }
        for r in runs
    ]


@router.post("/evals/run")
async def trigger_eval_run(provider_mode: str = "auto", db: Session = Depends(get_db)) -> dict[str, Any]:
    r = await run_evaluation_suite(db, provider_mode=provider_mode)
    return {
        "id": r.id,
        "run_name": r.run_name,
        "provider_mode": r.provider_mode,
        "total_cases": r.total_cases,
        "passed_cases": r.passed_cases,
        "avg_latency_ms": r.avg_latency_ms,
        "avg_grounded_score": r.avg_grounded_score,
        "hallucination_rate": r.hallucination_rate,
        "total_cost_usd": r.total_cost_usd,
        "results": json.loads(r.results_json or "[]"),
        "created_at": r.created_at.isoformat(),
    }
