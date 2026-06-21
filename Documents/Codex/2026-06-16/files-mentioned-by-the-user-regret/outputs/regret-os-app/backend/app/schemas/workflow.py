from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

RiskLevel = Literal["low", "medium", "high"]
WorkflowStatus = Literal["draft", "active", "paused", "completed", "declined"]


class WorkflowCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(min_length=10, max_length=1600)
    category: str = Field(default="academic", min_length=2, max_length=80)
    weekly_hours: float = Field(ge=0.5, le=80)
    duration_weeks: int = Field(ge=1, le=52)
    deadline: date
    workload_level: int = Field(ge=0, le=100)
    sleep_level: int = Field(ge=1, le=10)
    stress_level: int = Field(ge=1, le=10)
    focus_level: int = Field(ge=1, le=10)
    confidence_level: int = Field(ge=1, le=10)
    status: WorkflowStatus = "draft"


class WorkflowUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=180)
    description: str | None = Field(default=None, min_length=10, max_length=1600)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    weekly_hours: float | None = Field(default=None, ge=0.5, le=80)
    duration_weeks: int | None = Field(default=None, ge=1, le=52)
    deadline: date | None = None
    workload_level: int | None = Field(default=None, ge=0, le=100)
    sleep_level: int | None = Field(default=None, ge=1, le=10)
    stress_level: int | None = Field(default=None, ge=1, le=10)
    focus_level: int | None = Field(default=None, ge=1, le=10)
    confidence_level: int | None = Field(default=None, ge=1, le=10)
    status: WorkflowStatus | None = None


class WorkflowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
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
    status: WorkflowStatus
    future_impact_score: int
    sleep_risk: RiskLevel
    stress_risk: RiskLevel
    deadline_conflict_risk: RiskLevel
    predicted_regret_window: str
    recommendation: str
    explanation_points: list[str]
    timeline: list[dict]
    created_at: datetime
    updated_at: datetime


class WorkflowListResponse(BaseModel):
    items: list[WorkflowOut]
