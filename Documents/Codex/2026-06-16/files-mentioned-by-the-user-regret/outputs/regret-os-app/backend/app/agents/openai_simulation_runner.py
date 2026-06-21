from __future__ import annotations

import asyncio
import json
from typing import Any

from app.agents.agent_output import AgentSimulationOutput, passes_quality_gates
from app.agents.context_agent import ContextPackage
from app.agents.harness import SIMULATION_AGENT_INSTRUCTIONS
from app.agents.simulation_agent_types import DecisionSpec
from app.agents.wellbeing_agent import WellbeingSnapshot
from app.core.config import settings


def maybe_run_openai_simulation_agent(
    spec: DecisionSpec,
    context: ContextPackage,
    wellbeing: WellbeingSnapshot,
    deterministic_draft: list[dict[str, Any]],
) -> AgentSimulationOutput | None:
    if not settings.use_openai_agents or not settings.openai_api_key:
        return None
    try:
        output = asyncio.run(_run_agent(spec, context, wellbeing, deterministic_draft))
    except Exception:
        if settings.environment == "production":
            raise
        return None
    if not passes_quality_gates(output, context):
        return None
    return output


async def _run_agent(
    spec: DecisionSpec,
    context: ContextPackage,
    wellbeing: WellbeingSnapshot,
    deterministic_draft: list[dict[str, Any]],
) -> AgentSimulationOutput:
    from agents import Agent, OpenAIConversationsSession, Runner

    agent = Agent(
        name="Regret OS Simulation Agent",
        model=settings.openai_agent_model,
        instructions=SIMULATION_AGENT_INSTRUCTIONS,
        output_type=AgentSimulationOutput,
    )
    session = OpenAIConversationsSession()
    payload = {
        "decision": {
            "title": spec.title,
            "prompt": spec.prompt,
            "category": spec.category,
            "deadline": spec.deadline.isoformat() if spec.deadline else None,
            "options": [
                spec.option_a.__dict__,
                spec.option_b.__dict__,
            ],
        },
        "context_package": {
            "baseline": context.baseline,
            "similar_decisions": [item.__dict__ for item in context.similar_decisions],
            "memory_attachments": [item.__dict__ for item in context.memory_attachments],
            "active_trajectory": context.active_trajectory,
            "history_thin": context.history_thin,
        },
        "wellbeing": wellbeing.__dict__,
        "deterministic_draft": deterministic_draft,
    }
    result = await Runner.run(
        agent,
        "Refine the deterministic trajectories using only the supplied context. "
        "Return six trajectories and never decide for the user.\n\n"
        + json.dumps(payload, default=str),
        session=session,
        max_turns=3,
    )
    final_output = result.final_output
    if isinstance(final_output, AgentSimulationOutput):
        return final_output
    return AgentSimulationOutput.model_validate(final_output)
