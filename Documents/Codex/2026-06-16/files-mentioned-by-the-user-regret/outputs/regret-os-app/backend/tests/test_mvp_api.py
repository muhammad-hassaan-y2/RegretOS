from __future__ import annotations

import os
import tempfile
import uuid
from datetime import date, timedelta
from pathlib import Path

db_path = Path(tempfile.gettempdir()) / f"regret-os-mvp-test-{uuid.uuid4().hex}.sqlite3"
os.environ["DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
os.environ["JWT_SECRET_KEY"] = "test-secret-for-regret-os-mvp-api"
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
os.environ["AI_PROVIDER"] = "deterministic"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AUTO_CREATE_TABLES"] = "true"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def test_mvp_signup_waitlist_and_simulation_flow():
    email = f"mvp-{uuid.uuid4().hex}@regretos.dev"
    waitlist_email = f"wait-{uuid.uuid4().hex}@regretos.dev"

    with TestClient(app) as client:
        signup = client.post(
            "/auth/signup",
            json={"name": "MVP Tester", "email": email, "password": "regret-os-demo-2026"},
        )
        assert signup.status_code == 200
        token = signup.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        me = client.get("/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["email"] == email

        waitlist = client.post(
            "/waitlist",
            json={
                "name": "Waitlist Tester",
                "email": waitlist_email,
                "school": "Demo University",
                "biggest_productivity_struggle": "I accept too many projects during exam weeks.",
            },
        )
        assert waitlist.status_code == 200

        simulation = client.post(
            "/simulations",
            headers=headers,
            json={
                "decision_title": "Join another hackathon",
                "description": "A second hackathon would add backend work while deadlines are already close.",
                "deadline_date": (date.today() + timedelta(days=14)).isoformat(),
                "estimated_weekly_hours": 8,
                "current_workload_level": 72,
                "sleep_level": 5,
                "stress_level": 7,
            },
        )
        assert simulation.status_code == 201
        payload = simulation.json()
        assert payload["future_impact_score"] >= 1
        assert payload["sleep_risk"] in {"low", "medium", "high"}
        assert payload["output_payload"]["rules_used"]

        history = client.get("/simulations", headers=headers)
        assert history.status_code == 200
        assert len(history.json()["items"]) == 1


def test_workflow_crud_recalculates_forecast():
    email = f"workflow-{uuid.uuid4().hex}@regretos.dev"

    with TestClient(app) as client:
        signup = client.post(
            "/auth/signup",
            json={"name": "Workflow Tester", "email": email, "password": "regret-os-demo-2026"},
        )
        assert signup.status_code == 200
        headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}

        payload = {
            "title": "Add a research lab role",
            "description": "A lab role would add weekly hours while finals and capstone work are active.",
            "category": "academic",
            "weekly_hours": 10,
            "duration_weeks": 6,
            "deadline": (date.today() + timedelta(days=21)).isoformat(),
            "workload_level": 78,
            "sleep_level": 5,
            "stress_level": 7,
            "focus_level": 6,
            "confidence_level": 6,
            "status": "draft",
        }
        created = client.post("/workflows", headers=headers, json=payload)
        assert created.status_code == 201
        workflow = created.json()
        assert workflow["future_impact_score"] >= 1
        assert workflow["timeline"]
        assert workflow["explanation_points"]

        updated = client.put(
            f"/workflows/{workflow['id']}",
            headers=headers,
            json={"weekly_hours": 4, "stress_level": 4, "status": "active"},
        )
        assert updated.status_code == 200
        updated_workflow = updated.json()
        assert updated_workflow["weekly_hours"] == 4
        assert updated_workflow["status"] == "active"

        listed = client.get("/workflows", headers=headers)
        assert listed.status_code == 200
        assert len(listed.json()["items"]) == 1

        deleted = client.delete(f"/workflows/{workflow['id']}", headers=headers)
        assert deleted.status_code == 204
        assert client.get(f"/workflows/{workflow['id']}", headers=headers).status_code == 404


def test_memory_agent_pipeline_end_to_end():
    email = f"memory-{uuid.uuid4().hex}@regretos.dev"

    with TestClient(app) as client:
        signup = client.post(
            "/auth/signup",
            json={"name": "Memory Tester", "email": email, "password": "regret-os-demo-2026"},
        )
        assert signup.status_code == 200
        headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}

        baseline = client.post(
            "/baseline",
            headers=headers,
            json={
                "avg_sleep_hours": 6.5,
                "min_sleep_hours": 5.0,
                "current_open_commitments": 7,
                "weekly_deep_work_hours": 12,
                "weekly_creative_output_score": 6,
                "current_cognitive_load": 76,
                "stress_threshold": 7,
                "focus_threshold": 5,
                "overload_signals": ["late replies", "missed workouts"],
                "calibration_answers": [
                    {"question_id": "q1", "answer": "I overcommit around hackathon season."}
                ],
            },
        )
        assert baseline.status_code == 200

        signal = client.post(
            "/signals",
            headers=headers,
            json={
                "signal_date": date.today().isoformat(),
                "sleep_hours": 4.8,
                "tasks_completed": 2,
                "tasks_planned": 6,
                "mood": 2,
                "open_commitments": 10,
                "stress_level": 8,
                "focus_level": 4,
                "free_text": "I keep pushing deep work into the evening.",
            },
        )
        assert signal.status_code == 201
        assert signal.json()["drift_flag"] in {"caution", "danger"}

        decision = client.post(
            "/decisions",
            headers=headers,
            json={
                "title": "Join another hackathon",
                "prompt": "Should I join another hackathon this month?",
                "category": "commitment",
                "option_a_label": "Join",
                "option_a_description": "Join as backend lead with urgent week-three pressure.",
                "option_a_weekly_hours": 10,
                "option_b_label": "Delay",
                "option_b_description": "Delay and protect two recovery blocks before week three.",
                "option_b_weekly_hours": 2,
                "deadline": (date.today() + timedelta(days=21)).isoformat(),
            },
        )
        assert decision.status_code == 201
        decision_payload = decision.json()
        assert len(decision_payload["trajectories"]) == 6
        assert decision_payload["orchestrator_payload"]["human_in_loop"]
        assert max(item["confidence_score"] for item in decision_payload["trajectories"]) < 50
        assert "limited history" in decision_payload["trajectories"][0]["pattern_evidence"][0]

        choice = client.post(
            f"/decisions/{decision_payload['id']}/choice",
            headers=headers,
            json={"selected_option": "B"},
        )
        assert choice.status_code == 200
        assert choice.json()["selected_option"] == "B"

        outcome = client.post(
            f"/decisions/{decision_payload['id']}/outcome",
            headers=headers,
            json={
                "actual_outcome": "Delaying made the rest of the month manageable.",
                "regret_level": 3,
                "sleep_impact": 3,
                "stress_impact": 4,
                "what_happened": "I kept two recovery blocks and finished coursework on time.",
                "recorded_after_days": 14,
            },
        )
        assert outcome.status_code == 200
        assert outcome.json()["outcome"]["model_accuracy"] in {
            "roughly_calibrated",
            "overconfident",
            "underconfident",
        }

        dashboard = client.get("/dashboard/memory", headers=headers)
        assert dashboard.status_code == 200
        dashboard_payload = dashboard.json()
        assert dashboard_payload["baseline"]["current_open_commitments"] == 7
        assert dashboard_payload["latest_signal"]["id"] == signal.json()["id"]
        assert dashboard_payload["active_decision"]["id"] == decision_payload["id"]
        assert dashboard_payload["reflective_insight"]["category"] == "commitment"
        assert dashboard_payload["recent_agent_runs"]

        audit = client.get("/audit", headers=headers)
        assert audit.status_code == 200
        actions = {item["action"] for item in audit.json()["items"]}
        assert "agent_decision_pipeline" in actions
        assert "agent_signal_pipeline" in actions


def test_password_reset_privacy_export_and_delete():
    email = f"privacy-{uuid.uuid4().hex}@regretos.dev"

    with TestClient(app) as client:
        signup = client.post(
            "/auth/signup",
            json={"name": "Privacy Tester", "email": email, "password": "regret-os-demo-2026"},
        )
        assert signup.status_code == 200
        headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}

        reset_request = client.post("/auth/password-reset/request", json={"email": email})
        assert reset_request.status_code == 200
        token = reset_request.json()["reset_token"]
        assert token

        reset_confirm = client.post(
            "/auth/password-reset/confirm",
            json={"token": token, "new_password": "new-regret-os-password"},
        )
        assert reset_confirm.status_code == 200
        new_headers = {"Authorization": f"Bearer {reset_confirm.json()['access_token']}"}

        exported = client.get("/privacy/export", headers=new_headers)
        assert exported.status_code == 200
        assert exported.json()["user"]["email"] == email

        deleted = client.delete("/privacy/account", headers=new_headers)
        assert deleted.status_code == 200
        assert client.get("/auth/me", headers=new_headers).status_code == 401
