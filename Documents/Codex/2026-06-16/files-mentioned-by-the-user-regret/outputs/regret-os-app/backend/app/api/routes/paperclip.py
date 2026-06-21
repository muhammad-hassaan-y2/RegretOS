from __future__ import annotations

import hashlib
import json
from typing import Any
import urllib.error
import urllib.request

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.orchestrator import Orchestrator
from app.api.deps import get_current_user
from app.api.routes.ops import _run_durable_event
from app.core.config import settings
from app.db.session import SessionLocal, get_db
from app.ingestion.functions import (
    delayed_outcome_followup_function,
    manual_check_in_function,
    memory_attachment_function,
    nightly_cron_sweep_function,
)
from app.models.audit_log import AuditLog
from app.models.memory import AgentRun, GovernanceRun, InngestEvent
from app.models.user import User
from app.schemas.memory import DecisionCreate

router = APIRouter(prefix="/paperclip", tags=["paperclip"])


class PaperclipEvent(BaseModel):
    action: str = Field(default="health", min_length=2, max_length=80)
    data: dict[str, Any] = Field(default_factory=dict)
    event_id: str | None = Field(default=None, max_length=180)


@router.get("/ops")
def paperclip_ops_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    agents = _paperclip_agents()
    paperclip_events = (
        db.query(InngestEvent)
        .filter(InngestEvent.name.like("paperclip/%"))
        .order_by(InngestEvent.updated_at.desc())
        .limit(20)
        .all()
    )
    agent_runs = (
        db.query(AgentRun)
        .filter(AgentRun.user_id == current_user.id)
        .order_by(AgentRun.created_at.desc())
        .limit(10)
        .all()
    )
    governance_runs = (
        db.query(GovernanceRun)
        .filter((GovernanceRun.user_id == current_user.id) | (GovernanceRun.user_id.is_(None)))
        .order_by(GovernanceRun.created_at.desc())
        .limit(10)
        .all()
    )
    audit_rows = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == current_user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(10)
        .all()
    )

    return {
        "paperclip": {
            "configured": bool(settings.paperclip_base_url),
            "base_url": settings.paperclip_base_url,
            "company_id": settings.paperclip_company_id,
            "agents": agents["items"],
            "agent_error": agents["error"],
        },
        "events": [
            {
                "id": item.id,
                "event_id": item.event_id,
                "name": item.name,
                "status": item.status,
                "attempts": item.attempts,
                "payload": item.payload,
                "result": item.step_results.get("__result__") if item.step_results else None,
                "last_error": item.last_error,
                "created_at": item.created_at,
                "updated_at": item.updated_at,
            }
            for item in paperclip_events
        ],
        "agent_runs": [
            {
                "id": item.id,
                "trigger_type": item.trigger_type,
                "decision_id": item.decision_id,
                "signal_id": item.signal_id,
                "pipeline_trace": item.pipeline_trace,
                "final_payload": item.final_payload,
                "created_at": item.created_at,
            }
            for item in agent_runs
        ],
        "governance_runs": [
            {
                "id": item.id,
                "action_type": item.action_type,
                "status": item.status,
                "budget_limit": item.budget_limit,
                "estimated_cost": item.estimated_cost,
                "approval_required": item.approval_required,
                "approval_granted": item.approval_granted,
                "reason": item.reason,
                "metadata_payload": item.metadata_payload,
                "created_at": item.created_at,
            }
            for item in governance_runs
        ],
        "audit": [
            {
                "id": item.id,
                "action": item.action,
                "detail": item.detail,
                "rules_used": item.rules_used,
                "final_recommendation": item.final_recommendation,
                "created_at": item.created_at,
            }
            for item in audit_rows
        ],
    }


def _check_paperclip_key(authorization: str | None, x_paperclip_key: str | None) -> None:
    expected = settings.paperclip_api_key
    if settings.environment == "production" and not expected:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="PAPERCLIP_API_KEY is required in production.",
        )

    if not expected:
        return

    provided = x_paperclip_key or _bearer_token(authorization)
    if provided != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Paperclip key.")


def _bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None
    return token.strip()


