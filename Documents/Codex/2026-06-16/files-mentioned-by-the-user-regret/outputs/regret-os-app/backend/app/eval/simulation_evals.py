from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.agents.context_agent import ContextPackage, SimilarDecision
from app.agents.simulation_agent import DecisionSpec, OptionSpec, SimulationAgent
from app.agents.wellbeing_agent import WellbeingSnapshot

NUMBER_RE = re.compile(r"\d")


def _similar(count: int) -> list[SimilarDecision]:
    return [
        SimilarDecision(
            id=f"synthetic-{index}",
            title=f"Synthetic past decision {index}",
            category="commitment",
            created_at=f"2026-0{(index % 6) + 1}-15",
            selected_option="A" if index % 2 else "B",
            similarity=0.8 - index * 0.02,
        )
        for index in range(count)
    ]


def _evaluate_scenario(item: dict[str, Any]) -> dict[str, Any]:
    agent = SimulationAgent(db=None)  # type: ignore[arg-type]
    context = ContextPackage(
        baseline=item["baseline"],
        decision_embedding=[],
        similar_decisions=_similar(item["similar_count"]),
        memory_attachments=[],
        active_trajectory=None,
        history_thin=item["similar_count"] < 2,
    )
    wellbeing = WellbeingSnapshot(
        status="watch" if item["baseline"]["current_cognitive_load"] >= 65 else "stable",
        sleep_reserve=item["baseline"]["avg_sleep_hours"] - item["baseline"]["min_sleep_hours"],
        stress_pressure=7,
        focus_reserve=6,
        evidence=["synthetic eval"],
    )
    decision = DecisionSpec(
        title=item["decision"]["title"],
        prompt=item["decision"]["prompt"],
        category=item["decision"]["category"],
        option_a=OptionSpec(key="A", **item["decision"]["option_a"]),
        option_b=OptionSpec(key="B", **item["decision"]["option_b"]),
        deadline=None,
    )
    pressures = agent._option_pressures(decision, context, wellbeing)
    weeks_a = agent._weeks(decision.option_a, context, pressures["A"])
    weeks_b = agent._weeks(decision.option_b, context, pressures["B"])
    week_two_a = weeks_a[1]
    week_two_b = weeks_b[1]
    diverged_metrics = []
    for metric in ("sleep", "energy", "commitments", "deep_work"):
        left = float(week_two_a[metric])
        right = float(week_two_b[metric])
        baseline_value = max(abs(left), abs(right), 1)
        if abs(left - right) / baseline_value >= 0.05:
            diverged_metrics.append(metric)

    confidence = agent._confidence_score(context, "realistic")
    evidence = agent._pattern_evidence(context)
    checks = {
        "week_2_divergence": len(diverged_metrics) >= 2,
        "confidence_calibrated": not (item["similar_count"] < 3 and confidence > 75),
        "pattern_evidence_specific": all(NUMBER_RE.search(line) for line in evidence),
    }
    return {
        "name": item["name"],
        "passed": all(checks.values()),
        "checks": checks,
        "similar_count": item["similar_count"],
        "realistic_confidence": confidence,
        "diverged_metrics": diverged_metrics,
        "pattern_evidence": evidence,
    }


def run_evals() -> list[dict[str, Any]]:
    fixture = Path(__file__).parent / "fixtures" / "simulation_scenarios.json"
    scenarios = json.loads(fixture.read_text(encoding="utf-8"))
    return [_evaluate_scenario(item) for item in scenarios]


def main() -> int:
    results = run_evals()
    for result in results:
        status = "PASS" if result["passed"] else "FAIL"
        print(f"{status} {result['name']} confidence={result['realistic_confidence']} divergence={','.join(result['diverged_metrics'])}")
    passed = sum(1 for result in results if result["passed"])
    print(f"\n{passed}/{len(results)} scenarios passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
