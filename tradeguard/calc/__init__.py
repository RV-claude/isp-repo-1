"""The calculators (milestone 3). Plain Python: every number and every rule decision is made here,
never by an AI.

Each calculator returns a list of Check results. The agents (milestone 4) only explain these, and the
guardrail stops anyone from loosening them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Level = Literal["ok", "info", "warning", "blocked"]
SEVERITY: dict[str, int] = {"ok": 0, "info": 0, "warning": 1, "blocked": 2}
VERDICTS = ("Clear", "Warning", "Blocked")


@dataclass(frozen=True)
class Check:
    name: str
    level: Level
    message: str
    numbers: dict[str, float] = field(default_factory=dict)

    @property
    def flagged(self) -> bool:
        return SEVERITY[self.level] > 0


def verdict_of(checks: list[Check]) -> str:
    """Clear, Warning or Blocked: the worst level among the checks."""
    worst = max((SEVERITY[c.level] for c in checks), default=0)
    return VERDICTS[worst]


def inr(amount: float, paise: bool = False) -> str:
    """₹ in the Indian style: ₹1,00,000. paise=True keeps two decimals."""
    sign = "−" if amount < 0 else ""
    amount = abs(amount)
    whole, frac = (f"{amount:.2f}" if paise else f"{round(amount):.0f}.00").split(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    text = ",".join([*groups, tail]) if groups else tail
    return f"{sign}₹{text}" + (f".{frac}" if paise else "")
