from __future__ import annotations

import json
from datetime import date
from typing import Any, Protocol

from sqlalchemy.orm import Session

from app.agents.drift_detector import DriftDetector
from app.agents.orchestrator import Orchestrator
from app.db.session import SessionLocal
from app.mcp.memory_tools import MemoryTools
from app.models.memory import Baseline, DailySignal, InngestEvent
from app.models.user import User
from app.schemas.memory import DailySignalCreate
from app.services.memory_ingestion import ingest_memory_attachment, payload_from_event


class StepLike(Protocol):
    def run(self, name: str, fn: Any) -> Any: ...

    def sleep(self, name: str, seconds: int) -> None: ...


class LocalStep:
    def run(self, name: str, fn: Any) -> Any:
        return fn()

    def sleep(self, name: str, seconds: int) -> None:
        return None


class DurableStep:
    """Small durable-step adapter backed by the inngest_events row.

    Serializable step results are memoized so retries can resume without repeating completed work.
    Non-serializable objects still run normally, which keeps ORM loading simple while preserving
    durability for external side effects and workflow outputs.
    """

    def __init__(self, db: Session, event: InngestEvent) -> None:
        self.db = db
        self.event = event

    def run(self, name: str, fn: Any) -> Any:
        results = dict(self.event.step_results or {})
        if name in results:
            return results[name]
        value = fn()
        if not _is_json_value(value):
            return value
        json.dumps(value)
        results[name] = value
        self.event.step_results = results
        self.db.add(self.event)
        self.db.commit()
        return value

    def sleep(self, name: str, seconds: int) -> None:
        results = dict(self.event.step_results or {})
        if name not in results:
            results[name] = {"memoized_sleep_seconds": seconds, "status": "scheduled"}
            self.event.step_results = results
            self.db.add(self.event)
            self.db.commit()
        return None


def _is_json_value(value: Any) -> bool:
    if value is None or isinstance(value, str | int | float | bool):
        return True
    if isinstance(value, list):
        return all(_is_json_value(item) for item in value)
    if isinstance(value, dict):
        return all(isinstance(key, str) and _is_json_value(item) for key, item in value.items())
    return False


def manual_check_in_function(event: dict[str, Any], step: StepLike | None = None) -> dict[str, Any]:
    step = step or LocalStep()
    with SessionLocal() as db:
        user = step.run("load-user", lambda: db.get(User, event["user_id"]))
        if user is None:
            raise ValueError("User not found.")
        payload = DailySignalCreate(**event["signal"])
        result = step.run(
            "run-orchestrator-signal-pipeline",
            lambda: _run_signal_pipeline_result(db, user, payload),
        )
        step.run("commit-signal-pipeline", db.commit)
        return result


def nightly_cron_sweep_function(event: dict[str, Any] | None = None, step: StepLike | None = None) -> dict[str, Any]:
    step = step or LocalStep()
    with SessionLocal() as db:
        signal_date = date.fromisoformat(event["signal_date"]) if event and event.get("signal_date") else date.today()
        user_ids = step.run(
            "load-users-with-signal-today",
            lambda: MemoryTools(db).users_with_signal_on_date(signal_date),
        )
        results = []
        for user_id in user_ids:
            results.append(
                step.run(
                    f"rollup-and-check-drift-{user_id}",
                    lambda user_id=user_id: _check_user_drift_isolated(user_id),
                )
            )
        return {"signal_date": signal_date.isoformat(), "checked_users": len(user_ids), "results": results}


def delayed_outcome_followup_function(event: dict[str, Any], step: StepLike | None = None) -> dict[str, Any]:
    step = step or LocalStep()
    # Inngest workflow state: this sleep is memoized by Inngest for the run, not stored as user memory.
    step.sleep("wait-14-days-after-decision", 14 * 24 * 60 * 60)
    return step.run(
        "enqueue-outcome-followup",
        lambda: {
            "decision_id": event["decision_id"],
            "user_id": event["user_id"],
            "status": "followup_due",
        },
    )


def memory_attachment_function(event: dict[str, Any], step: StepLike | None = None) -> dict[str, Any]:
    step = step or LocalStep()
    with SessionLocal() as db:
        user = step.run("load-user", lambda: db.get(User, event["user_id"]))
        if user is None:
            raise ValueError("User not found.")
        payload = payload_from_event(event)
        result = step.run(
            "embed-and-save-memory-attachment",
            lambda: _ingest_memory_attachment_result(db, user.id, payload),
        )
        step.run("commit-memory-attachment", db.commit)
        return result


def _run_signal_pipeline_result(db: Session, user: User, payload: DailySignalCreate) -> dict[str, Any]:
    signal, _trace = Orchestrator(db).run_signal_pipeline(user, payload)
    return {"signal_id": signal.id, "drift_flag": signal.drift_flag, "should_resimulate": signal.should_resimulate}


def _ingest_memory_attachment_result(db: Session, user_id: str, payload) -> dict[str, Any]:
    attachment = ingest_memory_attachment(db, user_id, payload)
    return {"attachment_id": attachment.id, "source_type": attachment.source_type}


def _check_user_drift_isolated(user_id: str) -> dict[str, Any]:
    with SessionLocal() as db:
        try:
            result = _check_user_drift(db, user_id)
            db.commit()
            return result
        except Exception as exc:
            db.rollback()
            return {"user_id": user_id, "status": "failed", "reason": str(exc)}


def _check_user_drift(db: Session, user_id: str) -> dict[str, Any]:
    tools = MemoryTools(db)
    baseline = db.query(Baseline).filter(Baseline.user_id == user_id).one_or_none()
    latest = (
        db.query(DailySignal)
        .filter(DailySignal.user_id == user_id)
        .order_by(DailySignal.signal_date.desc(), DailySignal.created_at.desc())
        .first()
    )
    if baseline is None or latest is None:
        return {"user_id": user_id, "status": "skipped", "reason": "missing baseline or signals"}
    baseline = tools.update_rolling_baseline(user_id, baseline.rolling_window_days)
    if baseline is None:
        return {"user_id": user_id, "status": "skipped", "reason": "missing baseline"}
    result = DriftDetector(db).evaluate(user_id, latest, baseline)
    DriftDetector(db).write_result(latest, result)
    return {
        "user_id": user_id,
        "status": "checked",
        "drift_flag": result.flag,
        "baseline_rollup_at": baseline.last_rollup_at.isoformat() if baseline.last_rollup_at else None,
    }


# Calendar webhook design only:
# A production calendar connector would use OAuth to subscribe to provider webhooks, normalize
# created/updated/deleted calendar events into DailySignal fields such as open_commitments and
# deadline pressure, then dispatch the same manual_check_in_function pipeline. It is intentionally
# not implemented for this hackathon build because OAuth consent and provider review would consume
# time without improving the core reasoning demo.
