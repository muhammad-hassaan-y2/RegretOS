from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.models.memory import DailySignal


@dataclass(frozen=True)
class WellbeingSnapshot:
    status: str
    sleep_reserve: float
    stress_pressure: int
    focus_reserve: int
    evidence: list[str]


class WellbeingAgent:
    """Runs on every pipeline so decision logic never ignores the human state."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def inspect(self, user_id: str, baseline: dict[str, Any]) -> WellbeingSnapshot:
        latest = (
            self.db.query(DailySignal)
            .filter(DailySignal.user_id == user_id)
            .order_by(DailySignal.signal_date.desc(), DailySignal.created_at.desc())
            .first()
        )
        sleep_hours = latest.sleep_hours if latest else baseline["avg_sleep_hours"]
        stress = latest.stress_level if latest else 5
        focus = latest.focus_level if latest else baseline.get("focus_threshold", 5) + 1
        sleep_reserve = round(sleep_hours - baseline["min_sleep_hours"], 2)
        status = "stable"
        if sleep_reserve < 0.75 or stress >= baseline.get("stress_threshold", 7) + 1:
            status = "fragile"
        elif sleep_reserve < 1.5 or focus <= baseline.get("focus_threshold", 5):
            status = "watch"

        evidence = [
            f"Sleep reserve is {sleep_reserve:g}h above the user's minimum baseline.",
            f"Stress is {stress}/10 against a threshold of {baseline.get('stress_threshold', 7)}/10.",
            f"Focus is {focus}/10 against a floor of {baseline.get('focus_threshold', 5)}/10.",
        ]
        return WellbeingSnapshot(
            status=status,
            sleep_reserve=sleep_reserve,
            stress_pressure=stress,
            focus_reserve=focus,
            evidence=evidence,
        )
