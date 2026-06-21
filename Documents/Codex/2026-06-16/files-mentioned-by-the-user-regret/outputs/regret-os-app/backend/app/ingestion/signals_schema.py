from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class DailySignalInput(BaseModel):
    user_id: str = Field(min_length=1)
    signal_date: date = Field(default_factory=date.today)
    sleep_hours: float = Field(ge=0, le=14)
    tasks_completed: int = Field(ge=0, le=80)
    tasks_planned: int = Field(ge=0, le=80)
    mood: int = Field(ge=1, le=5)
    open_commitments: int = Field(ge=0, le=80)
    stress_level: int = Field(ge=1, le=10)
    focus_level: int = Field(ge=1, le=10)
    free_text: str | None = Field(default=None, max_length=1600)
