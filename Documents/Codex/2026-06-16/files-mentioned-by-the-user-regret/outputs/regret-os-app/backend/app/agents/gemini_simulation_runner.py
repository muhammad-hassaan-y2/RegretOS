from __future__ import annotations

import json
import re
from typing import Any

from app.agents.agent_output import AgentSimulationOutput, passes_quality_gates
from app.agents.context_agent import ContextPackage
from app.agents.harness import SIMULATION_AGENT_INSTRUCTIONS
from app.agents.simulation_agent_types import DecisionSpec
from app.agents.wellbeing_agent import WellbeingSnapshot
from app.core.config import settings


def maybe_run_gemini_simulation_agent(
    spec: DecisionSpec,
    context: ContextPackage,
    wellbeing: WellbeingSnapshot,
    deterministic_draft: list[dict[str, Any]],
) -> AgentSimulationOutput | None:
    if not settings.use_gemini_agent or settings.ai_provider != "gemini" or not settings.gemini_api_key:
        return None
    try:
        output = _run_agent(spec, context, wellbeing, deterministic_draft)
    except Exception as exc:
        print(f"Gemini simulation agent fallback: {exc}")
        return None
    if not passes_quality_gates(output, context):
        return None
    return output


def _run_agent(
    spec: DecisionSpec,
    context: ContextPackage,
    wellbeing: WellbeingSnapshot,
    deterministic_draft: list[dict[str, Any]],
) -> AgentSimulationOutput:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = _build_prompt(spec, context, wellbeing, deterministic_draft)
    config = types.GenerateContentConfig(
        temperature=0.2,
        response_mime_type="application/json",
    )
    response = None
    errors: list[Exception] = []
    for model in _candidate_models():
        try:
            response = client.models.generate_content(model=model, contents=prompt, config=config)
            break
        except Exception as exc:
            errors.append(exc)
    if response is None:
        raise errors[-1]
    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, AgentSimulationOutput):
        return parsed
    if parsed is not None:
        return AgentSimulationOutput.model_validate(parsed)
    text = getattr(response, "text", None)
    if not text:
        raise RuntimeError("Gemini did not return text content.")
    return AgentSimulationOutput.model_validate_json(_extract_json(text))


def _candidate_models() -> list[str]:
    models = [settings.gemini_agent_model, settings.gemini_agent_fallback_model]
    result = []
    for model in models:
        if model and model not in result:
            result.append(model)
    return result


def _build_prompt(
    spec: DecisionSpec,
    context: ContextPackage,
    wellbeing: WellbeingSnapshot,
    deterministic_draft: list[dict[str, Any]],
) -> str:
    payload = {
        "instructions": SIMULATION_AGENT_INSTRUCTIONS,
        "decision": {
            "title": spec.title,
            "prompt": spec.prompt,
            "category": spec.category,
            "deadline": spec.deadline.isoformat() if spec.deadline else None,
            "options": [spec.option_a.__dict__, spec.option_b.__dict__],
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
        "output_contract": {
            "return_shape": {
                "trajectories": [
                    {
                        "option_key": "A or B",
                        "option_label": "string",
                        "track": "optimistic, realistic, or risky",
                        "confidence_score": "integer 0-100",
                        "pattern_evidence": ["1-5 strings, each containing a number or date"],
                        "insight": "one sentence, 20-280 chars, advisor-like but not a recommendation",
                        "weeks": [
                            {
                                "week": "1-4",
                                "sleep": "number",
                                "energy": "number",
                                "commitments": "number",
                                "deep_work": "number",
                            }
                        ],
                    }
                ],
                "quality_notes": ["optional short strings"],
            },
            "rules": [
                "Return exactly six trajectories: A/B x optimistic/realistic/risky.",
                "Return exactly four weeks per trajectory.",
                "Do not recommend Option A or Option B. The human decides.",
                "Keep all numbers realistic and close to the supplied deterministic draft.",
                "Use only JSON. No markdown, no prose outside JSON.",
            ],
        },
    }
    return (
        "Refine the deterministic trajectories using only this supplied Regret OS context. "
        "Preserve the six-track structure, cite numeric/date evidence, and return JSON only. "
        "Do not add keys outside the return_shape. Keep arrays short.\n\n"
        + json.dumps(payload, default=str)
    )


def _extract_json(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("{"):
        return stripped
    match = re.search(r"\{.*\}", stripped, flags=re.DOTALL)
    if not match:
        raise RuntimeError("Gemini response did not contain a JSON object.")
    return match.group(0)
