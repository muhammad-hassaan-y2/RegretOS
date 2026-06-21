from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

RiskLevel = Literal["low", "medium", "high"]


class DecisionSimulationCreate(BaseModel):
    decision_title: str = Field(min_length=3, max_length=180)
    description: str = Field(min_length=10, max_length=1600)
    deadline_date: date
    estimated_weekly_hours: float = Field(ge=0.5, le=80)
    current_workload_level: int = Field(ge=0, le=100)
    sleep_level: int = Field(ge=1, le=10, description="1 means depleted, 10 means well-rested")
    stress_level: int = Field(ge=1, le=10)


class SimulationResult(BaseModel):
    future_impact_score: int
    sleep_risk: RiskLevel
    stress_risk: RiskLevel
    deadline_conflict_risk: RiskLevel
    predicted_regret_window: str
    recommendation: str
    explanation: str
    rules_used: list[dict]


class DecisionSimulationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    decision_title: str
    description: str
    deadline_date: date
    estimated_weekly_hours: float
    current_workload_level: int
    sleep_level: int
    stress_level: int
    future_impact_score: int
    sleep_risk: RiskLevel
    stress_risk: RiskLevel
    deadline_conflict_risk: RiskLevel
    predicted_regret_window: str
    recommendation: str
    explanation: str
    input_payload: dict
    output_payload: dict
    created_at: datetime


class SimulationListResponse(BaseModel):
    items: list[DecisionSimulationOut]
