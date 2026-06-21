from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.workflow import Workflow
from app.schemas.workflow import WorkflowCreate, WorkflowListResponse, WorkflowOut, WorkflowUpdate
from app.services.simulation_engine import WorkflowSimulationInput, simulate_workflow

router = APIRouter(prefix="/workflows", tags=["workflows"])


def _engine_input(payload: WorkflowCreate) -> WorkflowSimulationInput:
    return WorkflowSimulationInput(**payload.model_dump())


def _apply_result(workflow: Workflow, payload: WorkflowCreate) -> None:
    result = simulate_workflow(_engine_input(payload))
    workflow.title = payload.title.strip()
    workflow.description = payload.description.strip()
    workflow.category = payload.category.strip()
    workflow.weekly_hours = payload.weekly_hours
    workflow.duration_weeks = payload.duration_weeks
    workflow.deadline = payload.deadline
    workflow.workload_level = payload.workload_level
    workflow.sleep_level = payload.sleep_level
    workflow.stress_level = payload.stress_level
    workflow.focus_level = payload.focus_level
    workflow.confidence_level = payload.confidence_level
    workflow.status = payload.status
    workflow.future_impact_score = result.future_impact_score
    workflow.sleep_risk = result.sleep_risk
    workflow.stress_risk = result.stress_risk
    workflow.deadline_conflict_risk = result.deadline_conflict_risk
    workflow.predicted_regret_window = result.predicted_regret_window
    workflow.recommendation = result.recommendation
    workflow.explanation_points = result.explanation_points
    workflow.timeline = result.timeline
    workflow.updated_at = datetime.now(UTC)


def _workflow_to_create(workflow: Workflow, update: WorkflowUpdate) -> WorkflowCreate:
    current = {
        "title": workflow.title,
        "description": workflow.description,
        "category": workflow.category,
        "weekly_hours": workflow.weekly_hours,
        "duration_weeks": workflow.duration_weeks,
        "deadline": workflow.deadline,
        "workload_level": workflow.workload_level,
        "sleep_level": workflow.sleep_level,
        "stress_level": workflow.stress_level,
        "focus_level": workflow.focus_level,
        "confidence_level": workflow.confidence_level,
        "status": workflow.status,
    }
    current.update(update.model_dump(exclude_unset=True))
    return WorkflowCreate(**current)


@router.get("", response_model=WorkflowListResponse)
def list_workflows(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowListResponse:
    items = (
        db.query(Workflow)
        .filter(Workflow.user_id == current_user.id)
        .order_by(Workflow.updated_at.desc())
        .all()
    )
    return WorkflowListResponse(items=[WorkflowOut.model_validate(item) for item in items])


@router.post("", response_model=WorkflowOut, status_code=status.HTTP_201_CREATED)
def create_workflow(
    payload: WorkflowCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowOut:
    result = simulate_workflow(_engine_input(payload))
    workflow = Workflow(
        user_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category.strip(),
        weekly_hours=payload.weekly_hours,
        duration_weeks=payload.duration_weeks,
        deadline=payload.deadline,
        workload_level=payload.workload_level,
        sleep_level=payload.sleep_level,
        stress_level=payload.stress_level,
        focus_level=payload.focus_level,
        confidence_level=payload.confidence_level,
        status=payload.status,
        future_impact_score=result.future_impact_score,
        sleep_risk=result.sleep_risk,
        stress_risk=result.stress_risk,
        deadline_conflict_risk=result.deadline_conflict_risk,
        predicted_regret_window=result.predicted_regret_window,
        recommendation=result.recommendation,
        explanation_points=result.explanation_points,
        timeline=result.timeline,
    )
    db.add(workflow)
    db.commit()
    db.refresh(workflow)
    return WorkflowOut.model_validate(workflow)


@router.get("/{workflow_id}", response_model=WorkflowOut)
def get_workflow(
    workflow_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowOut:
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.user_id == current_user.id)
        .one_or_none()
    )
    if workflow is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found.")
    return WorkflowOut.model_validate(workflow)


@router.put("/{workflow_id}", response_model=WorkflowOut)
def update_workflow(
    workflow_id: str,
    payload: WorkflowUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowOut:
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.user_id == current_user.id)
        .one_or_none()
    )
    if workflow is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found.")
    merged = _workflow_to_create(workflow, payload)
    _apply_result(workflow, merged)
    db.commit()
    db.refresh(workflow)
    return WorkflowOut.model_validate(workflow)


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workflow(
    workflow_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.user_id == current_user.id)
        .one_or_none()
    )
    if workflow is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found.")
    db.delete(workflow)
    db.commit()
