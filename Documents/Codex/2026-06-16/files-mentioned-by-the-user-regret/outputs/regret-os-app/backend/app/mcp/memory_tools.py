from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.memory.embeddings import cosine_similarity
from app.models.audit_log import AuditLog
from app.models.memory import (
    AgentRun,
    Baseline,
    DailySignal,
    DecisionRecord,
    GovernanceRun,
    MemoryAttachment,
    Trajectory,
)


class MemoryTools:
    """Narrow MCP-style surface for agent database access.

    Agents call this tool boundary instead of writing SQL directly. The API/auth layers still use
    normal repositories where appropriate, but agent memory operations stay auditable here.
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_baseline(self, user_id: str) -> Baseline | None:
        return self.db.query(Baseline).filter(Baseline.user_id == user_id).one_or_none()

    def save_signal(self, user_id: str, payload: dict[str, Any]) -> DailySignal:
        signal = DailySignal(user_id=user_id, **payload)
        self.db.add(signal)
        self.db.flush()
        return signal

    def save_decision(self, payload: dict[str, Any]) -> DecisionRecord:
        decision = DecisionRecord(**payload)
        self.db.add(decision)
        self.db.flush()
        return decision

    def save_memory_attachment(self, payload: dict[str, Any]) -> MemoryAttachment:
        attachment = MemoryAttachment(**payload)
        self.db.add(attachment)
        self.db.flush()
        return attachment

    def recent_signals(self, user_id: str, limit: int = 7) -> list[DailySignal]:
        return (
            self.db.query(DailySignal)
            .filter(DailySignal.user_id == user_id)
            .order_by(DailySignal.signal_date.desc(), DailySignal.created_at.desc())
            .limit(limit)
            .all()
        )

    def users_with_signal_on_date(self, signal_date) -> list[str]:
        rows = (
            self.db.query(DailySignal.user_id)
            .filter(DailySignal.signal_date == signal_date)
            .distinct()
            .all()
        )
        return [str(row[0]) for row in rows]

    def get_active_trajectory(self, user_id: str) -> Trajectory | None:
        return (
            self.db.query(Trajectory)
            .filter(Trajectory.user_id == user_id)
            .order_by(Trajectory.created_at.desc())
            .first()
        )

    def get_latest_decision(self, user_id: str) -> DecisionRecord | None:
        return (
            self.db.query(DecisionRecord)
            .filter(DecisionRecord.user_id == user_id)
            .order_by(DecisionRecord.updated_at.desc())
            .first()
        )

    def replace_trajectories(self, decision: DecisionRecord) -> None:
        self.db.query(Trajectory).filter(Trajectory.decision_id == decision.id).delete()
        self.db.flush()

    def save_trajectory(self, payload: dict[str, Any]) -> Trajectory:
        trajectory = Trajectory(**payload)
        self.db.add(trajectory)
        self.db.flush()
        return trajectory

    def record_agent_run(
        self,
        user_id: str,
        trigger_type: str,
        trace: list[dict[str, Any]],
        final_payload: dict[str, Any],
        decision_id: str | None = None,
        signal_id: str | None = None,
    ) -> AgentRun:
        run = AgentRun(
            user_id=user_id,
            trigger_type=trigger_type,
            decision_id=decision_id,
            signal_id=signal_id,
            pipeline_trace=trace,
            final_payload=final_payload,
        )
        self.db.add(run)
        self.db.flush()
        return run

    def record_governance(
        self,
        user_id: str | None,
        action_type: str,
        status: str,
        budget_limit: int,
        estimated_cost: int,
        approval_required: bool,
        approval_granted: bool,
        reason: str,
        metadata_payload: dict[str, Any],
    ) -> GovernanceRun:
        run = GovernanceRun(
            user_id=user_id,
            action_type=action_type,
            status=status,
            budget_limit=budget_limit,
            estimated_cost=estimated_cost,
            approval_required=approval_required,
            approval_granted=approval_granted,
            reason=reason,
            metadata_payload=metadata_payload,
        )
        self.db.add(run)
        self.db.flush()
        return run

    def log_action(
        self,
        user_id: str,
        action: str,
        detail: str,
        input_factors: dict[str, Any],
        rules_used: list[dict[str, Any]],
        final_recommendation: str,
    ) -> None:
        self.db.add(
            AuditLog(
                user_id=user_id,
                simulation_id=None,
                action=action,
                detail=detail,
                input_factors=input_factors,
                rules_used=rules_used,
                final_recommendation=final_recommendation,
            )
        )

    def similar_decisions(self, user_id: str, embedding: list[float], limit: int = 5) -> list[dict[str, Any]]:
        if self._is_postgres():
            return self._similar_decisions_pgvector(user_id, embedding, limit)

        scored = []
        rows = (
            self.db.query(DecisionRecord)
            .filter(DecisionRecord.user_id == user_id)
            .order_by(DecisionRecord.created_at.desc())
            .limit(50)
            .all()
        )
        for row in rows:
            if not row.embedding:
                continue
            similarity = round(cosine_similarity(embedding, row.embedding), 4)
            if similarity >= settings.similarity_threshold:
                scored.append(
                    {
                        "id": row.id,
                        "title": row.title,
                        "category": row.category,
                        "created_at": row.created_at.date().isoformat(),
                        "selected_option": row.selected_option,
                        "similarity": similarity,
                    }
                )
        scored.sort(key=lambda item: item["similarity"], reverse=True)
        return scored[:limit]

    def _similar_decisions_pgvector(self, user_id: str, embedding: list[float], limit: int) -> list[dict[str, Any]]:
        vector_literal = "[" + ",".join(f"{float(item):.8f}" for item in embedding) + "]"
        rows = self.db.execute(
            text(
                """
                SELECT
                    id,
                    title,
                    category,
                    created_at,
                    selected_option,
                    1 - (embedding_vector <=> CAST(:embedding AS vector)) AS similarity
                FROM decision_records
                WHERE user_id = :user_id
                  AND embedding_vector IS NOT NULL
                  AND 1 - (embedding_vector <=> CAST(:embedding AS vector)) >= :threshold
                ORDER BY embedding_vector <=> CAST(:embedding AS vector)
                LIMIT :limit
                """
            ),
            {
                "user_id": user_id,
                "embedding": vector_literal,
                "threshold": settings.similarity_threshold,
                "limit": limit,
            },
        ).mappings()
        return [
            {
                "id": str(row["id"]),
                "title": str(row["title"]),
                "category": str(row["category"]),
                "created_at": row["created_at"].date().isoformat(),
                "selected_option": row["selected_option"],
                "similarity": round(float(row["similarity"] or 0), 4),
            }
            for row in rows
        ]

    def update_rolling_baseline(self, user_id: str, window_days: int = 14) -> Baseline | None:
        baseline = self.get_baseline(user_id)
        if baseline is None:
            return None
        since = datetime.now(UTC).date() - timedelta(days=window_days - 1)
        signals = (
            self.db.query(DailySignal)
            .filter(DailySignal.user_id == user_id, DailySignal.signal_date >= since)
            .order_by(DailySignal.signal_date.asc(), DailySignal.created_at.asc())
            .all()
        )
        if not signals:
            return baseline

        alpha = 0.18
        avg_sleep = sum(item.sleep_hours for item in signals) / len(signals)
        avg_commitments = sum(item.open_commitments for item in signals) / len(signals)
        avg_stress = sum(item.stress_level for item in signals) / len(signals)
        avg_focus = sum(item.focus_level for item in signals) / len(signals)
        completion_rates = [
            item.tasks_completed / item.tasks_planned if item.tasks_planned else 1.0 for item in signals
        ]
        avg_completion = sum(completion_rates) / len(completion_rates)

        baseline.avg_sleep_hours = round((1 - alpha) * baseline.avg_sleep_hours + alpha * avg_sleep, 2)
        baseline.min_sleep_hours = round(min(baseline.min_sleep_hours, min(item.sleep_hours for item in signals)), 2)
        baseline.current_open_commitments = round(
            (1 - alpha) * baseline.current_open_commitments + alpha * avg_commitments
        )
        estimated_deep_work = max(0, baseline.weekly_deep_work_hours * (0.65 + avg_focus / 20) * avg_completion)
        baseline.weekly_deep_work_hours = round(
            (1 - alpha) * baseline.weekly_deep_work_hours + alpha * estimated_deep_work,
            1,
        )
        baseline.current_cognitive_load = round(
            min(100, max(0, (1 - alpha) * baseline.current_cognitive_load + alpha * (avg_stress * 10)))
        )
        if avg_stress >= 7 or avg_sleep < 5.8:
            baseline.workload_pattern_label = "overextended"
        elif avg_focus >= 7 and avg_completion >= 0.75:
            baseline.workload_pattern_label = "steady"
        else:
            baseline.workload_pattern_label = "calibrating"
        baseline.burnout_history_flag = bool(
            baseline.burnout_history_flag
            or sum(1 for item in signals if item.sleep_hours < 5.5 and item.stress_level >= 8) >= 3
        )
        baseline.rolling_window_days = window_days
        baseline.last_rollup_at = datetime.now(UTC)
        baseline.baseline_snapshot = {
            **(baseline.baseline_snapshot or {}),
            "rolling_update": {
                "window_days": window_days,
                "signal_count": len(signals),
                "avg_sleep": round(avg_sleep, 2),
                "avg_commitments": round(avg_commitments, 2),
                "avg_stress": round(avg_stress, 2),
                "avg_focus": round(avg_focus, 2),
                "updated_at": baseline.last_rollup_at.isoformat(),
            },
        }
        return baseline

    def _is_postgres(self) -> bool:
        return self.db.get_bind().dialect.name == "postgresql"
