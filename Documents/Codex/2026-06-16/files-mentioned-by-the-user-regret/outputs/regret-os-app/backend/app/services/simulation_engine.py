from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

RiskLevel = Literal["low", "medium", "high"]


@dataclass(frozen=True)
class WorkflowSimulationInput:
    title: str
    description: str
    category: str
    weekly_hours: float
    duration_weeks: int
    deadline: date
    workload_level: int
    sleep_level: int
    stress_level: int
    focus_level: int
    confidence_level: int
    status: str


@dataclass(frozen=True)
class WorkflowSimulationResult:
    future_impact_score: int
    sleep_risk: RiskLevel
    stress_risk: RiskLevel
    deadline_conflict_risk: RiskLevel
    predicted_regret_window: str
    recommendation: str
    explanation_points: list[str]
    timeline: list[dict]


def _risk(score: float) -> RiskLevel:
    if score >= 75:
        return "high"
    if score >= 48:
        return "medium"
    return "low"


def _deadline_pressure(deadline: date) -> tuple[int, str, int]:
    days_until = (deadline - date.today()).days
    if days_until <= 7:
        return 24, "Deadline is inside the next week.", days_until
    if days_until <= 21:
        return 15, "Deadline lands inside the next two-to-three week pressure window.", days_until
    if days_until <= 45:
        return 8, "Deadline is outside the immediate week but inside a near-term planning window.", days_until
    return 3, "Deadline is far enough away to plan deliberately.", days_until


def simulate_workflow(payload: WorkflowSimulationInput) -> WorkflowSimulationResult:
    deadline_points, deadline_reason, days_until = _deadline_pressure(payload.deadline)
    workload_points = payload.workload_level * 0.32
    hours_points = min(payload.weekly_hours * 3.1, 30)
    duration_points = min(payload.duration_weeks * 1.5, 16)
    stress_points = payload.stress_level * 3.5
    sleep_points = (10 - payload.sleep_level) * 3.8
    focus_points = (10 - payload.focus_level) * 2.4
    uncertainty_points = (10 - payload.confidence_level) * 1.8

    raw_score = (
        workload_points
        + hours_points
        + duration_points
        + stress_points
        + sleep_points
        + focus_points
        + uncertainty_points
        + deadline_points
    )
    future_impact_score = max(1, min(100, round(raw_score)))

    sleep_score = (10 - payload.sleep_level) * 8 + payload.weekly_hours * 3.4 + payload.stress_level * 2.2
    stress_score = payload.stress_level * 8 + payload.workload_level * 0.28 + payload.weekly_hours * 2.1
    deadline_score = deadline_points * 3 + payload.workload_level * 0.24 + payload.weekly_hours * 2.4

    sleep_risk = _risk(sleep_score)
    stress_risk = _risk(stress_score)
    deadline_conflict_risk = _risk(deadline_score)

    if future_impact_score >= 82:
        regret_window = "1-2 weeks"
        recommendation = "Do not accept this as-is. Defer, reduce scope, or remove another commitment first."
    elif future_impact_score >= 62:
        regret_window = "2-3 weeks"
        recommendation = "Proceed only with a rollback point, capped hours, and protected recovery blocks."
    elif future_impact_score >= 42:
        regret_window = "3-4 weeks"
        recommendation = "Proceed with a weekly review and a clear limit on extra hours."
    else:
        regret_window = "Low risk over 4 weeks"
        recommendation = "This looks manageable if the estimate is honest and sleep stays protected."

    explanation_points = [
        f"Workload is {payload.workload_level}/100 before adding this workflow.",
        f"This adds {payload.weekly_hours:g} hours per week for {payload.duration_weeks} week(s).",
        f"Sleep reserve is {payload.sleep_level}/10 and stress is {payload.stress_level}/10.",
        f"{deadline_reason} Days until deadline: {days_until}.",
        f"Confidence is {payload.confidence_level}/10, so uncertainty is included in the impact score.",
    ]

    timeline = []
    for week in range(1, min(max(payload.duration_weeks, 1), 8) + 1):
        multiplier = week / max(payload.duration_weeks, 1)
        timeline.append(
            {
                "week": week,
                "workload": max(0, min(100, round(payload.workload_level + payload.weekly_hours * 1.8 + multiplier * 8))),
                "sleep": max(1, min(10, round(payload.sleep_level - multiplier * max(payload.weekly_hours / 10, 1), 1))),
                "stress": max(1, min(10, round(payload.stress_level + multiplier * 2.1, 1))),
                "focus": max(1, min(10, round(payload.focus_level - multiplier * 1.6, 1))),
            }
        )

    return WorkflowSimulationResult(
        future_impact_score=future_impact_score,
        sleep_risk=sleep_risk,
        stress_risk=stress_risk,
        deadline_conflict_risk=deadline_conflict_risk,
        predicted_regret_window=regret_window,
        recommendation=recommendation,
        explanation_points=explanation_points,
        timeline=timeline,
    )
