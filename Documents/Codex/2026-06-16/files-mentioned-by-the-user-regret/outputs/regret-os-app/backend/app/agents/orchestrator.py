from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.agents.context_agent import ContextAgent
from app.agents.drift_detector import DriftDetector
from app.agents.meta_insight_agent import MetaInsightAgent
from app.agents.simulation_agent import SimulationAgent
from app.agents.wellbeing_agent import WellbeingAgent
from app.ingestion.inngest_client import inngest_client
from app.mcp.memory_tools import MemoryTools
from app.models.memory import AgentRun, Baseline, DailySignal, DecisionRecord, OutcomeFollowup
from app.models.user import User
from app.schemas.memory import DailySignalCreate, DecisionCreate, OutcomeCreate
from app.services.paperclip_governance import PaperclipGovernance


class Orchestrator:
    """Routes triggers through the agent pipeline and records a replayable trace.

    Durable state is written to Postgres models. Inngest workflow memoization is represented in
    ingestion/functions.py. Agents SDK session state can be introduced inside this boundary later
    without changing API contracts.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.context_agent = ContextAgent(db)
        self.wellbeing_agent = WellbeingAgent(db)
        self.drift_detector = DriftDetector(db)
        self.simulation_agent = SimulationAgent(db)
        self.meta_insight_agent = MetaInsightAgent(db)
        self.tools = MemoryTools(db)
        self.governance = PaperclipGovernance(db)

    def run_decision_pipeline(self, user: User, payload: DecisionCreate) -> tuple[DecisionRecord, list[dict[str, Any]]]:
        trace: list[dict[str, Any]] = [{"agent": "Orchestrator", "action": "received_decision"}]
        decision_context = payload.model_dump(mode="json")
        context = self.context_agent.build_context(user, decision_context)
        trace.append(
            {
                "agent": "Context Agent",
                "action": "built_context_package",
                "similar_decisions": len(context.similar_decisions),
                "memory_attachments": len(context.memory_attachments),
                "history_thin": context.history_thin,
            }
        )
        wellbeing = self.wellbeing_agent.inspect(user.id, context.baseline)
        trace.append(
            {
                "agent": "Wellbeing Agent",
                "action": "inspected_current_state",
                "status": wellbeing.status,
            }
        )

        governance = self.governance.check_simulation(
            user_id=user.id,
            metadata={
                "trigger_type": "decision_request",
                "similar_decision_count": len(context.similar_decisions),
                "memory_attachment_count": len(context.memory_attachments),
                "trajectory_count": 6,
            },
        )
        trace.append(
            {
                "agent": "Paperclip Governance",
                "action": "checked_simulation_budget",
                "status": governance.status,
                "estimated_cost": governance.estimated_cost,
                "budget_limit": governance.budget_limit,
            }
        )
        if not governance.allowed:
            raise ValueError(governance.reason)

        decision = self.tools.save_decision(
            {
                "user_id": user.id,
                "title": payload.title.strip(),
                "prompt": payload.prompt.strip(),
                "category": payload.category.strip(),
                "option_a_label": payload.option_a_label.strip(),
                "option_a_description": payload.option_a_description.strip(),
                "option_a_weekly_hours": payload.option_a_weekly_hours,
                "option_b_label": payload.option_b_label.strip(),
                "option_b_description": payload.option_b_description.strip(),
                "option_b_weekly_hours": payload.option_b_weekly_hours,
                "deadline": payload.deadline,
                "embedding": context.decision_embedding,
                "embedding_vector": context.decision_embedding,
                "context_snapshot": self._context_payload(context, wellbeing),
            }
        )

        trajectories = self.simulation_agent.simulate(user.id, decision, context, wellbeing)
        self.db.flush()
        trace.append(
            {
                "agent": "Simulation Agent",
                "action": "saved_six_trajectories",
                "trajectory_count": len(trajectories),
                "decision_rule": "human_decides; agent_never_returns_should_choose",
            }
        )
        final_payload = {
            "decision_id": decision.id,
            "trajectory_count": len(trajectories),
            "history_thin": context.history_thin,
            "wellbeing_status": wellbeing.status,
            "human_in_loop": "The user must record Option A or Option B; the system never selects.",
        }
        decision.orchestrator_payload = final_payload
        self._record_run(
            user_id=user.id,
            trigger_type="decision_request",
            trace=trace,
            final_payload=final_payload,
            decision_id=decision.id,
        )
        self._audit(
            user_id=user.id,
            action="agent_decision_pipeline",
            detail="Decision request routed through context, wellbeing, and simulation agents.",
            input_factors=decision_context,
            rules_used=trace,
            final_recommendation="No recommendation: human-in-the-loop decision preserved.",
        )
        return decision, trace

    def run_signal_pipeline(self, user: User, payload: DailySignalCreate) -> tuple[DailySignal, list[dict[str, Any]]]:
        trace: list[dict[str, Any]] = [{"agent": "Orchestrator", "action": "received_manual_check_in"}]
        baseline = self.context_agent.get_baseline(user)
        if baseline is None:
            raise ValueError("Complete onboarding baseline before logging check-ins.")
        context = self.context_agent.build_context(
            user,
            {
                "signal_date": payload.signal_date.isoformat(),
                "sleep_hours": payload.sleep_hours,
                "mood": payload.mood,
                "open_commitments": payload.open_commitments,
                "free_text": payload.free_text,
            },
        )
        trace.append({"agent": "Context Agent", "action": "fetched_baseline_and_active_projection"})
        wellbeing = self.wellbeing_agent.inspect(user.id, context.baseline)
        trace.append({"agent": "Wellbeing Agent", "action": "ran_for_signal", "status": wellbeing.status})

        signal = self.tools.save_signal(user.id, payload.model_dump())
        result = self.drift_detector.evaluate(user.id, signal, baseline)
        self.drift_detector.write_result(signal, result)
        trace.append(
            {
                "agent": "Drift Detector",
                "action": "wrote_drift_flag",
                "flag": result.flag,
                "should_resimulate": result.should_resimulate,
            }
        )
        resimulated_decision_id = None
        if result.should_resimulate:
            resimulated_decision_id = self._resimulate_active_decision(user, context, wellbeing, trace)

        final_payload = {
            "signal_id": signal.id,
            "drift_flag": result.flag,
            "should_resimulate": result.should_resimulate,
            "resimulated_decision_id": resimulated_decision_id,
            "reasoning": result.reasoning,
        }
        self._record_run(
            user_id=user.id,
            trigger_type="manual_check_in",
            trace=trace,
            final_payload=final_payload,
            signal_id=signal.id,
        )
        self._audit(
            user_id=user.id,
            action="agent_signal_pipeline",
            detail="Manual signal routed through context, wellbeing, and drift detector.",
            input_factors=payload.model_dump(mode="json"),
            rules_used=trace,
            final_recommendation=result.reasoning,
        )
        return signal, trace

    def record_choice(self, user: User, decision: DecisionRecord, selected_option: str) -> DecisionRecord:
        decision.selected_option = selected_option
        decision.status = "choice_recorded"
        decision.selected_at = datetime.now(UTC)
        self._audit(
            user_id=user.id,
            action="human_decision_recorded",
            detail="User recorded the actual human choice with equal option weight.",
            input_factors={"decision_id": decision.id, "selected_option": selected_option},
            rules_used=[{"agent": "Orchestrator", "rule": "human_in_loop"}],
            final_recommendation="No AI choice was made.",
        )
        inngest_client.send_event(
            "regretos/outcome.followup",
            {"user_id": user.id, "decision_id": decision.id, "selected_option": selected_option},
        )
        return decision

    def record_outcome(
        self,
        user: User,
        decision: DecisionRecord,
        payload: OutcomeCreate,
    ) -> tuple[OutcomeFollowup, list[dict[str, Any]]]:
        outcome = OutcomeFollowup(user_id=user.id, decision_id=decision.id, **payload.model_dump())
        self.db.add(outcome)
        self.db.flush()
        insight = self.meta_insight_agent.update_from_outcome(user.id, decision, outcome)
        trace = [
            {"agent": "Orchestrator", "action": "received_outcome_follow_up"},
            {
                "agent": "Meta-Insight Agent",
                "action": "updated_standing_reflective_insight",
                "category": insight.category,
                "model_accuracy": outcome.model_accuracy,
            },
        ]
        self._record_run(
            user_id=user.id,
            trigger_type="outcome_follow_up",
            trace=trace,
            final_payload={"outcome_id": outcome.id, "reflective_insight_id": insight.id},
            decision_id=decision.id,
        )
        self._audit(
            user_id=user.id,
            action="agent_meta_insight_pipeline",
            detail="Outcome compared against saved trajectories and standing insight updated.",
            input_factors=payload.model_dump(mode="json"),
            rules_used=trace,
            final_recommendation=insight.insight,
        )
        return outcome, trace

    def _record_run(
        self,
        user_id: str,
        trigger_type: str,
        trace: list[dict[str, Any]],
        final_payload: dict[str, Any],
        decision_id: str | None = None,
        signal_id: str | None = None,
    ) -> None:
        self.tools.record_agent_run(
            user_id=user_id,
            trigger_type=trigger_type,
            decision_id=decision_id,
            signal_id=signal_id,
            trace=trace,
            final_payload=final_payload,
        )

    def _audit(
        self,
        user_id: str,
        action: str,
        detail: str,
        input_factors: dict[str, Any],
        rules_used: list[dict[str, Any]],
        final_recommendation: str,
    ) -> None:
        self.tools.log_action(
            user_id=user_id,
            action=action,
            detail=detail,
            input_factors=input_factors,
            rules_used=rules_used,
            final_recommendation=final_recommendation,
        )

    def _resimulate_active_decision(
        self,
        user: User,
        context: Any,
        wellbeing: Any,
        trace: list[dict[str, Any]],
    ) -> str | None:
        decision = self.tools.get_latest_decision(user.id)
        if decision is None:
            trace.append(
                {
                    "agent": "Simulation Agent",
                    "action": "skipped_ambient_resimulation",
                    "reason": "no active decision exists",
                }
            )
            return None
        governance = self.governance.check_simulation(
            user_id=user.id,
            metadata={
                "trigger_type": "ambient_drift_resimulation",
                "decision_id": decision.id,
                "similar_decision_count": len(context.similar_decisions),
                "trajectory_count": 6,
            },
        )
        trace.append(
            {
                "agent": "Paperclip Governance",
                "action": "checked_ambient_resimulation_budget",
                "status": governance.status,
                "estimated_cost": governance.estimated_cost,
            }
        )
        if not governance.allowed:
            trace.append(
                {
                    "agent": "Simulation Agent",
                    "action": "skipped_ambient_resimulation",
                    "reason": governance.reason,
                }
            )
            return None
        trajectories = self.simulation_agent.simulate(user.id, decision, context, wellbeing)
        decision.status = "resimulated"
        decision.updated_at = datetime.now(UTC)
        trace.append(
            {
                "agent": "Simulation Agent",
                "action": "resimulated_active_projection_from_drift",
                "decision_id": decision.id,
                "trajectory_count": len(trajectories),
            }
        )
        return decision.id

    @staticmethod
    def _context_payload(context: Any, wellbeing: Any) -> dict[str, Any]:
        return {
            "baseline": context.baseline,
            "similar_decisions": [item.__dict__ for item in context.similar_decisions],
            "memory_attachments": [item.__dict__ for item in context.memory_attachments],
            "active_trajectory": context.active_trajectory,
            "history_thin": context.history_thin,
            "wellbeing": wellbeing.__dict__,
        }
