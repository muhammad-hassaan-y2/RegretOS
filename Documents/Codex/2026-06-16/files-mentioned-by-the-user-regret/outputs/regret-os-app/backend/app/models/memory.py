from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import settings
from app.db.session import Base
from app.db.types import Vector


class Baseline(Base):
    __tablename__ = "baselines"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    avg_sleep_hours: Mapped[float] = mapped_column(Float, nullable=False)
    min_sleep_hours: Mapped[float] = mapped_column(Float, nullable=False)
    current_open_commitments: Mapped[int] = mapped_column(Integer, nullable=False)
    weekly_deep_work_hours: Mapped[float] = mapped_column(Float, nullable=False)
    weekly_creative_output_score: Mapped[int] = mapped_column(Integer, nullable=False)
    current_cognitive_load: Mapped[int] = mapped_column(Integer, nullable=False)
    workload_pattern_label: Mapped[str] = mapped_column(String(80), nullable=False, default="calibrating")
    burnout_history_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rolling_window_days: Mapped[int] = mapped_column(Integer, nullable=False, default=14)
    stress_threshold: Mapped[int] = mapped_column(Integer, nullable=False, default=7)
    focus_threshold: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    overload_signals: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    calibration_answers: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    baseline_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )
    last_rollup_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DailySignal(Base):
    __tablename__ = "daily_signals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    signal_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    sleep_hours: Mapped[float] = mapped_column(Float, nullable=False)
    tasks_completed: Mapped[int] = mapped_column(Integer, nullable=False)
    tasks_planned: Mapped[int] = mapped_column(Integer, nullable=False)
    mood: Mapped[int] = mapped_column(Integer, nullable=False)
    open_commitments: Mapped[int] = mapped_column(Integer, nullable=False)
    stress_level: Mapped[int] = mapped_column(Integer, nullable=False)
    focus_level: Mapped[int] = mapped_column(Integer, nullable=False)
    free_text: Mapped[str | None] = mapped_column(Text)
    drift_flag: Mapped[str] = mapped_column(String(24), nullable=False, default="ok")
    drift_reasoning: Mapped[str] = mapped_column(Text, nullable=False, default="")
    trend_summary: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    should_resimulate: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


class DecisionRecord(Base):
    __tablename__ = "decision_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    option_a_label: Mapped[str] = mapped_column(String(120), nullable=False)
    option_a_description: Mapped[str] = mapped_column(Text, nullable=False)
    option_a_weekly_hours: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    option_b_label: Mapped[str] = mapped_column(String(120), nullable=False)
    option_b_description: Mapped[str] = mapped_column(Text, nullable=False)
    option_b_weekly_hours: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    deadline: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="simulated")
    selected_option: Mapped[str | None] = mapped_column(String(1))
    selected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    embedding: Mapped[list[float]] = mapped_column(JSON, nullable=False, default=list)
    embedding_vector: Mapped[list[float] | None] = mapped_column(
        Vector(settings.embedding_dimensions),
        nullable=True,
    )
    context_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    orchestrator_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class MemoryAttachment(Base):
    __tablename__ = "memory_attachments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), nullable=False, default="paperclip")
    content_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    embedding: Mapped[list[float]] = mapped_column(JSON, nullable=False, default=list)
    embedding_vector: Mapped[list[float] | None] = mapped_column(
        Vector(settings.embedding_dimensions),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class Trajectory(Base):
    __tablename__ = "trajectories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    decision_id: Mapped[str] = mapped_column(
        ForeignKey("decision_records.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    option_key: Mapped[str] = mapped_column(String(1), nullable=False)
    option_label: Mapped[str] = mapped_column(String(120), nullable=False)
    track: Mapped[str] = mapped_column(String(24), nullable=False)
    confidence_score: Mapped[int] = mapped_column(Integer, nullable=False)
    pattern_evidence: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    insight: Mapped[str] = mapped_column(Text, nullable=False)
    weeks: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


class OutcomeFollowup(Base):
    __tablename__ = "outcome_followups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    decision_id: Mapped[str] = mapped_column(
        ForeignKey("decision_records.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    actual_outcome: Mapped[str] = mapped_column(Text, nullable=False)
    regret_level: Mapped[int] = mapped_column(Integer, nullable=False)
    sleep_impact: Mapped[int] = mapped_column(Integer, nullable=False)
    stress_impact: Mapped[int] = mapped_column(Integer, nullable=False)
    what_happened: Mapped[str] = mapped_column(Text, nullable=False)
    model_accuracy: Mapped[str] = mapped_column(String(32), nullable=False, default="uncertain")
    recorded_after_days: Mapped[int] = mapped_column(Integer, nullable=False, default=14)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


class ReflectiveInsight(Base):
    __tablename__ = "reflective_insights"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    insight: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_summary: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    model_calibration: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    trigger_type: Mapped[str] = mapped_column(String(40), nullable=False)
    decision_id: Mapped[str | None] = mapped_column(String(36), index=True)
    signal_id: Mapped[str | None] = mapped_column(String(36), index=True)
    pipeline_trace: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    final_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


class GovernanceRun(Base):
    __tablename__ = "governance_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    action_type: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    budget_limit: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_cost: Mapped[int] = mapped_column(Integer, nullable=False)
    approval_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    approval_granted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    metadata_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


class InngestEvent(Base):
    __tablename__ = "inngest_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    event_id: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="received")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    step_results: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )
