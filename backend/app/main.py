from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import settings
from app.models.database import DailyReport, SessionLocal, init_db
from app.services.followup_engine import run_autonomous_followup_sweep
from app.services.reporting_engine import generate_daily_management_report
from app.services.seed_data import seed_initial_data

scheduler = BackgroundScheduler()


def _scheduled_followup_job() -> None:
    db = SessionLocal()
    try:
        run_autonomous_followup_sweep(db, force_due=False)
    finally:
        db.close()


def _scheduled_daily_report_job() -> None:
    db = SessionLocal()
    try:
        generate_daily_management_report(db, generated_by="automated_daily_cron")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_initial_data(db)
        if db.query(DailyReport).count() == 0:
            generate_daily_management_report(db, generated_by="initial_startup_automation")
    finally:
        db.close()

    if settings.enable_background_scheduler:
        scheduler.add_job(
            _scheduled_followup_job,
            "interval",
            seconds=settings.followup_check_interval_seconds,
            id="autonomous_followup_sweep",
            replace_existing=True,
        )
        scheduler.add_job(
            _scheduled_daily_report_job,
            "cron",
            hour=settings.daily_report_cron_hour,
            minute=settings.daily_report_cron_minute,
            id="daily_management_report",
            replace_existing=True,
        )
        scheduler.start()

    yield

    if scheduler.running:
        scheduler.shutdown(wait=False)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