@router.post("/heartbeat")
def receive_paperclip_heartbeat(
    payload: PaperclipEvent,
    authorization: str | None = Header(default=None),
    x_paperclip_key: str | None = Header(default=None),
) -> dict[str, Any]:
    _check_paperclip_key(authorization, x_paperclip_key)
    action = _normalize_action(payload.action)
    data = dict(payload.data)
    event_id = payload.event_id or _event_id(action, data)

    if action == "health":
        return {
            "source": "paperclip",
            "status": "ready",
            "handled": True,
            "capabilities": [
                "health",
                "nightly_sweep",
                "manual_checkin",
                "memory_attachment",
                "outcome_followup",
                "decision_simulation",
            ],
        }

    if action == "nightly_sweep":
        result = _run_durable_event(
            event_id,
            "paperclip/nightly.sweep",
            data,
            lambda step: nightly_cron_sweep_function(data, step),
        )
        return _paperclip_result(action, result)

    if action == "manual_checkin":
        if "user_id" not in data or "signal" not in data:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="user_id and signal are required.")
        result = _run_durable_event(
            event_id,
            "paperclip/manual.checkin",
            data,
            lambda step: manual_check_in_function(data, step),
        )
        return _paperclip_result(action, result)

    if action == "memory_attachment":
        if "user_id" not in data:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="user_id is required.")
        result = _run_durable_event(
            event_id,
            "paperclip/memory.attachment",
            data,
            lambda step: memory_attachment_function(data, step),
        )
        return _paperclip_result(action, result)

    if action == "outcome_followup":
        if "user_id" not in data or "decision_id" not in data:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="user_id and decision_id are required.")
        result = _run_durable_event(
            event_id,
            "paperclip/outcome.followup",
            data,
            lambda step: delayed_outcome_followup_function(data, step),
        )
        return _paperclip_result(action, result)

    if action == "decision_simulation":
        return _run_decision_simulation(event_id, data)

    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Unsupported Paperclip action: {payload.action}")


def _run_decision_simulation(event_id: str, data: dict[str, Any]) -> dict[str, Any]:
    if "user_id" not in data or "decision" not in data:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="user_id and decision are required.")

    def run(step: Any) -> dict[str, Any]:
        with SessionLocal() as db:
            user = step.run("load-user", lambda: db.get(User, data["user_id"]))
            if user is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
            payload = DecisionCreate(**data["decision"])
            decision, trace = step.run(
                "run-orchestrator-decision-pipeline",
                lambda: Orchestrator(db).run_decision_pipeline(user, payload),
            )
            step.run("commit-decision-pipeline", db.commit)
            return {
                "decision_id": decision.id,
                "status": decision.status,
                "trace_count": len(trace),
                "human_in_loop": True,
            }

    result = _run_durable_event(event_id, "paperclip/decision.simulation", data, run)
    return _paperclip_result("decision_simulation", result)


def _normalize_action(action: str) -> str:
    return action.strip().lower().replace("-", "_").replace(".", "_").replace("/", "_")


def _event_id(action: str, data: dict[str, Any]) -> str:
    encoded = json.dumps({"action": action, "data": data}, sort_keys=True, default=str)
    return "paperclip-" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _paperclip_result(action: str, result: dict[str, Any]) -> dict[str, Any]:
    return {
        "source": "paperclip",
        "handled": True,
        "action": action,
        "event_id": result.get("event_id"),
        "status": result.get("status"),
        "result": result.get("result"),
    }


def _paperclip_agents() -> dict[str, Any]:
    base_url = settings.paperclip_base_url.rstrip("/") if settings.paperclip_base_url else ""
    if not base_url:
        return {"items": [], "error": "PAPERCLIP_BASE_URL is not configured."}

    try:
        company_id = settings.paperclip_company_id or _first_paperclip_company_id(base_url)
        if not company_id:
            return {"items": [], "error": "No Paperclip company found."}
        request = urllib.request.Request(
            f"{base_url}/api/companies/{company_id}/agents",
            headers={"Accept": "application/json"},
            method="GET",
        )
        with urllib.request.urlopen(request, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
        return {"items": [], "error": f"Paperclip is not reachable: {exc}"}

    items = [
        {
            "id": item.get("id"),
            "name": item.get("name"),
            "role": item.get("role"),
            "title": item.get("title"),
            "status": item.get("status"),
            "reportsTo": item.get("reportsTo"),
            "adapterType": item.get("adapterType"),
            "lastHeartbeatAt": item.get("lastHeartbeatAt"),
            "capabilities": item.get("capabilities"),
            "metadata": item.get("metadata"),
        }
        for item in payload
        if str(item.get("name", "")).startswith("Regret OS")
    ]
    return {"items": items, "error": None}


def _first_paperclip_company_id(base_url: str) -> str | None:
    request = urllib.request.Request(f"{base_url}/api/companies", headers={"Accept": "application/json"}, method="GET")
    with urllib.request.urlopen(request, timeout=2) as response:
        companies = json.loads(response.read().decode("utf-8"))
    if not companies:
        return None
    return companies[0].get("id")
