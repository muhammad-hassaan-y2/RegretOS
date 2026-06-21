from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.memory import Baseline, DailySignal


@dataclass(frozen=True)
class DriftResult:
    flag: str
    reasoning: str
    trend_summary: dict
    should_resimulate: bool


class DriftDetector:
    def __init__(self, db: Session) -> None:
        self.db = db

    def evaluate(self, user_id: str, signal: DailySignal, baseline: Baseline) -> DriftResult:
        rows = (
            self.db.query(DailySignal)
            .filter(DailySignal.user_id == user_id)
            .order_by(DailySignal.signal_date.desc(), DailySignal.created_at.desc())
            .limit(10)
            .all()
        )
        if signal.id not in {item.id for item in rows}:
            rows = [signal, *rows]
        recent = self._latest_consecutive_daily_rows(rows)[:3]

        low_sleep_count = sum(1 for item in recent if item.sleep_hours < baseline.avg_sleep_hours - 0.75)
        high_stress_count = sum(1 for item in recent if item.stress_level >= baseline.stress_threshold)
        low_focus_count = sum(1 for item in recent if item.focus_level <= baseline.focus_threshold)
        commitment_delta = signal.open_commitments - baseline.current_open_commitments
        completion_rate = (
            signal.tasks_completed / signal.tasks_planned if signal.tasks_planned else 1.0
        )

        flag = "ok"
        reasons = []
        if low_sleep_count >= 3 or (high_stress_count >= 2 and commitment_delta >= 2):
            flag = "danger"
            reasons.append(
                f"{low_sleep_count} of the last {len(recent)} check-ins are below sleep baseline."
            )
        elif low_sleep_count >= 2 or high_stress_count >= 2 or low_focus_count >= 2:
            flag = "caution"
            reasons.append(
                f"{max(low_sleep_count, high_stress_count, low_focus_count)} repeated deviations across the last {len(recent)} check-ins."
            )
        if commitment_delta >= 3:
            flag = "danger" if flag == "caution" else flag
            reasons.append(f"Open commitments are {commitment_delta} above baseline.")
        elif commitment_delta >= 1:
            reasons.append(f"Open commitments are {commitment_delta} above baseline.")
        if completion_rate < 0.6 and flag == "ok":
            flag = "caution"
            reasons.append(f"Task completion is {completion_rate:.0%} today.")

        if not reasons:
            reasons.append("Rolling signal remains inside baseline thresholds.")

        trend_summary = {
            "window_size": len(recent),
            "low_sleep_count": low_sleep_count,
            "high_stress_count": high_stress_count,
            "low_focus_count": low_focus_count,
            "commitment_delta": commitment_delta,
            "task_completion_rate": round(completion_rate, 2),
        }
        return DriftResult(
            flag=flag,
            reasoning=" ".join(reasons),
            trend_summary=trend_summary,
            should_resimulate=flag in {"caution", "danger"},
        )

    def write_result(self, signal: DailySignal, result: DriftResult) -> DailySignal:
        signal.drift_flag = result.flag
        signal.drift_reasoning = result.reasoning
        signal.trend_summary = result.trend_summary
        signal.should_resimulate = result.should_resimulate
        return signal

    @staticmethod
    def _latest_consecutive_daily_rows(rows: list[DailySignal]) -> list[DailySignal]:
        by_date: dict = {}
        for row in rows:
            by_date.setdefault(row.signal_date, row)
        ordered_dates = sorted(by_date.keys(), reverse=True)
        if not ordered_dates:
            return []
        selected = [by_date[ordered_dates[0]]]
        expected = ordered_dates[0]
        for signal_date in ordered_dates[1:]:
            if (expected - signal_date).days != 1:
                break
            selected.append(by_date[signal_date])
            expected = signal_date
        return selected
