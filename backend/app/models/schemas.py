from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class LeadCreate(BaseModel):
    id: str | None = None
    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=180)
    phone: str = "+91-9800000000"
    company: str = Field(..., min_length=1, max_length=160)
    segment: Literal["Bank", "NBFC", "Fintech", "ARC"] = "NBFC"
    role_title: str = "Head of Collections"
    monthly_lans: int | None = None
    dpd_focus: str | None = None
    current_stack: str | None = None
    timeline: str | None = None
    preferred_channel: Literal["web_chat", "whatsapp", "email", "voice_callback"] = "web_chat"


class LeadOut(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    company: str
    segment: str
    role_title: str
    monthly_lans: int | None
    dpd_focus: str | None
    current_stack: str | None
    timeline: str | None
    budget_acknowledged: bool
    contradictions_noted: str | None
    status: str
    qualification_score: int
    recommended_plan: str | None
    recommended_modules: list[str]
    disposition: str
    primary_intent: str | None
    primary_objection: str | None
    competitor_mentioned: str | None
    preferred_channel: str
    opt_out: bool
    opt_out_reason: str | None
    escalated_to_human: bool
    escalation_reason: str | None
    followup_count: int
    next_followup_at: datetime | None
    last_contacted_at: datetime | None
    interaction_summary: str | None
    lost_reason: str | None
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    id: int
    lead_id: str
    channel: str
    role: str
    content: str
    intent: str | None
    sentiment: str | None
    tool_calls: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    provider_used: str | None
    model_used: str | None
    latency_ms: float
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    grounded_score: float
    flagged_for_review: bool
    flag_reason: str | None
    created_at: datetime


class ChatRequest(BaseModel):
    lead_id: str
    message: str = Field(..., min_length=1, max_length=4000)
    channel: Literal["web_chat", "whatsapp", "email", "voice_callback"] = "web_chat"
    provider_override: Literal["auto", "groq", "ollama", "resilient_fallback", "simulate_failure"] = "auto"


class ChatResponse(BaseModel):
    lead: LeadOut
    user_message: MessageOut
    assistant_message: MessageOut
    scheduled_actions: list[dict[str, Any]]


class ScheduledActionOut(BaseModel):
    id: int
    lead_id: str
    action_type: str
    channel: str
    scheduled_for: datetime
    status: str
    payload: dict[str, Any]
    executed_at: datetime | None
    created_at: datetime


class FollowupSweepResult(BaseModel):
    evaluated_leads: int
    triggered_followups: int
    skipped_opt_out: int
    escalated_to_human: int
    closed_lost: int
    actions: list[dict[str, Any]]


class DailyReportOut(BaseModel):
    id: int
    report_date: str
    summary_markdown: str
    metrics: dict[str, Any]
    recommendations: list[str]
    generated_by: str
    created_at: datetime
