from __future__ import annotations

from app.schemas.simulation import DecisionSimulationCreate, SimulationResult
from app.services.simulation_engine import WorkflowSimulationInput, simulate_workflow


def simulate_decision(payload: DecisionSimulationCreate) -> SimulationResult:
    result = simulate_workflow(
        WorkflowSimulationInput(
            title=payload.decision_title,
            description=payload.description,
            category="decision",
            weekly_hours=payload.estimated_weekly_hours,
            duration_weeks=4,
            deadline=payload.deadline_date,
            workload_level=payload.current_workload_level,
            sleep_level=payload.sleep_level,
            stress_level=payload.stress_level,
            focus_level=5,
            confidence_level=6,
            status="draft",
        )
    )

    return SimulationResult(
        future_impact_score=result.future_impact_score,
        sleep_risk=result.sleep_risk,
        stress_risk=result.stress_risk,
        deadline_conflict_risk=result.deadline_conflict_risk,
        predicted_regret_window=result.predicted_regret_window,
        recommendation=result.recommendation,
        explanation=" ".join(result.explanation_points),
        rules_used=[
            {"rule": f"explanation_{index + 1}", "reason": point}
            for index, point in enumerate(result.explanation_points)
        ],
    )
