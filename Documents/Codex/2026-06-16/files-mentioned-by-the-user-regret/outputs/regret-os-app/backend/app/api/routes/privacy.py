from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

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
    OutcomeFollowup,
    ReflectiveInsight,
    Trajectory,
)
from app.models.simulation import DecisionSimulation
from app.models.user import PasswordResetToken, User
from app.models.workflow import Workflow

router = APIRouter(prefix="/privacy", tags=["privacy"])


def _rows(rows: list[Any]) -> list[dict[str, Any]]:
    result = []
    for row in rows:
        data = {}
        for column in row.__table__.columns:
            value = getattr(row, column.name)
            data[column.name] = value.isoformat() if hasattr(value, "isoformat") else value
        result.append(data)
    return result


def _iso(value: Any) -> Any:
    return value.isoformat() if hasattr(value, "isoformat") else value


@router.get("/export")
def export_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    user_data = {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "created_at": _iso(current_user.created_at),
    }
    return {
        "user": user_data,
        "baseline": _rows(db.query(Baseline).filter(Baseline.user_id == current_user.id).all()),
        "daily_signals": _rows(db.query(DailySignal).filter(DailySignal.user_id == current_user.id).all()),
        "decisions": _rows(db.query(DecisionRecord).filter(DecisionRecord.user_id == current_user.id).all()),
        "memory_attachments": _rows(db.query(MemoryAttachment).filter(MemoryAttachment.user_id == current_user.id).all()),
        "trajectories": _rows(db.query(Trajectory).filter(Trajectory.user_id == current_user.id).all()),
        "outcomes": _rows(db.query(OutcomeFollowup).filter(OutcomeFollowup.user_id == current_user.id).all()),
        "reflective_insights": _rows(db.query(ReflectiveInsight).filter(ReflectiveInsight.user_id == current_user.id).all()),
        "agent_runs": _rows(db.query(AgentRun).filter(AgentRun.user_id == current_user.id).all()),
        "governance_runs": _rows(db.query(GovernanceRun).filter(GovernanceRun.user_id == current_user.id).all()),
        "workflow_mvp": _rows(db.query(Workflow).filter(Workflow.user_id == current_user.id).all()),
        "legacy_simulations": _rows(db.query(DecisionSimulation).filter(DecisionSimulation.user_id == current_user.id).all()),
        "audit": _rows(db.query(AuditLog).filter(AuditLog.user_id == current_user.id).all()),
    }


@router.delete("/account")
def delete_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    for model in (
        PasswordResetToken,
        GovernanceRun,
        AgentRun,
        ReflectiveInsight,
        OutcomeFollowup,
        Trajectory,
        MemoryAttachment,
        DecisionRecord,
        DailySignal,
        Baseline,
        Workflow,
        DecisionSimulation,
        AuditLog,
    ):
        db.query(model).filter(model.user_id == current_user.id).delete()
    db.delete(current_user)
    db.commit()
    return {"ok": True}
