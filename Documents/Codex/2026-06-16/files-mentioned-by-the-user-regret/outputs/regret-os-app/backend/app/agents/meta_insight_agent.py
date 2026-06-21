from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.memory import DecisionRecord, OutcomeFollowup, ReflectiveInsight, Trajectory


class MetaInsightAgent:
    def __init__(self, db: Session) -> None:
        self.db = db

    def update_from_outcome(
        self,
        user_id: str,
        decision: DecisionRecord,
        outcome: OutcomeFollowup,
    ) -> ReflectiveInsight:
        trajectories = (
            self.db.query(Trajectory)
            .filter(Trajectory.decision_id == decision.id, Trajectory.track == "realistic")
            .all()
        )
        avg_confidence = round(
            sum(item.confidence_score for item in trajectories) / len(trajectories),
            1,
        ) if trajectories else 0
        if outcome.regret_level >= 7 and avg_confidence < 50:
            calibration = "underconfident"
        elif outcome.regret_level <= 4 and avg_confidence > 70:
            calibration = "overconfident"
        else:
            calibration = "roughly_calibrated"

        total_outcomes = (
            self.db.query(OutcomeFollowup)
            .join(DecisionRecord, DecisionRecord.id == OutcomeFollowup.decision_id)
            .filter(OutcomeFollowup.user_id == user_id, DecisionRecord.category == decision.category)
            .count()
        )
        lower_regret = (
            self.db.query(OutcomeFollowup)
            .join(DecisionRecord, DecisionRecord.id == OutcomeFollowup.decision_id)
            .filter(
                OutcomeFollowup.user_id == user_id,
                DecisionRecord.category == decision.category,
                OutcomeFollowup.regret_level <= 4,
            )
            .count()
        )
        if lower_regret >= 2:
            insight_text = (
                f"In {decision.category} decisions, your own follow-through has beaten the model's caution "
                f"{lower_regret} time(s); treat the forecast as a stress test, not a veto."
            )
        else:
            insight_text = (
                f"In {decision.category} decisions, the model has only {total_outcomes} outcome(s) to learn from; "
                "keep using it as a mirror until the pattern is stronger."
            )

        insight = (
            self.db.query(ReflectiveInsight)
            .filter(ReflectiveInsight.user_id == user_id, ReflectiveInsight.category == decision.category)
            .one_or_none()
        )
        if insight is None:
            insight = ReflectiveInsight(user_id=user_id, category=decision.category, insight=insight_text)
            self.db.add(insight)
        insight.insight = insight_text
        insight.evidence_summary = {
            "category_outcomes": total_outcomes,
            "low_regret_outcomes": lower_regret,
            "latest_regret_level": outcome.regret_level,
        }
        insight.model_calibration = {
            "latest_accuracy": calibration,
            "avg_realistic_confidence": avg_confidence,
            "recorded_after_days": outcome.recorded_after_days,
        }
        outcome.model_accuracy = calibration
        return insight
