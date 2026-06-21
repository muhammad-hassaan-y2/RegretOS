from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from asyncio import to_thread
from dataclasses import dataclass, replace
from typing import Any, TypeVar

from .models import (
    AgentTraceStep,
    BaselineIn,
    ContextOutput,
    DecisionIn,
    PriorityOutput,
    SimulationOutput,
    Trajectory,
    WeeklyProjection,
    WellbeingOutput,
)
from .settings import settings


class AIConfigurationError(RuntimeError):
    pass


class AIProviderError(RuntimeError):
    pass


ModelT = TypeVar("ModelT")


@dataclass
class PipelineContext:
    user_id: str
    baseline: dict[str, Any]
    decision: dict[str, Any]
    similar_decisions: list[dict[str, Any]]
    priority: dict[str, Any] | None = None
    context: dict[str, Any] | None = None
    wellbeing: dict[str, Any] | None = None


@dataclass
class AgentPipelineResult:
    result: SimulationOutput
    trace: list[AgentTraceStep]


def ensure_ai_ready() -> None:
    if not os.getenv("GEMINI_API_KEY") and not os.getenv("GOOGLE_API_KEY") and not settings.gemini_api_key:
        raise AIConfigurationError(
            "GEMINI_API_KEY is not configured. Add it to the backend environment to run live Gemini simulations."
        )


def _context_block(ctx: PipelineContext) -> str:
    return json.dumps(
        {
            "user_id": ctx.user_id,
            "baseline": ctx.baseline,
            "decision": ctx.decision,
            "similar_decisions": ctx.similar_decisions,
            "priority_assessment": ctx.priority,
            "context_assessment": ctx.context,
            "wellbeing_assessment": ctx.wellbeing,
        },
        indent=2,
    )


def _priority_instructions(ctx: PipelineContext) -> str:
    return f"""
You are the Regret OS Priority Agent, acting like a Chief of Staff.

Your job is to decide how much attention today's decision deserves before simulation.
Rank the decision, surface immediate attention points, and explain the risk score.

Use only this context:
{_context_block(ctx)}

Return the PriorityOutput schema.
""".strip()


def _context_instructions(ctx: PipelineContext) -> str:
    return f"""
You are the Regret OS Context Agent, acting like a personal historian.

Your job is to compare the current decision with remembered decisions and baseline patterns.
Do not invent memory. If memory is thin, say exactly what is missing.

Use only this context:
{_context_block(ctx)}

Return the ContextOutput schema.
""".strip()


def _wellbeing_instructions(ctx: PipelineContext) -> str:
    return f"""
You are the Regret OS Wellbeing Agent.

Your job is to detect overload signals, recovery risk, and protective constraints.
Do not diagnose, treat, or give medical advice. Stay in productivity and overload language.

Use only this context:
{_context_block(ctx)}

Return the WellbeingOutput schema.
""".strip()


def _simulation_instructions(ctx: PipelineContext) -> str:
    return f"""
You are the Regret OS Simulation Agent, acting like a futures analyst.

Use the specialist outputs from Priority, Context, and Wellbeing to produce the final four-week projection.

Rules:
- Produce exactly three trajectories: optimistic, realistic, and history_suggests.
- Each trajectory must contain exactly four weekly projections.
- Ground every projection in baseline patterns, similar decisions, and specialist assessments.
- Show confidence honestly.
- Never tell the user to accept or decline. The final life decision stays with the human.
- Do not diagnose mental health conditions.

Use only this context:
{_context_block(ctx)}

Return the SimulationOutput schema.
""".strip()


async def _run_specialist(
    agent_name: str,
    instructions_builder,
    output_type: type[ModelT],
    model: str,
    prompt: dict[str, Any],
    context: PipelineContext,
) -> ModelT:
    ensure_ai_ready()
    system_instruction = instructions_builder(context)
    user_prompt = json.dumps(
        {
            "agent": agent_name,
            "input": prompt,
            "schema_name": output_type.__name__,
            "json_schema": output_type.model_json_schema(),
            "output_rule": "Return only valid JSON matching json_schema. No markdown, no commentary.",
        },
        indent=2,
    )
    return await to_thread(
        _call_gemini_json,
        model,
        system_instruction,
        user_prompt,
        output_type,
    )


