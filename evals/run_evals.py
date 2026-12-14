"""CLI runner for CredResolve's 7-Scenario AI Evaluation Suite."""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.models.database import SessionLocal, init_db
from app.services.eval_service import run_evaluation_suite
from app.services.seed_data import seed_initial_data


async def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        seed_initial_data(db)
        run = await run_evaluation_suite(db, provider_mode="auto")
        print(
            json.dumps(
                {
                    "run_name": run.run_name,
                    "passed_cases": run.passed_cases,
                    "total_cases": run.total_cases,
                    "avg_latency_ms": run.avg_latency_ms,
                    "avg_grounded_score": run.avg_grounded_score,
                    "hallucination_rate": run.hallucination_rate,
                    "results": json.loads(run.results_json),
                },
                indent=2,
            )
        )
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
