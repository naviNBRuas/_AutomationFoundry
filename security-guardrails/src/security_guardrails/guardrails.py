from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Any, List


@dataclass
class RailOutcome:
    name: str
    passed: bool
    reason: str


Rail = Callable[[Dict[str, Any]], RailOutcome]


class GuardrailSet:
    """Collection of guardrails evaluated with fail-fast semantics."""

    def __init__(self) -> None:
        self.rails: List[Rail] = []

    def add(self, rail: Rail) -> None:
        self.rails.append(rail)

    def evaluate(self, context: Dict[str, Any]) -> List[RailOutcome]:
        outcomes: List[RailOutcome] = []
        for rail in self.rails:
            result = rail(context)
            outcomes.append(result)
            if not result.passed:
                break
        return outcomes