def _call_gemini_json(
    model: str,
    system_instruction: str,
    user_prompt: str,
    output_type: type[ModelT],
) -> ModelT:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or settings.gemini_api_key
    if not api_key:
        raise AIConfigurationError("GEMINI_API_KEY is not configured.")

    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.28,
            "responseMimeType": "application/json",
            "responseSchema": output_type.model_json_schema(),
        },
    }
    try:
        data = _post_gemini(model, api_key, payload)
    except AIProviderError as exc:
        if "response" not in str(exc).lower() and "schema" not in str(exc).lower():
            raise
        payload["generationConfig"] = {
            "temperature": 0.28,
            "responseMimeType": "application/json",
        }
        data = _post_gemini(model, api_key, payload)
    return _parse_gemini_output(data, output_type)


def _post_gemini(model: str, api_key: str, payload: dict[str, Any]) -> dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise AIProviderError(f"Gemini API returned HTTP {exc.code}: {_safe_provider_detail(detail)}") from exc
    except urllib.error.URLError as exc:
        raise AIProviderError(f"Gemini API request failed: {exc.reason}") from exc


def _safe_provider_detail(detail: str) -> str:
    try:
        parsed = json.loads(detail)
        message = parsed.get("error", {}).get("message")
        if message:
            return str(message)[:500]
    except json.JSONDecodeError:
        pass
    return detail[:500]


def _parse_gemini_output(data: dict[str, Any], output_type: type[ModelT]) -> ModelT:
    parts = (
        data.get("candidates", [{}])[0]
        .get("content", {})
        .get("parts", [])
    )
    text = "\n".join(str(part.get("text", "")) for part in parts if part.get("text"))
    if not text:
        raise AIProviderError("Gemini did not return text content.")
    cleaned = _clean_json_text(text)
    try:
        return output_type.model_validate_json(cleaned)
    except Exception as exc:
        raise AIProviderError(f"Gemini returned invalid {output_type.__name__} JSON.") from exc


def _clean_json_text(text: str) -> str:
    trimmed = text.strip()
    if trimmed.startswith("```"):
        trimmed = re.sub(r"^```(?:json)?\s*", "", trimmed)
        trimmed = re.sub(r"\s*```$", "", trimmed)
    return trimmed.strip()


async def run_agent_pipeline(
    user_id: str,
    baseline: BaselineIn,
    decision: DecisionIn,
    similar_decisions: list[dict[str, Any]],
    session_id: str,
) -> AgentPipelineResult:
    ensure_ai_ready()

    base_context = PipelineContext(
        user_id=user_id,
        baseline=baseline.model_dump(),
        decision=decision.model_dump(),
        similar_decisions=similar_decisions,
    )
    prompt = {
        "task": "analyze_decision",
        "decision": decision.model_dump(),
        "baseline": baseline.model_dump(),
        "similar_decisions": similar_decisions,
    }

    priority = await _run_specialist(
        "Regret OS Priority Agent",
        _priority_instructions,
        PriorityOutput,
        settings.fast_model,
        prompt,
        base_context,
    )
    priority_context = replace(base_context, priority=priority.model_dump())

    context_output = await _run_specialist(
        "Regret OS Context Agent",
        _context_instructions,
        ContextOutput,
        settings.fast_model,
        prompt,
        priority_context,
    )
    context_context = replace(priority_context, context=context_output.model_dump())

    wellbeing = await _run_specialist(
        "Regret OS Wellbeing Agent",
        _wellbeing_instructions,
        WellbeingOutput,
        settings.fast_model,
        prompt,
        context_context,
    )
    simulation_context = replace(context_context, wellbeing=wellbeing.model_dump())

    result = await _run_specialist(
        "Regret OS Simulation Agent",
        _simulation_instructions,
        SimulationOutput,
        settings.model,
        {
            **prompt,
            "priority_assessment": priority.model_dump(),
            "context_assessment": context_output.model_dump(),
            "wellbeing_assessment": wellbeing.model_dump(),
            "output_contract": "Return the SimulationOutput schema only.",
        },
        simulation_context,
    )

    trace = [
        AgentTraceStep(
            agent="Priority Agent",
            role="Chief of Staff",
            status="completed",
            summary=f"{priority.attention_rank} attention, risk score {priority.risk_score}/100. {priority.rationale}",
            confidence=priority.confidence,
            evidence=priority.immediate_attention,
        ),
        AgentTraceStep(
            agent="Context Agent",
            role="Personal Historian",
            status="completed",
            summary=context_output.memory_summary,
            confidence=context_output.confidence,
            evidence=context_output.matching_patterns,
        ),
        AgentTraceStep(
            agent="Wellbeing Agent",
            role="Overload Monitor",
            status="completed",
            summary=f"{wellbeing.overload_risk} overload risk.",
            confidence=wellbeing.confidence,
            evidence=wellbeing.overload_signals + wellbeing.protective_constraints,
        ),
        AgentTraceStep(
            agent="Simulation Agent",
            role="Futures Analyst",
            status="completed",
            summary=result.key_tradeoff,
            confidence=_lowest_confidence([item.confidence for item in result.trajectories]),
            evidence=[result.confidence_note],
        ),
    ]
    return AgentPipelineResult(result=result, trace=trace)


