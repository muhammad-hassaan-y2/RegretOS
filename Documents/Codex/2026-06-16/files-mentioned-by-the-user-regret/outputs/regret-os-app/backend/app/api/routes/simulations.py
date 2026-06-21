from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.simulation import DecisionSimulation
from app.models.user import User
from app.schemas.simulation import (
    DecisionSimulationCreate,
    DecisionSimulationOut,
    SimulationListResponse,
)
from app.services.simulation import simulate_decision

router = APIRouter(prefix="/simulations", tags=["simulations"])


@router.post("", response_model=DecisionSimulationOut, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: DecisionSimulationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DecisionSimulationOut:
    result = simulate_decision(payload)
    input_payload = payload.model_dump(mode="json")
    output_payload = result.model_dump()
    simulation = DecisionSimulation(
        user_id=current_user.id,
        decision_title=payload.decision_title.strip(),
        description=payload.description.strip(),
        deadline_date=payload.deadline_date,
        estimated_weekly_hours=payload.estimated_weekly_hours,
        current_workload_level=payload.current_workload_level,
        sleep_level=payload.sleep_level,
        stress_level=payload.stress_level,
        future_impact_score=result.future_impact_score,
        sleep_risk=result.sleep_risk,
        stress_risk=result.stress_risk,
        deadline_conflict_risk=result.deadline_conflict_risk,
        predicted_regret_window=result.predicted_regret_window,
        recommendation=result.recommendation,
        explanation=result.explanation,
        input_payload=input_payload,
        output_payload=output_payload,
    )
    db.add(simulation)
    db.flush()
    db.add(
        AuditLog(
            user_id=current_user.id,
            simulation_id=simulation.id,
            action="decision_simulation_created",
            detail="Rule-based future impact forecast generated.",
            input_factors=input_payload,
            rules_used=result.rules_used,
            final_recommendation=result.recommendation,
        )
    )
    db.commit()
    db.refresh(simulation)
    return DecisionSimulationOut.model_validate(simulation)


@router.get("", response_model=SimulationListResponse)
def list_simulations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SimulationListResponse:
    simulations = (
        db.query(DecisionSimulation)
        .filter(DecisionSimulation.user_id == current_user.id)
        .order_by(DecisionSimulation.created_at.desc())
        .all()
    )
    return SimulationListResponse(items=[DecisionSimulationOut.model_validate(item) for item in simulations])


@router.get("/{simulation_id}", response_model=DecisionSimulationOut)
def get_simulation(
    simulation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DecisionSimulationOut:
    simulation = (
        db.query(DecisionSimulation)
        .filter(DecisionSimulation.id == simulation_id, DecisionSimulation.user_id == current_user.id)
        .one_or_none()
    )
    if simulation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found.")
    return DecisionSimulationOut.model_validate(simulation)
