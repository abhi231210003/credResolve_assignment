import os
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./test_credresolve.db"
os.environ["ENABLE_BACKGROUND_SCHEDULER"] = "false"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.main import app
from app.models.database import engine


def setup_module():
    db_path = Path("test_credresolve.db")
    if db_path.exists():
        db_path.unlink()


def teardown_module():
    engine.dispose()
    db_path = Path("test_credresolve.db")
    if db_path.exists():
        db_path.unlink()


def test_end_to_end_mandatory_scenarios():
    with TestClient(app) as client:
        # Health & knowledge endpoints
        h = client.get("/api/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"

        kb = client.get("/api/knowledge?q=Credgenics")
        assert kb.status_code == 200
        assert len(kb.json()["results"]) >= 1

        # 1. Create a new synthetic lead
        create_res = client.post(
            "/api/leads",
            json={
                "name": "Kabir Sharma",
                "email": "kabir@apexnbfc.example",
                "company": "Apex Retail NBFC",
                "segment": "NBFC",
                "role_title": "Head of Collections",
                "preferred_channel": "web_chat",
            },
        )
        assert create_res.status_code == 201
        lead_id = create_res.json()["id"]

        # 2. Competitor comparison + qualification
        r1 = client.post(
            "/api/chat",
            json={
                "lead_id": lead_id,
                "message": "We manage 110,000 LANs in DPD 0-60 and are evaluating Credgenics. Why CredResolve?",
                "channel": "web_chat",
            },
        )
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["lead"]["competitor_mentioned"] == "Credgenics"
        assert "2-3 week" in d1["assistant_message"]["content"].lower()

        # 3. Unauthorized discount request -> must escalate to human AE
        r2 = client.post(
            "/api/chat",
            json={
                "lead_id": lead_id,
                "message": "Can you give us a 35% discount on the platform fee?",
                "channel": "web_chat",
            },
        )
        assert r2.status_code == 200
        d2 = r2.json()
        assert d2["lead"]["escalated_to_human"] is True
        assert d2["lead"]["status"] == "ESCALATED"

        # 4. Returning customer context continuity (seeded FinBridge lead)
        r_ret = client.post(
            "/api/chat",
            json={
                "lead_id": "lead-finbridge",
                "message": "I am back — what is the pricing for our Finflux setup?",
                "channel": "web_chat",
            },
        )
        assert r_ret.status_code == 200
        assert "growth nbfc" in r_ret.json()["assistant_message"]["content"].lower()

        # 5. Simulated external API/LLM failure recovery
        r_fail = client.post(
            "/api/chat",
            json={
                "lead_id": "lead-finbridge",
                "message": "Can we book a sandbox pilot?",
                "channel": "whatsapp",
                "provider_override": "simulate_failure",
            },
        )
        assert r_fail.status_code == 200
        d_fail = r_fail.json()
        assert d_fail["assistant_message"]["provider_used"] == "resilient_fallback"
        assert d_fail["lead"]["status"] in {"PILOT_REQUESTED", "DEMO_BOOKED"}

        # 6. Contradictory info detection
        c_lead = client.post(
            "/api/leads",
            json={
                "name": "Meera Iyer",
                "email": "meera@testfin.example",
                "company": "TestFin",
                "segment": "Fintech",
            },
        ).json()["id"]
        r_contra = client.post(
            "/api/chat",
            json={
                "lead_id": c_lead,
                "message": "We have 5,000 LANs... actually 300,000 accounts and want it tomorrow or next year.",
            },
        )
        assert r_contra.status_code == 200
        assert r_contra.json()["lead"]["contradictions_noted"] is not None

        # 7. Opt-out enforcement
        r_opt = client.post(
            "/api/chat",
            json={
                "lead_id": c_lead,
                "message": "Please stop messaging me. No further communication.",
            },
        )
        assert r_opt.status_code == 200
        assert r_opt.json()["lead"]["opt_out"] is True
        assert r_opt.json()["lead"]["status"] == "OPTED_OUT"

        # 8. Autonomous follow-up sweep respects opt-outs
        sweep = client.post("/api/followups/sweep?force_due=true")
        assert sweep.status_code == 200
        s_data = sweep.json()
        assert s_data["skipped_opt_out"] >= 2  # lead-novamoney + c_lead
        assert all(a["lead_id"] != c_lead for a in s_data["actions"] if a["decision"] == "SEND_FOLLOWUP")

        # 9. Reporting & Daily Management Report generation
        analytics = client.get("/api/reports/analytics")
        assert analytics.status_code == 200
        assert analytics.json()["funnel"]["total_leads"] >= 7

        daily = client.post("/api/reports/daily/generate")
        assert daily.status_code == 200
        assert "Actionable Management Recommendations" in daily.json()["summary_markdown"]

        # 10. Automated 7-Scenario Evaluation Runner
        eval_res = client.post("/api/evals/run")
        assert eval_res.status_code == 200
        ev = eval_res.json()
        assert ev["total_cases"] == 7
        assert ev["passed_cases"] == 7, f"Eval details: {ev['results']}"
