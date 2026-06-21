from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class OptionSpec:
    key: str
    label: str
    description: str
    weekly_hours: float


@dataclass(frozen=True)
class DecisionSpec:
    title: str
    prompt: str
    category: str
    option_a: OptionSpec
    option_b: OptionSpec
    deadline: date | None
