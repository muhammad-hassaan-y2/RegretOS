from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from regret_api.main import app
from regret_api.settings import Settings, settings
from regret_api.storage import Database, get_db


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    settings.gemini_api_key = None
    settings.demo_mode = True
    db = Database(tmp_path / "regret-test.sqlite3")
    app.dependency_overrides[get_db] = lambda: db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_signup_baseline_simulate_and_audit(client: TestClient):
    email = f"judge-{uuid.uuid4()}@regretos.dev"
    signup = client.post(
        "/auth/signup",
        json={"name": "Judge Demo", "email": email, "password": "regret-os-demo"},
    )
    assert signup.status_code == 200
    token = signup.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    baseline = {
        "avg_sleep_hours": 6.4,
        "min_sleep_hours": 4.5,
        "current_open_commitments": 7,
        "weekly_deep_work_hours": 12,
        "weekly_creative_output_score": 6,
        "current_cognitive_load": 72,
        "overload_signals": ["answers late at night"],
        "past_patterns": [
            {
                "pattern": "When commitments exceed eight, deadlines slip.",
                "domain": "workload",
                "strength": "high",
            }
        ],
    }
    assert client.post("/baseline", headers=headers, json=baseline).status_code == 200

    decision = {
        "title": "Accept another hackathon backend role",
        "description": "A second team asked me to join as backend lead while I have classes and freelance work due.",
        "extra_hours_per_week": 8,
        "duration_weeks": 4,
        "deadline_pressure": "high",
        "requires_evening_work": True,
        "reversible": True,
    }
    simulation = client.post("/simulate", headers=headers, json=decision)
    assert simulation.status_code == 200
    payload = simulation.json()
    assert payload["mode"] == "transparent_demo"
    assert [step["agent"] for step in payload["agent_trace"]] == [
        "Priority Agent",
        "Context Agent",
        "Wellbeing Agent",
        "Simulation Agent",
    ]
    assert all(step["status"] == "demo" for step in payload["agent_trace"])
    assert len(payload["result"]["trajectories"]) == 3
    assert all(len(item["weekly"]) == 4 for item in payload["result"]["trajectories"])
    assert "human" in payload["result"]["human_handoff"].lower()
    assert "no prior saved decisions" in payload["result"]["memory_read"].lower()

    outcome = client.post(
        f"/decisions/{payload['decision_id']}/outcome",
        headers=headers,
        json={
            "status": "worse_than_expected",
            "what_happened": "The role took over evenings and pushed the freelance deadline into the next week.",
            "regret_level": 8,
            "lesson": "Do not accept high-pressure evening work without a week-two rollback point.",
            "would_repeat": False,
            "recorded_after_days": 14,
            "actual_sleep_hours": 5.1,
            "actual_cognitive_load": 91,
        },
    )
    assert outcome.status_code == 200
    assert outcome.json()["outcome"]["regret_level"] == 8

    dashboard = client.get("/dashboard", headers=headers).json()
    assert dashboard["stats"]["decision_count"] == 1
    assert dashboard["stats"]["trajectory_count"] == 1
    assert dashboard["stats"]["outcome_count"] == 1
    assert dashboard["stats"]["demo_mode"] is True
    assert dashboard["decisions"][0]["outcome"]["status"] == "worse_than_expected"
    assert any(item["action"] == "transparent_demo_simulation" for item in dashboard["audit"])
    assert any(item["action"] == "record_outcome" for item in dashboard["audit"])

    exported = client.get("/privacy/export", headers=headers)
    assert exported.status_code == 200
    exported_payload = exported.json()
    assert exported_payload["user"]["email"] == email
    assert len(exported_payload["decisions"]) == 1
    assert len(exported_payload["outcomes"]) == 1
    assert len(exported_payload["trajectories"]) == 1

    deleted = client.delete("/privacy/account", headers=headers)
    assert deleted.status_code == 200
    assert client.get("/dashboard", headers=headers).status_code == 401


def test_simulate_requires_baseline(client: TestClient):
    email = f"judge-{uuid.uuid4()}@regretos.dev"
    signup = client.post(
        "/auth/signup",
        json={"name": "Judge Demo", "email": email, "password": "regret-os-demo"},
    )
    headers = {"Authorization": f"Bearer {signup.json()['token']}"}

    response = client.post(
        "/simulate",
        headers=headers,
        json={
            "title": "Pull an all-nighter",
            "description": "Skip sleep tonight to finish a project draft.",
            "extra_hours_per_week": 6,
            "duration_weeks": 1,
            "deadline_pressure": "high",
            "requires_evening_work": True,
            "reversible": False,
        },
    )
    assert response.status_code == 400
    assert "baseline" in response.json()["detail"].lower()


def test_production_requires_non_default_secret(monkeypatch):
    monkeypatch.setenv("REGRET_OS_ENV", "production")
    monkeypatch.delenv("REGRET_OS_SECRET", raising=False)
    try:
        Settings()
    except RuntimeError as exc:
        assert "REGRET_OS_SECRET" in str(exc)
    else:
        raise AssertionError("Production settings must reject the default secret")


def test_production_disables_demo_mode_by_default(monkeypatch):
    monkeypatch.setenv("REGRET_OS_ENV", "production")
    monkeypatch.setenv("REGRET_OS_SECRET", "strong-launch-secret-for-tests")
    monkeypatch.delenv("REGRET_OS_DEMO_MODE", raising=False)
    production_settings = Settings()
    assert production_settings.demo_mode is False
