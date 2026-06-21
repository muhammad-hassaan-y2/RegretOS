from __future__ import annotations

import re

from pydantic import BaseModel, Field, ValidationError

from app.agents.context_agent import ContextPackage

NUMBER_RE = re.compile(r"\d")


class AgentWeekProjection(BaseModel):
    week: int = Field(ge=1, le=4)
    sleep: float = Field(ge=0, le=14)
    energy: float = Field(ge=0, le=100)
    commitments: float = Field(ge=0)
    deep_work: float = Field(ge=0)


class AgentTrajectory(BaseModel):
    option_key: str = Field(pattern="^[AB]$")
    option_label: str = Field(min_length=1, max_length=120)
    track: str = Field(pattern="^(optimistic|realistic|risky)$")
    confidence_score: int = Field(ge=0, le=100)
    pattern_evidence: list[str] = Field(min_length=1, max_length=5)
    insight: str = Field(min_length=20, max_length=280)
    weeks: list[AgentWeekProjection] = Field(min_length=4, max_length=4)


class AgentSimulationOutput(BaseModel):
    trajectories: list[AgentTrajectory] = Field(min_length=6, max_length=6)
    quality_notes: list[str] = Field(default_factory=list, max_length=5)


def passes_quality_gates(output: AgentSimulationOutput, context: ContextPackage) -> bool:
    keys = {(item.option_key, item.track) for item in output.trajectories}
    expected = {
        ("A", "optimistic"),
        ("A", "realistic"),
        ("A", "risky"),
        ("B", "optimistic"),
        ("B", "realistic"),
        ("B", "risky"),
    }
    if keys != expected:
        return False

    similar_count = len(context.similar_decisions)
    for item in output.trajectories:
        if similar_count < 3 and item.confidence_score > 75:
            return False
        if similar_count < 5 and item.confidence_score > 90:
            return False
        if not all(NUMBER_RE.search(line) for line in item.pattern_evidence):
            return False

    realistic = {item.option_key: item for item in output.trajectories if item.track == "realistic"}
    if "A" not in realistic or "B" not in realistic:
        return False
    week_two_a = realistic["A"].weeks[1]
    week_two_b = realistic["B"].weeks[1]
    diverged = 0
    for metric in ("sleep", "energy", "commitments", "deep_work"):
        left = float(getattr(week_two_a, metric))
        right = float(getattr(week_two_b, metric))
        if abs(left - right) / max(abs(left), abs(right), 1) >= 0.05:
            diverged += 1
    return diverged >= 2


def coerce_agent_output(raw: dict) -> AgentSimulationOutput | None:
    try:
        return AgentSimulationOutput.model_validate(raw)
    except ValidationError:
        return None
