from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.memory.embeddings import cosine_similarity, embed_decision_context
from app.mcp.memory_tools import MemoryTools
from app.models.memory import Baseline, DecisionRecord, MemoryAttachment, Trajectory
from app.models.user import User


@dataclass(frozen=True)
class SimilarDecision:
    id: str
    title: str
    category: str
    created_at: str
    selected_option: str | None
    similarity: float


@dataclass(frozen=True)
class RelevantMemoryAttachment:
    id: str
    title: str
    source_type: str
    created_at: str
    similarity: float


@dataclass(frozen=True)
class ContextPackage:
    baseline: dict[str, Any]
    decision_embedding: list[float]
    similar_decisions: list[SimilarDecision]
    memory_attachments: list[RelevantMemoryAttachment]
    active_trajectory: dict[str, Any] | None
    history_thin: bool


class ContextAgent:
    """Builds the structured context package consumed by every downstream agent."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.tools = MemoryTools(db)

    def get_baseline(self, user: User) -> Baseline | None:
        return self.tools.get_baseline(user.id)

    def build_context(self, user: User, decision_context: dict[str, Any]) -> ContextPackage:
        baseline = self.get_baseline(user)
        if baseline is None:
            raise ValueError("Complete onboarding baseline before running memory simulations.")

        baseline_snapshot = self._baseline_snapshot(baseline)
        embedding = embed_decision_context(decision_context, baseline_snapshot)
        similar = self.get_similar_decisions(user.id, embedding)
        attachments = self.get_relevant_memory_attachments(user.id, embedding)
        active = self.get_active_trajectory(user.id)
        return ContextPackage(
            baseline=baseline_snapshot,
            decision_embedding=embedding,
            similar_decisions=similar,
            memory_attachments=attachments,
            active_trajectory=active,
            history_thin=len(similar) < 2,
        )

    def get_similar_decisions(self, user_id: str, embedding: list[float]) -> list[SimilarDecision]:
        rows = self.tools.similar_decisions(user_id, embedding)
        return [
            SimilarDecision(
                id=item["id"],
                title=item["title"],
                category=item["category"],
                created_at=item["created_at"],
                selected_option=item["selected_option"],
                similarity=item["similarity"],
            )
            for item in rows
        ]

    def _legacy_get_similar_decisions(self, user_id: str, embedding: list[float]) -> list[SimilarDecision]:
        rows = (
            self.db.query(DecisionRecord)
            .filter(DecisionRecord.user_id == user_id)
            .order_by(DecisionRecord.created_at.desc())
            .limit(50)
            .all()
        )
        scored = []
        for row in rows:
            if not row.embedding:
                continue
            scored.append(
                SimilarDecision(
                    id=row.id,
                    title=row.title,
                    category=row.category,
                    created_at=row.created_at.date().isoformat(),
                    selected_option=row.selected_option,
                    similarity=round(cosine_similarity(embedding, row.embedding), 4),
                )
            )
        scored.sort(key=lambda item: item.similarity, reverse=True)
        return [item for item in scored if item.similarity >= settings.similarity_threshold][:5]

    def get_relevant_memory_attachments(
        self,
        user_id: str,
        embedding: list[float],
    ) -> list[RelevantMemoryAttachment]:
        if self._is_postgres():
            return self._get_relevant_memory_attachments_pgvector(user_id, embedding)

        rows = (
            self.db.query(MemoryAttachment)
            .filter(MemoryAttachment.user_id == user_id)
            .order_by(MemoryAttachment.created_at.desc())
            .limit(50)
            .all()
        )
        scored = []
        for row in rows:
            if not row.embedding:
                continue
            scored.append(
                RelevantMemoryAttachment(
                    id=row.id,
                    title=row.title,
                    source_type=row.source_type,
                    created_at=row.created_at.date().isoformat(),
                    similarity=round(cosine_similarity(embedding, row.embedding), 4),
                )
            )
        scored.sort(key=lambda item: item.similarity, reverse=True)
        return [
            item for item in scored if item.similarity >= settings.memory_attachment_similarity_threshold
        ][:5]

    def _get_similar_decisions_pgvector(
        self,
        user_id: str,
        embedding: list[float],
    ) -> list[SimilarDecision]:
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
                LIMIT 5
                """
            ),
            {"user_id": user_id, "embedding": vector_literal, "threshold": settings.similarity_threshold},
        ).mappings()
        return [
            SimilarDecision(
                id=str(row["id"]),
                title=str(row["title"]),
                category=str(row["category"]),
                created_at=row["created_at"].date().isoformat(),
                selected_option=row["selected_option"],
                similarity=round(float(row["similarity"] or 0), 4),
            )
            for row in rows
        ]

    def _get_relevant_memory_attachments_pgvector(
        self,
        user_id: str,
        embedding: list[float],
    ) -> list[RelevantMemoryAttachment]:
        vector_literal = "[" + ",".join(f"{float(item):.8f}" for item in embedding) + "]"
        rows = self.db.execute(
            text(
                """
                SELECT
                    id,
                    title,
                    source_type,
                    created_at,
                    1 - (embedding_vector <=> CAST(:embedding AS vector)) AS similarity
                FROM memory_attachments
                WHERE user_id = :user_id
                  AND embedding_vector IS NOT NULL
                  AND 1 - (embedding_vector <=> CAST(:embedding AS vector)) >= :threshold
                ORDER BY embedding_vector <=> CAST(:embedding AS vector)
                LIMIT 5
                """
            ),
            {
                "user_id": user_id,
                "embedding": vector_literal,
                "threshold": settings.memory_attachment_similarity_threshold,
            },
        ).mappings()
        return [
            RelevantMemoryAttachment(
                id=str(row["id"]),
                title=str(row["title"]),
                source_type=str(row["source_type"]),
                created_at=row["created_at"].date().isoformat(),
                similarity=round(float(row["similarity"] or 0), 4),
            )
            for row in rows
        ]

    def get_active_trajectory(self, user_id: str) -> dict[str, Any] | None:
        trajectory = (
            self.db.query(Trajectory)
            .filter(Trajectory.user_id == user_id)
            .order_by(Trajectory.created_at.desc())
            .first()
        )
        if trajectory is None:
            return None
        return {
            "decision_id": trajectory.decision_id,
            "option_key": trajectory.option_key,
            "track": trajectory.track,
            "confidence_score": trajectory.confidence_score,
            "created_at": trajectory.created_at.isoformat(),
            "week_1": trajectory.weeks[0] if trajectory.weeks else None,
        }

    def _is_postgres(self) -> bool:
        bind = self.db.get_bind()
        return bind.dialect.name == "postgresql"

    @staticmethod
    def _baseline_snapshot(baseline: Baseline) -> dict[str, Any]:
        return {
            "avg_sleep_hours": baseline.avg_sleep_hours,
            "min_sleep_hours": baseline.min_sleep_hours,
            "current_open_commitments": baseline.current_open_commitments,
            "weekly_deep_work_hours": baseline.weekly_deep_work_hours,
            "weekly_creative_output_score": baseline.weekly_creative_output_score,
            "current_cognitive_load": baseline.current_cognitive_load,
            "workload_pattern_label": baseline.workload_pattern_label,
            "burnout_history_flag": baseline.burnout_history_flag,
            "rolling_window_days": baseline.rolling_window_days,
            "last_rollup_at": baseline.last_rollup_at.isoformat() if baseline.last_rollup_at else None,
            "stress_threshold": baseline.stress_threshold,
            "focus_threshold": baseline.focus_threshold,
            "overload_signals": baseline.overload_signals,
        }