def run_demo_pipeline(
    baseline: BaselineIn,
    decision: DecisionIn,
    similar_decisions: list[dict[str, Any]],
) -> AgentPipelineResult:
    priority = _demo_priority(baseline, decision, similar_decisions)
    context_output = _demo_context(baseline, similar_decisions)
    wellbeing = _demo_wellbeing(baseline, decision)
    result = _demo_simulation(baseline, decision, similar_decisions, priority, context_output, wellbeing)
    trace = [
        AgentTraceStep(
            agent="Priority Agent",
            role="Chief of Staff",
            status="demo",
            summary=f"{priority.attention_rank} attention, risk score {priority.risk_score}/100. {priority.rationale}",
            confidence=priority.confidence,
            evidence=priority.immediate_attention,
        ),
        AgentTraceStep(
            agent="Context Agent",
            role="Personal Historian",
            status="demo",
            summary=context_output.memory_summary,
            confidence=context_output.confidence,
            evidence=context_output.matching_patterns,
        ),
        AgentTraceStep(
            agent="Wellbeing Agent",
            role="Overload Monitor",
            status="demo",
            summary=f"{wellbeing.overload_risk} overload risk.",
            confidence=wellbeing.confidence,
            evidence=wellbeing.overload_signals + wellbeing.protective_constraints,
        ),
        AgentTraceStep(
            agent="Simulation Agent",
            role="Futures Analyst",
            status="demo",
            summary=result.key_tradeoff,
            confidence=_lowest_confidence([item.confidence for item in result.trajectories]),
            evidence=[result.confidence_note],
        ),
    ]
    return AgentPipelineResult(result=result, trace=trace)


def _demo_priority(
    baseline: BaselineIn,
    decision: DecisionIn,
    similar_decisions: list[dict[str, Any]],
) -> PriorityOutput:
    pressure_bonus = {"low": 4, "medium": 10, "high": 18}[decision.deadline_pressure]
    hours_bonus = min(32, round(decision.extra_hours_per_week * 2.4))
    load_bonus = max(0, baseline.current_cognitive_load - 60)
    reversibility_bonus = 0 if decision.reversible else 10
    outcome_bonus = 0
    if any(_outcome_regret_score(item) >= 7 for item in similar_decisions):
        outcome_bonus = 12
    elif any(item.get("outcome") for item in similar_decisions):
        outcome_bonus = 5
    risk_score = min(
        100,
        pressure_bonus + hours_bonus + load_bonus + reversibility_bonus + outcome_bonus,
    )
    if risk_score >= 82:
        rank = "urgent"
    elif risk_score >= 62:
        rank = "high"
    elif risk_score >= 38:
        rank = "medium"
    else:
        rank = "low"
    attention = [
        f"{decision.extra_hours_per_week:g} additional hours/week",
        f"{decision.deadline_pressure} deadline pressure",
        f"{baseline.current_open_commitments} current commitments",
    ]
    if outcome_bonus:
        attention.append("prior outcome memory raises regret risk")
    return PriorityOutput(
        attention_rank=rank,
        risk_score=risk_score,
        immediate_attention=attention,
        rationale="This decision competes with already-loaded weeks and should be evaluated before committing.",
        confidence="medium",
    )


