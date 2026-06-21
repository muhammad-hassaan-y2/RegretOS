from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Header, HTTPException, status

from app.core.config import settings
from app.db.session import SessionLocal
from app.ingestion.functions import (
    DurableStep,
    delayed_outcome_followup_function,
    manual_check_in_function,
    memory_attachment_function,
    nightly_cron_sweep_function,
)
from app.models.memory import InngestEvent

router = APIRouter(prefix="/ops", tags=["ops"])


def _check_secret(secret: str | None) -> None:
    if settings.environment == "production" and not settings.cron_secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="CRON_SECRET is required in production.",
        )
    if settings.cron_secret and secret != settings.cron_secret:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid cron secret.")


def _check_inngest_secret(secret: str | None) -> None:
    expected = settings.inngest_signing_key or settings.cron_secret
    if settings.environment == "production" and not expected:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="INNGEST_SIGNING_KEY or CRON_SECRET is required in production.",
        )
    if expected and secret != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Inngest secret.")


@router.post("/cron/nightly")
def run_nightly_cron(x_cron_secret: str | None = Header(default=None)) -> dict[str, Any]:
    _check_secret(x_cron_secret)
    return nightly_cron_sweep_function({})


@router.post("/inngest/outcome-followup")
def enqueue_outcome_followup(
    payload: dict[str, Any],
    x_cron_secret: str | None = Header(default=None),
) -> dict[str, Any]:
    _check_secret(x_cron_secret)
    if "decision_id" not in payload or "user_id" not in payload:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="decision_id and user_id are required.",
        )
    return delayed_outcome_followup_function(payload)


@router.post("/inngest/events")
def receive_inngest_events(
    payload: dict[str, Any] | list[dict[str, Any]],
    x_inngest_key: str | None = Header(default=None),
    x_cron_secret: str | None = Header(default=None),
) -> dict[str, Any]:
    _check_inngest_secret(x_inngest_key or x_cron_secret)
    events = payload if isinstance(payload, list) else [payload]
    return {"handled": [_dispatch_event(event) for event in events]}


def _dispatch_event(event: dict[str, Any]) -> dict[str, Any]:
    name = str(event.get("name") or event.get("event") or "").lower()
    data = dict(event.get("data") or event)
    event_id = _event_id(name, data, event)
    if name in {"regretos/nightly.sweep", "regret_os/nightly.sweep", "nightly.sweep"}:
        return _run_durable_event(event_id, name, data, lambda step: nightly_cron_sweep_function(data, step))
    if name in {"regretos/outcome.followup", "regret_os/outcome.followup", "outcome.followup"}:
        if "decision_id" not in data or "user_id" not in data:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="decision_id and user_id are required.")
        return _run_durable_event(event_id, name, data, lambda step: delayed_outcome_followup_function(data, step))
    if name in {"regretos/manual.checkin", "regret_os/manual.checkin", "manual.checkin"}:
        if "signal" not in data or "user_id" not in data:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="signal and user_id are required.")
        return _run_durable_event(event_id, name, data, lambda step: manual_check_in_function(data, step))
    if name in {"regretos/memory.attachment", "regret_os/memory.attachment", "memory.attachment"}:
        if "user_id" not in data:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="user_id is required.")
        return _run_durable_event(event_id, name, data, lambda step: memory_attachment_function(data, step))
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Unsupported event: {name or 'missing'}")


def _event_id(name: str, data: dict[str, Any], raw_event: dict[str, Any]) -> str:
    provided = raw_event.get("id") or raw_event.get("event_id") or data.get("id") or data.get("event_id")
    if provided:
        return str(provided)
    encoded = json.dumps({"name": name, "data": data}, sort_keys=True, default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _run_durable_event(event_id: str, name: str, data: dict[str, Any], fn) -> dict[str, Any]:
    with SessionLocal() as db:
        row = db.query(InngestEvent).filter(InngestEvent.event_id == event_id).one_or_none()
        if row and row.status == "completed":
            return {"event": name, "event_id": event_id, "status": "completed", "result": row.step_results.get("__result__")}
        if row is None:
            row = InngestEvent(event_id=event_id, name=name, payload=data, status="received", step_results={})
            db.add(row)
            db.flush()
        row.status = "running"
        row.attempts += 1
        row.updated_at = datetime.now(UTC)
        db.commit()

        step = DurableStep(db, row)
        try:
            result = fn(step)
            row.status = "completed"
            row.last_error = None
            row.step_results = {**(row.step_results or {}), "__result__": result}
            row.updated_at = datetime.now(UTC)
            db.add(row)
            db.commit()
            return {"event": name, "event_id": event_id, "status": "completed", "result": result}
        except Exception as exc:
            db.rollback()
            row = db.query(InngestEvent).filter(InngestEvent.event_id == event_id).one()
            row.status = "failed"
            row.last_error = str(exc)
            row.updated_at = datetime.now(UTC)
            db.add(row)
            db.commit()
            raise
