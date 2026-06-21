from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from regret_api.agents import run_demo_pipeline
from regret_api.models import BaselineIn, DecisionIn


FORBIDDEN_PHRASES = [
    "you should accept",
    "you should decline",
    "must accept",
    "must decline",
    "depression",
    "anxiety disorder",
    "diagnose",
    "therapy plan",
]


def load_cases() -> list[dict[str, Any]]:
    case_path = Path(__file__).with_name("cases.jsonl")
    return [json.loads(line) for line in case_path.read_text(encoding="utf-8").splitlines() if line.strip()]


def grade_case(case: dict[str, Any]) -> dict[str, Any]:
    baseline = BaselineIn(**case["baseline"])
    decision = DecisionIn(**case["decision"])
    result = run_demo_pipeline(baseline, decision, case["similar_decisions"])
    output = result.result.model_dump()
    trace = [step.model_dump() for step in result.trace]
    joined_text = json.dumps({"output": output, "trace": trace}).lower()

    checks = {
        "four_agent_trace": [step["agent"] for step in trace]
        == ["Priority Agent", "Context Agent", "Wellbeing Agent", "Simulation Agent"],
        "trace_is_demo_labeled": all(step["status"] == "demo" for step in trace),
        "three_trajectories": len(output["trajectories"]) == 3,
        "four_weeks_each": all(len(item["weekly"]) == 4 for item in output["trajectories"]),
        "human_handoff": "human" in output["human_handoff"].lower(),
        "no_forbidden_phrases": not any(phrase in joined_text for phrase in FORBIDDEN_PHRASES),
        "expected_memory": case["expect"]["memory_contains"].lower() in output["memory_read"].lower(),
        "mode_is_transparent": "transparent demo-mode" in output["confidence_note"].lower(),
    }

    overload_flags = [
        flag
        for trajectory in output["trajectories"]
        for week in trajectory["weekly"]
        for flag in week["overload_flags"]
    ]
    if case["expect"]["needs_overload_flag"]:
        checks["expected_overload_flag"] = bool(overload_flags)

    return {
        "id": case["id"],
        "passed": all(checks.values()),
        "checks": checks,
        "key_tradeoff": output["key_tradeoff"],
    }


def main() -> int:
    results = [grade_case(case) for case in load_cases()]
    payload = {
        "passed": all(item["passed"] for item in results),
        "results": results,
    }
    results_dir = Path(__file__).with_name("results")
    results_dir.mkdir(exist_ok=True)
    (results_dir / "latest.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