def _demo_context(baseline: BaselineIn, similar_decisions: list[dict[str, Any]]) -> ContextOutput:
    patterns = [pattern.pattern for pattern in baseline.past_patterns[:5]]
    outcome_lessons = [_outcome_lesson(item) for item in similar_decisions if item.get("outcome")]
    outcome_lessons = [lesson for lesson in outcome_lessons if lesson]
    if similar_decisions:
        if outcome_lessons:
            memory_summary = (
                f"Found {len(similar_decisions)} similar remembered decision(s), including "
                f"{len(outcome_lessons)} recorded outcome(s)."
            )
            confidence = "high"
        else:
            memory_summary = f"Found {len(similar_decisions)} similar remembered decision(s), but no recorded outcomes yet."
            confidence = "medium"
    elif patterns:
        memory_summary = "No prior saved decisions match yet; using baseline pattern memory."
        confidence = "medium"
    else:
        memory_summary = "Memory is thin: no similar saved decisions or baseline patterns are available."
        confidence = "low"
    return ContextOutput(
        memory_summary=memory_summary,
        matching_patterns=outcome_lessons + patterns,
        missing_context=[] if patterns else ["Prior outcomes", "Deadline history", "Recovery pattern"],
        confidence=confidence,
    )


def _outcome_regret_score(decision: dict[str, Any]) -> int:
    outcome = decision.get("outcome") or {}
    try:
        return int(outcome.get("regret_level", 0))
    except (TypeError, ValueError):
        return 0


def _outcome_lesson(decision: dict[str, Any]) -> str:
    outcome = decision.get("outcome") or {}
    if not outcome:
        return ""
    title = decision.get("title", "Prior decision")
    status = str(outcome.get("status", "recorded")).replace("_", " ")
    regret = outcome.get("regret_level", "?")
    lesson = outcome.get("lesson") or outcome.get("what_happened") or "No lesson recorded"
    return f"Prior outcome: {title} ended {status}, regret {regret}/10. Lesson: {lesson}"


def _demo_wellbeing(baseline: BaselineIn, decision: DecisionIn) -> WellbeingOutput:
    projected_pressure = baseline.current_cognitive_load + decision.extra_hours_per_week * 2
    if projected_pressure >= 92:
        risk = "critical"
    elif projected_pressure >= 78:
        risk = "high"
    elif projected_pressure >= 60:
        risk = "medium"
    else:
        risk = "low"
    signals = list(baseline.overload_signals[:4])
    if decision.requires_evening_work:
        signals.append("evening work threatens sleep boundary")
    constraints = [
        "protect a minimum sleep floor",
        "define a rollback point before week 2",
    ]
    return WellbeingOutput(
        overload_risk=risk,
        overload_signals=signals,
        protective_constraints=constraints,
        confidence="medium" if signals else "low",
    )


