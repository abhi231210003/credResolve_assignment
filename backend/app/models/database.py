from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from app.core.config import settings


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


class Base(DeclarativeBase):
    pass


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), nullable=False)
    phone: Mapped[str] = mapped_column(String(40), default="+91-9800000000")
    company: Mapped[str] = mapped_column(String(160), nullable=False)
    segment: Mapped[str] = mapped_column(String(60), default="NBFC")  # Bank | NBFC | Fintech | ARC
    role_title: Mapped[str] = mapped_column(String(120), default="Head of Collections")

    # Qualification attributes
    monthly_lans: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dpd_focus: Mapped[str | None] = mapped_column(String(120), nullable=True)
    current_stack: Mapped[str | None] = mapped_column(String(160), nullable=True)
    timeline: Mapped[str | None] = mapped_column(String(80), nullable=True)
    budget_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    contradictions_noted: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Sales Pipeline State
    status: Mapped[str] = mapped_column(String(40), default="NEW")
    qualification_score: Mapped[int] = mapped_column(Integer, default=15)
    recommended_plan: Mapped[str | None] = mapped_column(String(80), nullable=True)
    recommended_modules_json: Mapped[str] = mapped_column(Text, default="[]")
    disposition: Mapped[str] = mapped_column(String(80), default="Inbound Discovery")
    primary_intent: Mapped[str | None] = mapped_column(String(80), nullable=True)
    primary_objection: Mapped[str | None] = mapped_column(String(160), nullable=True)
    competitor_mentioned: Mapped[str | None] = mapped_column(String(80), nullable=True)

    # Consent & Omnichannel Preferences
    preferred_channel: Mapped[str] = mapped_column(String(40), default="web_chat")
    opt_out: Mapped[bool] = mapped_column(Boolean, default=False)
    opt_out_reason: Mapped[str | None] = mapped_column(String(240), nullable=True)
    escalated_to_human: Mapped[bool] = mapped_column(Boolean, default=False)
    escalation_reason: Mapped[str | None] = mapped_column(String(240), nullable=True)

    # Follow-up & Context Carryover
    followup_count: Mapped[int] = mapped_column(Integer, default=0)
    next_followup_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_contacted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    interaction_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    lost_reason: Mapped[str | None] = mapped_column(String(240), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    messages: Mapped[list["Message"]] = relationship(
        back_populates="lead", cascade="all, delete-orphan", order_by="Message.created_at"
    )
    scheduled_actions: Mapped[list["ScheduledAction"]] = relationship(
        back_populates="lead", cascade="all, delete-orphan", order_by="ScheduledAction.scheduled_for"
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lead_id: Mapped[str] = mapped_column(String(64), ForeignKey("leads.id", ondelete="CASCADE"), index=True)
    channel: Mapped[str] = mapped_column(String(40), default="web_chat")
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user | assistant | system
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Telemetry & AI Governance
    intent: Mapped[str | None] = mapped_column(String(80), nullable=True)
    sentiment: Mapped[str | None] = mapped_column(String(40), nullable=True)
    tool_calls_json: Mapped[str] = mapped_column(Text, default="[]")
    citations_json: Mapped[str] = mapped_column(Text, default="[]")
    provider_used: Mapped[str | None] = mapped_column(String(60), nullable=True)
    model_used: Mapped[str | None] = mapped_column(String(80), nullable=True)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    grounded_score: Mapped[float] = mapped_column(Float, default=1.0)
    flagged_for_review: Mapped[bool] = mapped_column(Boolean, default=False)
    flag_reason: Mapped[str | None] = mapped_column(String(240), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    lead: Mapped["Lead"] = relationship(back_populates="messages")


class ScheduledAction(Base):
    __tablename__ = "scheduled_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lead_id: Mapped[str] = mapped_column(String(64), ForeignKey("leads.id", ondelete="CASCADE"), index=True)
    action_type: Mapped[str] = mapped_column(String(40), nullable=False)  # followup | demo_booking | callback | human_escalation
    channel: Mapped[str] = mapped_column(String(40), default="email")
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="PENDING")  # PENDING | EXECUTED | CANCELLED | SKIPPED_OPT_OUT
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    lead: Mapped["Lead"] = relationship(back_populates="scheduled_actions")


class DailyReport(Base):
    __tablename__ = "daily_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_date: Mapped[str] = mapped_column(String(32), nullable=False)
    summary_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    metrics_json: Mapped[str] = mapped_column(Text, default="{}")
    recommendations_json: Mapped[str] = mapped_column(Text, default="[]")
    generated_by: Mapped[str] = mapped_column(String(80), default="automated_scheduler")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_name: Mapped[str] = mapped_column(String(120), nullable=False)
    provider_mode: Mapped[str] = mapped_column(String(60), default="auto")
    total_cases: Mapped[int] = mapped_column(Integer, default=0)
    passed_cases: Mapped[int] = mapped_column(Integer, default=0)
    avg_latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    avg_grounded_score: Mapped[float] = mapped_column(Float, default=0.0)
    hallucination_rate: Mapped[float] = mapped_column(Float, default=0.0)
    total_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    results_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
