from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


DeadlinePressure = Literal["low", "medium", "high"]
PatternDomain = Literal["sleep", "workload", "commitments", "creative_output", "cognitive_load"]
PatternStrength = Literal["low", "medium", "high"]
ScenarioName = Literal["optimistic", "realistic", "history_suggests"]
Confidence = Literal["low", "medium", "high"]
AgentStatus = Literal["completed", "demo", "skipped", "failed"]
OutcomeStatus = Literal[
    "better_than_expected",
    "as_expected",
    "worse_than_expected",
    "abandoned",
    "still_pending",
]


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=8, max_length=200)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=120)
    password: str


class AuthResponse(BaseModel):
    token: str
    user: dict


class Pattern(BaseModel):
    pattern: str
    domain: PatternDomain
    strength: PatternStrength


class BaselineIn(BaseModel):
    avg_sleep_hours: float = Field(ge=0, le=12)
    min_sleep_hours: float = Field(ge=0, le=12)
    current_open_commitments: int = Field(ge=0, le=40)
    weekly_deep_work_hours: float = Field(ge=0, le=80)
    weekly_creative_output_score: float = Field(ge=0, le=10)
    current_cognitive_load: int = Field(ge=0, le=100)
    overload_signals: list[str] = Field(default_factory=list, max_length=10)
    past_patterns: list[Pattern] = Field(default_factory=list, max_length=15)


class DecisionIn(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=12, max_length=2000)
    extra_hours_per_week: float = Field(ge=0, le=80)
    duration_weeks: int = Field(ge=1, le=12)
    deadline_pressure: DeadlinePressure
    requires_evening_work: bool
    reversible: bool


class OutcomeIn(BaseModel):
    status: OutcomeStatus
    what_happened: str = Field(min_length=10, max_length=1200)
    regret_level: int = Field(ge=0, le=10)
    lesson: str = Field(min_length=3, max_length=600)
    would_repeat: bool
    recorded_after_days: int = Field(ge=0, le=120)
    actual_sleep_hours: float | None = Field(default=None, ge=0, le=12)
    actual_cognitive_load: int | None = Field(default=None, ge=0, le=100)


class WeeklyProjection(BaseModel):
    week: int = Field(ge=1, le=12)
    projected_sleep_hours: float = Field(ge=0, le=12)
    projected_open_commitments: int = Field(ge=0, le=60)
    projected_deep_work_hours: float = Field(ge=0, le=100)
    projected_creative_output_score: float = Field(ge=0, le=10)
    cognitive_load: int = Field(ge=0, le=100)
    overload_flags: list[str] = Field(default_factory=list)


class Trajectory(BaseModel):
    scenario: ScenarioName
    summary: str
    confidence: Confidence
    weekly: list[WeeklyProjection] = Field(min_length=4, max_length=4)
    evidence_used: list[str]
    likely_regret: str
    possible_upside: str


class SimulationOutput(BaseModel):
    decision_title: str
    memory_read: str
    trajectories: list[Trajectory] = Field(min_length=3, max_length=3)
    key_tradeoff: str
    human_handoff: str
    confidence_note: str
    audit_note: str


class AgentTraceStep(BaseModel):
    agent: str
    role: str
    status: AgentStatus
    summary: str
    confidence: Confidence
    evidence: list[str] = Field(default_factory=list)


class SimulationResponse(BaseModel):
    decision_id: str
    mode: Literal["live_gemini", "transparent_demo"]
    agent_trace: list[AgentTraceStep]
    result: SimulationOutput


class PriorityOutput(BaseModel):
    attention_rank: Literal["low", "medium", "high", "urgent"]
    risk_score: int = Field(ge=0, le=100)
    immediate_attention: list[str] = Field(default_factory=list)
    rationale: str
    confidence: Confidence


class ContextOutput(BaseModel):
    memory_summary: str
    matching_patterns: list[str] = Field(default_factory=list)
    missing_context: list[str] = Field(default_factory=list)
    confidence: Confidence


class WellbeingOutput(BaseModel):
    overload_risk: Literal["low", "medium", "high", "critical"]
    overload_signals: list[str] = Field(default_factory=list)
    protective_constraints: list[str] = Field(default_factory=list)
    confidence: Confidence


class ApiError(BaseModel):
    detail: str