def _demo_simulation(
    baseline: BaselineIn,
    decision: DecisionIn,
    similar_decisions: list[dict[str, Any]],
    priority: PriorityOutput,
    context_output: ContextOutput,
    wellbeing: WellbeingOutput,
) -> SimulationOutput:
    base_sleep = baseline.avg_sleep_hours
    base_load = baseline.current_cognitive_load
    base_commitments = baseline.current_open_commitments
    base_deep_work = baseline.weekly_deep_work_hours
    base_creative = baseline.weekly_creative_output_score

    pressure_weight = {"low": 0.7, "medium": 1.0, "high": 1.25}[decision.deadline_pressure]
    evening_penalty = 0.55 if decision.requires_evening_work else 0.25
    memory_factor = min(1.4, 1 + (len(similar_decisions) * 0.08))
    risk_factor = 1 + (priority.risk_score / 320)
    wellbeing_factor = {"low": 0.88, "medium": 1.0, "high": 1.14, "critical": 1.28}[
        wellbeing.overload_risk
    ]
    hour_pressure = decision.extra_hours_per_week * pressure_weight * memory_factor * risk_factor
    evidence = context_output.matching_patterns or [
        "No prior baseline pattern was provided, so this projection uses low-confidence workload math."
    ]

    scenarios = [
        ("optimistic", 0.62, "medium", "You contain the scope and protect recovery windows."),
        ("realistic", 0.95, "medium", "The added work competes directly with your existing commitments."),
        (
            "history_suggests",
            1.18 * wellbeing_factor,
            "high" if baseline.past_patterns else "low",
            "Your stated patterns suggest the cost compounds after the first deadline bump.",
        ),
    ]

    trajectories: list[Trajectory] = []
    for scenario, multiplier, confidence, summary in scenarios:
        weekly: list[WeeklyProjection] = []
        for week in range(1, 5):
            ramp = 0.72 + (week * 0.18)
            load_increase = hour_pressure * multiplier * ramp
            sleep_drop = (load_increase / 18) + (evening_penalty * multiplier)
            projected_sleep = max(3.5, round(base_sleep - sleep_drop, 1))
            cognitive_load = min(100, round(base_load + load_increase + (week - 1) * 3))
            open_commitments = base_commitments + 1 + (1 if cognitive_load > 82 and week >= 3 else 0)
            deep_work = max(0, round(base_deep_work - (load_increase / 4), 1))
            creative = max(0, round(base_creative - (max(0, cognitive_load - 70) / 13), 1))
            flags = []
            if projected_sleep < 5.8:
                flags.append("sleep debt risk")
            if cognitive_load > 82:
                flags.append("overload threshold crossed")
            if open_commitments > 8:
                flags.append("commitment spillover likely")

            weekly.append(
                WeeklyProjection(
                    week=week,
                    projected_sleep_hours=projected_sleep,
                    projected_open_commitments=open_commitments,
                    projected_deep_work_hours=deep_work,
                    projected_creative_output_score=creative,
                    cognitive_load=cognitive_load,
                    overload_flags=flags,
                )
            )

        trajectories.append(
            Trajectory(
                scenario=scenario,
                summary=summary,
                confidence=confidence,
                weekly=weekly,
                evidence_used=evidence,
                likely_regret=_likely_regret(decision, weekly[-1].cognitive_load, weekly[-1].projected_sleep_hours),
                possible_upside=_possible_upside(decision),
            )
        )

    return SimulationOutput(
        decision_title=decision.title,
        memory_read=context_output.memory_summary,
        trajectories=trajectories,
        key_tradeoff=(
            f"This adds roughly {decision.extra_hours_per_week:g} hours/week while your current load is "
            f"{baseline.current_cognitive_load}/100 and you already carry "
            f"{baseline.current_open_commitments} commitments."
        ),
        human_handoff=(
            "Regret OS is showing the tradeoff, not making the call. The final choice stays with the "
            "human: decide whether the upside is worth the projected sleep and focus cost."
        ),
        confidence_note=(
            "Transparent demo-mode specialist pipeline. It is deterministic and pattern-informed, not a live model call."
        ),
        audit_note=(
            "Generated by the local specialist fallback because GEMINI_API_KEY is not configured. Use a key for live Gemini output."
        ),
    )


def _lowest_confidence(values: list[str]) -> str:
    order = {"low": 0, "medium": 1, "high": 2}
    return min(values or ["low"], key=lambda value: order[value])


def _likely_regret(decision: DecisionIn, final_load: int, final_sleep: float) -> str:
    if final_load > 86 and final_sleep < 5.8:
        return "The likely regret is saying yes before protecting sleep and recovery capacity."
    if decision.deadline_pressure == "high":
        return "The likely regret is underestimating coordination and deadline spillover."
    return "The likely regret is letting a reversible commitment quietly become fixed."


def _possible_upside(decision: DecisionIn) -> str:
    if decision.reversible:
        return "The upside is real if you define a small trial scope and preserve the option to step back."
    return "The upside may be meaningful, but the low reversibility makes the initial commitment more expensive."
