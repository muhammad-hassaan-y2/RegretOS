from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

DriftFlag = Literal["ok", "caution", "danger"]
OptionKey = Literal["A", "B"]
TrajectoryTrack = Literal["optimistic", "realistic", "risky"]


class CalibrationAnswer(BaseModel):
    question_id: str = Field(min_length=2, max_length=80)
    answer: str = Field(min_length=1, max_length=600)


class BaselineCreate(BaseModel):
    avg_sleep_hours: float = Field(ge=0, le=14)
    min_sleep_hours: float = Field(ge=0, le=14)
    current_open_commitments: int = Field(ge=0, le=80)
    weekly_deep_work_hours: float = Field(ge=0, le=100)
    weekly_creative_output_score: int = Field(ge=1, le=10)
    current_cognitive_load: int = Field(ge=0, le=100)
    workload_pattern_label: str = Field(default="calibrating", min_length=2, max_length=80)
    burnout_history_flag: bool = False
    rolling_window_days: int = Field(default=14, ge=3, le=45)
    stress_threshold: int = Field(default=7, ge=1, le=10)
    focus_threshold: int = Field(default=5, ge=1, le=10)
    overload_signals: list[str] = Field(default_factory=list, max_length=12)
    calibration_answers: list[CalibrationAnswer] = Field(default_factory=list, max_length=15)


class BaselineOut(BaselineCreate):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    baseline_snapshot: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    last_rollup_at: datetime | None = None


class DailySignalCreate(BaseModel):
    signal_date: date = Field(default_factory=date.today)
    sleep_hours: float = Field(ge=0, le=14)
    tasks_completed: int = Field(ge=0, le=80)
    tasks_planned: int = Field(ge=0, le=80)
    mood: int = Field(ge=1, le=5)
    open_commitments: int = Field(ge=0, le=80)
    stress_level: int = Field(ge=1, le=10)
    focus_level: int = Field(ge=1, le=10)
    free_text: str | None = Field(default=None, max_length=1600)


class DailySignalOut(DailySignalCreate):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    drift_flag: DriftFlag
    drift_reasoning: str
    trend_summary: dict[str, Any]
    should_resimulate: bool
    created_at: datetime


class DecisionCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    prompt: str = Field(min_length=10, max_length=2000)
    category: str = Field(default="commitment", min_length=2, max_length=80)
    option_a_label: str = Field(min_length=1, max_length=120)
    option_a_description: str = Field(min_length=5, max_length=1600)
    option_a_weekly_hours: float = Field(default=6, ge=0, le=80)
    option_b_label: str = Field(min_length=1, max_length=120)
    option_b_description: str = Field(min_length=5, max_length=1600)
    option_b_weekly_hours: float = Field(default=2, ge=0, le=80)
    deadline: date | None = None

    @model_validator(mode="after")
    def options_must_differ(self) -> "DecisionCreate":
        if self.option_a_label.strip().lower() == self.option_b_label.strip().lower():
            raise ValueError("Option labels must be different.")
        return self


class MemoryAttachmentCreate(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    source_type: str = Field(default="paperclip", min_length=2, max_length=40)
    content_text: str = Field(min_length=20, max_length=12000)
    source_metadata: dict[str, Any] = Field(default_factory=dict)


class MemoryAttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    title: str
    source_type: str
    content_text: str
    source_metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class TrajectoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    decision_id: str
    option_key: OptionKey
    option_label: str
    track: TrajectoryTrack
    confidence_score: int
    pattern_evidence: list[str]
    insight: str
    weeks: list[dict[str, Any]]
    created_at: datetime


class DecisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    title: str
    prompt: str
    category: str
    option_a_label: str
    option_a_description: str
    option_a_weekly_hours: float
    option_b_label: str
    option_b_description: str
    option_b_weekly_hours: float
    deadline: date | None
    status: str
    selected_option: str | None
    selected_at: datetime | None
    context_snapshot: dict[str, Any]
    orchestrator_payload: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    trajectories: list[TrajectoryOut] = Field(default_factory=list)


class DecisionChoiceCreate(BaseModel):
    selected_option: OptionKey


class OutcomeCreate(BaseModel):
    actual_outcome: str = Field(min_length=5, max_length=1600)
    regret_level: int = Field(ge=1, le=10)
    sleep_impact: int = Field(ge=1, le=10)
    stress_impact: int = Field(ge=1, le=10)
    what_happened: str = Field(min_length=10, max_length=2000)
    recorded_after_days: int = Field(default=14, ge=0, le=365)


class OutcomeOut(OutcomeCreate):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    decision_id: str
    model_accuracy: str
    created_at: datetime


class ReflectiveInsightOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: str
    insight: str
    evidence_summary: dict[str, Any]
    model_calibration: dict[str, Any]
    updated_at: datetime


class AgentRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    trigger_type: str
    decision_id: str | None
    signal_id: str | None
    pipeline_trace: list[dict[str, Any]]
    final_payload: dict[str, Any]
    created_at: datetime


class DashboardMemoryOut(BaseModel):
    baseline: BaselineOut | None
    latest_signal: DailySignalOut | None
    active_decision: DecisionOut | None
    reflective_insight: ReflectiveInsightOut | None
    drift_flag: DriftFlag
    recent_agent_runs: list[AgentRunOut]
    recent_memory_attachments: list[MemoryAttachmentOut] = Field(default_factory=list)
