from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.agents.orchestrator import Orchestrator
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.memory import (
    AgentRun,
    Baseline,
    DailySignal,
    DecisionRecord,
    GovernanceRun,
    MemoryAttachment,
    ReflectiveInsight,
    Trajectory,
)
from app.models.user import User
from app.schemas.memory import (
    AgentRunOut,
    BaselineCreate,
    BaselineOut,
    DailySignalCreate,
    DailySignalOut,
    DashboardMemoryOut,
    DecisionChoiceCreate,
    DecisionCreate,
    DecisionOut,
    MemoryAttachmentCreate,
    MemoryAttachmentOut,
    OutcomeCreate,
    OutcomeOut,
    ReflectiveInsightOut,
    TrajectoryOut,
)
from app.services.memory_ingestion import ingest_memory_attachment

router = APIRouter(tags=["memory-agents"])


def _baseline_snapshot(payload: BaselineCreate) -> dict[str, Any]:
    return {
        "avg_sleep_hours": payload.avg_sleep_hours,
        "min_sleep_hours": payload.min_sleep_hours,
        "current_open_commitments": payload.current_open_commitments,
        "weekly_deep_work_hours": payload.weekly_deep_work_hours,
        "weekly_creative_output_score": payload.weekly_creative_output_score,
        "current_cognitive_load": payload.current_cognitive_load,
        "workload_pattern_label": payload.workload_pattern_label,
        "burnout_history_flag": payload.burnout_history_flag,
        "rolling_window_days": payload.rolling_window_days,
        "stress_threshold": payload.stress_threshold,
        "focus_threshold": payload.focus_threshold,
        "overload_signals": payload.overload_signals,
        "calibration_answer_count": len(payload.calibration_answers),
    }


def _decision_out(db: Session, decision: DecisionRecord) -> DecisionOut:
    trajectories = (
        db.query(Trajectory)
        .filter(Trajectory.decision_id == decision.id)
        .order_by(Trajectory.option_key.asc(), Trajectory.track.asc())
        .all()
    )
    data = DecisionOut.model_validate(decision).model_dump()
    data["trajectories"] = [TrajectoryOut.model_validate(item) for item in trajectories]
    return DecisionOut(**data)


def _get_decision_for_user(db: Session, user_id: str, decision_id: str) -> DecisionRecord:
    decision = (
        db.query(DecisionRecord)
        .filter(DecisionRecord.id == decision_id, DecisionRecord.user_id == user_id)
        .one_or_none()
    )
    if decision is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Decision not found.")
    return decision


