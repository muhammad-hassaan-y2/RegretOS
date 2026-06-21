from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.agents.context_agent import ContextPackage
from app.agents.gemini_simulation_runner import maybe_run_gemini_simulation_agent
from app.agents.openai_simulation_runner import maybe_run_openai_simulation_agent
from app.agents.simulation_agent_types import DecisionSpec, OptionSpec
from app.agents.wellbeing_agent import WellbeingSnapshot
from app.core.config import settings
from app.mcp.memory_tools import MemoryTools
from app.models.memory import DecisionRecord, Trajectory


class SimulationAgent:
    tracks = {
        "optimistic": 0.72,
        "realistic": 1.0,
        "risky": 1.34,
    }

    def __init__(self, db: Session) -> None:
        self.db = db
        self.tools = MemoryTools(db)

    def simulate(self, user_id: str, decision: DecisionRecord, context: ContextPackage, wellbeing: WellbeingSnapshot) -> list[Trajectory]:
        spec = DecisionSpec(
            title=decision.title,
            prompt=decision.prompt,
            category=decision.category,
            option_a=OptionSpec(
                key="A",
                label=decision.option_a_label,
                description=decision.option_a_description,
                weekly_hours=decision.option_a_weekly_hours,
            ),
            option_b=OptionSpec(
                key="B",
                label=decision.option_b_label,
                description=decision.option_b_description,
                weekly_hours=decision.option_b_weekly_hours,
            ),
            deadline=decision.deadline,
        )
        option_pressures = self._option_pressures(spec, context, wellbeing)
        draft = self._draft_trajectories(spec, context, wellbeing, option_pressures)
        agent_output = None
        if settings.ai_provider == "gemini":
            agent_output = maybe_run_gemini_simulation_agent(spec, context, wellbeing, draft)
        elif settings.ai_provider == "openai":
            agent_output = maybe_run_openai_simulation_agent(spec, context, wellbeing, draft)
        if agent_output is not None:
            draft = [item.model_dump() for item in agent_output.trajectories]

        trajectories: list[Trajectory] = []
        self.tools.replace_trajectories(decision)
        for item in draft:
            trajectory = self.tools.save_trajectory(
                {
                    "user_id": user_id,
                    "decision_id": decision.id,
                    "option_key": item["option_key"],
                    "option_label": item["option_label"],
                    "track": item["track"],
                    "confidence_score": item["confidence_score"],
                    "pattern_evidence": item["pattern_evidence"],
                    "insight": item["insight"],
                    "weeks": item["weeks"],
                }
            )
            trajectories.append(trajectory)
        return trajectories

    def _draft_trajectories(
        self,
        spec: DecisionSpec,
        context: ContextPackage,
        wellbeing: WellbeingSnapshot,
        option_pressures: dict[str, float],
    ) -> list[dict[str, Any]]:
        draft = []
        for option in (spec.option_a, spec.option_b):
            for track, multiplier in self.tracks.items():
                pressure = option_pressures[option.key] * multiplier
                draft.append(
                    {
                        "option_key": option.key,
                        "option_label": option.label,
                        "track": track,
                        "confidence_score": self._confidence_score(context, track),
                        "pattern_evidence": self._pattern_evidence(context),
                        "insight": self._insight(option, context, wellbeing),
                        "weeks": self._weeks(option, context, pressure),
                    }
                )
        return draft

    def _option_pressures(
        self,
        spec: DecisionSpec,
        context: ContextPackage,
        wellbeing: WellbeingSnapshot,
    ) -> dict[str, float]:
        baseline = context.baseline
        base_pressure = baseline["current_cognitive_load"] / 18
        wellbeing_pressure = 3 if wellbeing.status == "fragile" else 1.5 if wellbeing.status == "watch" else 0
        a = base_pressure + wellbeing_pressure + self._keyword_pressure(spec.option_a.description) + spec.option_a.weekly_hours
        b = base_pressure + wellbeing_pressure + self._keyword_pressure(spec.option_b.description) + spec.option_b.weekly_hours
        if spec.deadline:
            days_until = (spec.deadline - date.today()).days
            deadline_pressure = 4 if days_until <= 14 else 2 if days_until <= 30 else 0.5
            a += deadline_pressure
            b += deadline_pressure * 0.6
        if abs(a - b) < 3:
            a += 2.5
            b -= 1.0
        return {"A": max(a, 0.5), "B": max(b, 0.5)}

    @staticmethod
    def _keyword_pressure(text: str) -> float:
        lowered = text.lower()
        add = sum(word in lowered for word in ["lead", "urgent", "hackathon", "deadline", "exam", "startup"]) * 1.2
        reduce = sum(word in lowered for word in ["delay", "decline", "reduce", "pause", "recover"]) * 1.5
        return add - reduce

    @staticmethod
    def _confidence_score(context: ContextPackage, track: str) -> int:
        count = len(context.similar_decisions)
        if count >= 5:
            cap = 92
            base = 84
        elif count >= 3:
            cap = 80
            base = 74
        elif count >= 2:
            cap = 70
            base = 62
        elif count == 1:
            cap = 49
            base = 44
        else:
            cap = 45
            base = 38
        adjustment = {"optimistic": -4, "realistic": 0, "risky": -2}[track]
        return min(cap, max(25, base + adjustment))

    @staticmethod
    def _pattern_evidence(context: ContextPackage) -> list[str]:
        count = len(context.similar_decisions)
        if count < 2:
            return [f"limited history - {count} similar past decisions; early read, not a strong pattern."]
        dates = [item.created_at for item in context.similar_decisions]
        categories = {item.category for item in context.similar_decisions}
        chosen = sum(1 for item in context.similar_decisions if item.selected_option)
        return [
            f"Retrieved {count} similar past decisions from {min(dates)} to {max(dates)}.",
            f"{chosen} of {count} similar decisions have a recorded human choice.",
            f"Similar context spans {len(categories)} category/categories: {', '.join(sorted(categories))}.",
        ]

    @staticmethod
    def _insight(option: OptionSpec, context: ContextPackage, wellbeing: WellbeingSnapshot) -> str:
        baseline = context.baseline
        return (
            f"{option.label} becomes a week-two load test because baseline already shows "
            f"{baseline['current_open_commitments']} open commitments and wellbeing is {wellbeing.status}."
        )

    @staticmethod
    def _weeks(option: OptionSpec, context: ContextPackage, pressure: float) -> list[dict[str, Any]]:
        baseline = context.baseline
        weeks = []
        for week in range(1, 5):
            # Week 2 must show meaningful divergence between options; pressure is option-specific.
            weeks.append(
                {
                    "week": week,
                    "sleep": round(max(3.0, baseline["avg_sleep_hours"] - pressure * 0.09 * week), 2),
                    "energy": round(max(10, 82 - pressure * 1.45 * week), 1),
                    "commitments": round(
                        baseline["current_open_commitments"] + option.weekly_hours / 5 + pressure * 0.11 * week,
                        1,
                    ),
                    "deep_work": round(max(0, baseline["weekly_deep_work_hours"] - pressure * 0.28 * week), 1),
                }
            )
        return weeks
