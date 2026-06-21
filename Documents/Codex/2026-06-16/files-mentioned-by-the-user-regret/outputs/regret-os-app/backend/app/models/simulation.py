from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class DecisionSimulation(Base):
    __tablename__ = "decision_simulations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    decision_title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    deadline_date: Mapped[date] = mapped_column(Date, nullable=False)
    estimated_weekly_hours: Mapped[float] = mapped_column(Float, nullable=False)
    current_workload_level: Mapped[int] = mapped_column(Integer, nullable=False)
    sleep_level: Mapped[int] = mapped_column(Integer, nullable=False)
    stress_level: Mapped[int] = mapped_column(Integer, nullable=False)
    future_impact_score: Mapped[int] = mapped_column(Integer, nullable=False)
    sleep_risk: Mapped[str] = mapped_column(String(24), nullable=False)
    stress_risk: Mapped[str] = mapped_column(String(24), nullable=False)
    deadline_conflict_risk: Mapped[str] = mapped_column(String(24), nullable=False)
    predicted_regret_window: Mapped[str] = mapped_column(String(80), nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    input_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    output_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
