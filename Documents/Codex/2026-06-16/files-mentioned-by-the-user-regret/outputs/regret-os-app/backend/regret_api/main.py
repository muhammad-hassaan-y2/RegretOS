from __future__ import annotations

import os
from sqlite3 import IntegrityError

import uvicorn
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .agents import AIConfigurationError, run_agent_pipeline, run_demo_pipeline
from .auth import create_token, get_current_user, hash_password, verify_password
from .models import (
    AuthResponse,
    BaselineIn,
    DecisionIn,
    LoginRequest,
    OutcomeIn,
    SignupRequest,
    SimulationResponse,
)
from .settings import settings
from .storage import Database, get_db

app = FastAPI(title="Regret OS API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {
        "ok": True,
        "environment": settings.environment,
        "ai_provider": "gemini",
        "ai_configured": bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or settings.gemini_api_key),
        "database_provider": "postgres" if settings.database_url else "sqlite",
        "demo_mode": settings.demo_mode,
    }


@app.post("/auth/signup", response_model=AuthResponse)
def signup(payload: SignupRequest, db: Database = Depends(get_db)) -> AuthResponse:
    try:
        user = db.create_user(payload.name, payload.email, hash_password(payload.password))
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Email already registered") from None
    token = create_token({"sub": user["id"], "email": user["email"]})
    return AuthResponse(token=token, user=user)


@app.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Database = Depends(get_db)) -> AuthResponse:
    row = db.get_user_by_email(payload.email)
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    user = {key: row[key] for key in ("id", "name", "email", "created_at")}
    db.audit(user["id"], "login", "User logged in")
    token = create_token({"sub": user["id"], "email": user["email"]})
    return AuthResponse(token=token, user=user)


@app.get("/me")
def me(user: dict = Depends(get_current_user)) -> dict:
    return user


@app.get("/baseline")
def get_baseline(
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict:
    baseline = db.get_baseline(user["id"])
    return {"baseline": baseline}


@app.post("/baseline")
def save_baseline(
    payload: BaselineIn,
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict:
    return {"baseline": db.save_baseline(user["id"], payload.model_dump())}


@app.get("/decisions")
def list_decisions(
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict:
    return {"decisions": db.list_decisions(user["id"])}


@app.post("/decisions/{decision_id}/outcome")
def record_decision_outcome(
    decision_id: str,
    payload: OutcomeIn,
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict:
    outcome = db.save_outcome(user["id"], decision_id, payload.model_dump())
    if not outcome:
        raise HTTPException(status_code=404, detail="Decision not found")
    return {"outcome": outcome}


@app.post("/simulate", response_model=SimulationResponse)
async def simulate(
    payload: DecisionIn,
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> SimulationResponse:
    baseline_raw = db.get_baseline(user["id"])
    if not baseline_raw:
        raise HTTPException(status_code=400, detail="Complete onboarding baseline before simulating.")

    baseline = BaselineIn(**{key: value for key, value in baseline_raw.items() if key != "updated_at"})
    decision = db.create_decision(user["id"], payload.model_dump())
    similar = db.get_similar_decisions(
        user["id"],
        f"{payload.title} {payload.description}",
        exclude_decision_id=decision["id"],
    )

    try:
        pipeline = await run_agent_pipeline(
            user_id=user["id"],
            baseline=baseline,
            decision=payload,
            similar_decisions=similar,
            session_id=f"regret-os-{user['id']}",
        )
        mode = "live_gemini"
    except AIConfigurationError as exc:
        if not settings.demo_mode:
            db.audit(user["id"], "agent_not_configured", str(exc))
            raise HTTPException(status_code=503, detail=str(exc)) from None
        pipeline = run_demo_pipeline(baseline, payload, similar)
        mode = "transparent_demo"
        db.audit(user["id"], "transparent_demo_simulation", str(exc))
    except Exception as exc:
        db.audit(user["id"], "agent_failure", str(exc))
        raise HTTPException(status_code=502, detail="The agent could not generate a confident projection.") from None

    db.save_trajectory(
        user["id"],
        decision["id"],
        {
            **pipeline.result.model_dump(),
            "mode": mode,
            "agent_trace": [step.model_dump() for step in pipeline.trace],
        },
    )
    return SimulationResponse(
        decision_id=decision["id"],
        mode=mode,
        agent_trace=pipeline.trace,
        result=pipeline.result,
    )


@app.get("/dashboard")
def dashboard(
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict:
    decisions = db.list_decisions(user["id"], limit=20)
    trajectories = db.list_trajectories(user["id"], limit=5)
    audit = db.list_audit(user["id"], limit=10)
    baseline = db.get_baseline(user["id"])
    return {
        "baseline": baseline,
        "decisions": decisions,
        "trajectories": trajectories,
        "audit": audit,
        "stats": {
            "decision_count": len(decisions),
            "trajectory_count": len(trajectories),
            "outcome_count": sum(1 for decision in decisions if decision.get("outcome")),
            "ai_configured": bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or settings.gemini_api_key),
            "ai_provider": "gemini",
            "demo_mode": settings.demo_mode,
        },
    }


@app.get("/audit")
def audit(
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict:
    return {"audit": db.list_audit(user["id"], limit=50)}


@app.get("/privacy/export")
def export_privacy_data(
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict:
    db.audit(user["id"], "privacy_export", "User exported their Regret OS data")
    return db.export_user_data(user["id"])


@app.delete("/privacy/account")
def delete_account(
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict:
    db.delete_user_data(user["id"])
    return {"deleted": True}


def run() -> None:
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0" if os.getenv("PORT") else "127.0.0.1")
    uvicorn.run("regret_api.main:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    run()