@router.post("/baseline", response_model=BaselineOut)
def upsert_baseline(
    payload: BaselineCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaselineOut:
    data = payload.model_dump(mode="json")
    baseline = db.query(Baseline).filter(Baseline.user_id == current_user.id).one_or_none()
    if baseline is None:
        baseline = Baseline(user_id=current_user.id, **data)
        db.add(baseline)
    else:
        for key, value in data.items():
            setattr(baseline, key, value)
        baseline.updated_at = datetime.now(UTC)
    baseline.baseline_snapshot = _baseline_snapshot(payload)
    db.add(
        AuditLog(
            user_id=current_user.id,
            simulation_id=None,
            action="baseline_calibrated",
            detail="Structural memory baseline updated from onboarding calibration.",
            input_factors=data,
            rules_used=[{"agent": "Context Agent", "rule": "baseline_seeded_from_structured_answers"}],
            final_recommendation="Baseline available for future context retrieval.",
        )
    )
    db.commit()
    db.refresh(baseline)
    return BaselineOut.model_validate(baseline)


@router.get("/baseline", response_model=BaselineOut)
def get_baseline(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaselineOut:
    baseline = db.query(Baseline).filter(Baseline.user_id == current_user.id).one_or_none()
    if baseline is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Baseline not found.")
    return BaselineOut.model_validate(baseline)


@router.post("/signals", response_model=DailySignalOut, status_code=status.HTTP_201_CREATED)
def create_signal(
    payload: DailySignalCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailySignalOut:
    try:
        signal, _trace = Orchestrator(db).run_signal_pipeline(current_user, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    db.commit()
    db.refresh(signal)
    return DailySignalOut.model_validate(signal)


@router.get("/signals", response_model=list[DailySignalOut])
def list_signals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DailySignalOut]:
    rows = (
        db.query(DailySignal)
        .filter(DailySignal.user_id == current_user.id)
        .order_by(DailySignal.signal_date.desc(), DailySignal.created_at.desc())
        .limit(30)
        .all()
    )
    return [DailySignalOut.model_validate(item) for item in rows]


@router.post(
    "/memory/attachments",
    response_model=MemoryAttachmentOut,
    status_code=status.HTTP_201_CREATED,
)
def create_memory_attachment(
    payload: MemoryAttachmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MemoryAttachmentOut:
    attachment = ingest_memory_attachment(db, current_user.id, payload)
    db.commit()
    db.refresh(attachment)
    return MemoryAttachmentOut.model_validate(attachment)


@router.get("/memory/attachments", response_model=list[MemoryAttachmentOut])
def list_memory_attachments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MemoryAttachmentOut]:
    rows = (
        db.query(MemoryAttachment)
        .filter(MemoryAttachment.user_id == current_user.id)
        .order_by(MemoryAttachment.updated_at.desc())
        .limit(50)
        .all()
    )
    return [MemoryAttachmentOut.model_validate(item) for item in rows]


@router.get("/memory/attachments/{attachment_id}", response_model=MemoryAttachmentOut)
def get_memory_attachment(
    attachment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MemoryAttachmentOut:
    attachment = (
        db.query(MemoryAttachment)
        .filter(MemoryAttachment.id == attachment_id, MemoryAttachment.user_id == current_user.id)
        .one_or_none()
    )
    if attachment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory attachment not found.")
    return MemoryAttachmentOut.model_validate(attachment)


@router.post("/decisions", response_model=DecisionOut, status_code=status.HTTP_201_CREATED)
def create_decision(
    payload: DecisionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DecisionOut:
    try:
        decision, _trace = Orchestrator(db).run_decision_pipeline(current_user, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    db.commit()
    db.refresh(decision)
    return _decision_out(db, decision)


@router.get("/decisions", response_model=list[DecisionOut])
def list_decisions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DecisionOut]:
    decisions = (
        db.query(DecisionRecord)
        .filter(DecisionRecord.user_id == current_user.id)
        .order_by(DecisionRecord.updated_at.desc())
        .limit(40)
        .all()
    )
    return [_decision_out(db, item) for item in decisions]


@router.get("/decisions/{decision_id}", response_model=DecisionOut)
def get_decision(
    decision_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DecisionOut:
    return _decision_out(db, _get_decision_for_user(db, current_user.id, decision_id))


@router.post("/decisions/{decision_id}/choice", response_model=DecisionOut)
def record_choice(
    decision_id: str,
    payload: DecisionChoiceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DecisionOut:
    decision = _get_decision_for_user(db, current_user.id, decision_id)
    Orchestrator(db).record_choice(current_user, decision, payload.selected_option)
    db.commit()
    db.refresh(decision)
    return _decision_out(db, decision)


@router.post("/decisions/{decision_id}/outcome")
def record_outcome(
    decision_id: str,
    payload: OutcomeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    decision = _get_decision_for_user(db, current_user.id, decision_id)
    outcome, trace = Orchestrator(db).record_outcome(current_user, decision, payload)
    db.commit()
    db.refresh(outcome)
    return {
        "outcome": OutcomeOut.model_validate(outcome),
        "agent_trace": trace,
    }


@router.get("/dashboard/memory", response_model=DashboardMemoryOut)
def get_dashboard_memory(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardMemoryOut:
    baseline = db.query(Baseline).filter(Baseline.user_id == current_user.id).one_or_none()
    latest_signal = (
        db.query(DailySignal)
        .filter(DailySignal.user_id == current_user.id)
        .order_by(DailySignal.signal_date.desc(), DailySignal.created_at.desc())
        .first()
    )
    active_decision = (
        db.query(DecisionRecord)
        .filter(DecisionRecord.user_id == current_user.id)
        .order_by(DecisionRecord.updated_at.desc())
        .first()
    )
    reflective_insight = (
        db.query(ReflectiveInsight)
        .filter(ReflectiveInsight.user_id == current_user.id)
        .order_by(ReflectiveInsight.updated_at.desc())
        .first()
    )
    runs = (
        db.query(AgentRun)
        .filter(AgentRun.user_id == current_user.id)
        .order_by(AgentRun.created_at.desc())
        .limit(8)
        .all()
    )
    attachments = (
        db.query(MemoryAttachment)
        .filter(MemoryAttachment.user_id == current_user.id)
        .order_by(MemoryAttachment.updated_at.desc())
        .limit(6)
        .all()
    )
    drift_flag = latest_signal.drift_flag if latest_signal else "ok"
    return DashboardMemoryOut(
        baseline=BaselineOut.model_validate(baseline) if baseline else None,
        latest_signal=DailySignalOut.model_validate(latest_signal) if latest_signal else None,
        active_decision=_decision_out(db, active_decision) if active_decision else None,
        reflective_insight=ReflectiveInsightOut.model_validate(reflective_insight)
        if reflective_insight
        else None,
        drift_flag=drift_flag,
        recent_agent_runs=[AgentRunOut.model_validate(item) for item in runs],
        recent_memory_attachments=[MemoryAttachmentOut.model_validate(item) for item in attachments],
    )


@router.get("/audit")
def list_audit(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == current_user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "items": [
            {
                "id": item.id,
                "action": item.action,
                "detail": item.detail,
                "input_factors": item.input_factors,
                "rules_used": item.rules_used,
                "final_recommendation": item.final_recommendation,
                "created_at": item.created_at,
            }
            for item in rows
        ]
    }


@router.get("/governance")
def list_governance_runs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        db.query(GovernanceRun)
        .filter(GovernanceRun.user_id == current_user.id)
        .order_by(GovernanceRun.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "items": [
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
            for item in rows
        ]
    }
