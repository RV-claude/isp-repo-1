"""The guardrail (#15): no agent and no Supervisor can loosen a hard rule. Stricter only.

Whatever an AI proposes passes through here before the trader sees it:

- the verdict and each check's level can go up (stricter), never down;
- the action can go from OK to Resize to Cancel, never back; a resize can't exceed what the rules allow;
- the reason can't give advice and can't use a rupee amount the calculators didn't produce;
- a change to the trader's rules is accepted only if it makes them stricter.

Anything that breaks these is replaced by the code's own answer, and the correction is recorded.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, fields, replace

from .calc import SEVERITY, VERDICTS
from .models import TraderRules
from .order_check import OrderCheck

ACTIONS = ("OK", "Resize", "Cancel")
ADVICE = re.compile(
    r"\b(you should (buy|sell|go)|i (would )?recommend|recommend(ed|ing)? (buying|selling|you)|"
    r"buy now|sell now|"
    r"target price|price target|go long|go short|good (trade|entry|buy|bet)|great (trade|entry)|"
    r"(will|going to) (go up|go down|rise|fall|rally|crash)|place (the|this|it) (order )?for you)\b",
    re.IGNORECASE,
)
RUPEES = re.compile(r"₹\s?([\d,]+(?:\.\d+)?)")


class GuardrailError(ValueError):
    """A change that would loosen one of the trader's rules."""


@dataclass(frozen=True)
class Decision:
    verdict: str
    action: str
    resize_to: int | None
    reason: str
    levels: dict[str, str]
    corrections: list[str] = field(default_factory=list)


def _amounts(text: str) -> set[float]:
    return {round(float(m.replace(",", "")), 2) for m in RUPEES.findall(text)}


def known_amounts(baseline: OrderCheck) -> set[float]:
    """Every rupee amount the calculators produced for this order."""
    known: set[float] = set()
    for c in baseline.all_checks():
        known |= _amounts(c.message)
        known |= {round(float(v), 2) for v in c.numbers.values()}
    known |= {round(float(v), 2) for v in baseline.numbers.values()}
    known |= {round(float(v), 2) for v in baseline.charges.as_dict().values()}
    o = baseline.order
    known |= {round(float(v), 2) for v in (o.price, o.stop_loss or 0, o.value)}
    return known | {round(v) for v in known}


def text_problem(text: str, known: set[float]) -> str | None:
    """None if the text is acceptable, else why not: advice wording, or a rupee amount not in `known`."""
    if ADVICE.search(text):
        return "it reads as trading advice"
    known = known | {round(v) for v in known}
    unknown = {a for a in _amounts(text) if a not in known and round(a) not in known}
    if unknown:
        listed = ", ".join(f"₹{a:g}" for a in sorted(unknown))
        return f"it uses rupee amounts the calculators didn't produce ({listed})"
    return None


def check_text(text: str, baseline: OrderCheck) -> str | None:
    """None if the text is acceptable for this order, else why not."""
    return text_problem(text, known_amounts(baseline))


def enforce(baseline: OrderCheck, proposal: dict) -> Decision:
    """Combine an AI proposal with the code's baseline. The result is never looser than the baseline."""
    fixes: list[str] = []

    verdict = proposal.get("verdict", baseline.verdict)
    if verdict not in VERDICTS or VERDICTS.index(verdict) < VERDICTS.index(baseline.verdict):
        fixes.append(f"verdict {verdict!r} kept at {baseline.verdict}")
        verdict = baseline.verdict

    levels = {c.name: c.level for c in baseline.all_checks()}
    for name, level in (proposal.get("levels") or {}).items():
        if name in levels and level in SEVERITY and SEVERITY[level] > SEVERITY[levels[name]]:
            levels[name] = level
        elif name in levels and level != levels[name]:
            fixes.append(f"{name} kept at {levels[name]}")
    worst = max(SEVERITY[lv] for lv in levels.values())
    if VERDICTS.index(verdict) < worst:
        verdict = VERDICTS[worst]

    action = proposal.get("action", baseline.action)
    resize_to = proposal.get("resize_to")
    if action not in ACTIONS or ACTIONS.index(action) < ACTIONS.index(baseline.action):
        fixes.append(f"action {action!r} kept at {baseline.action}")
        action, resize_to = baseline.action, baseline.resize_to
    if action == "Resize":
        if not isinstance(resize_to, int) or resize_to < 1:
            resize_to = baseline.resize_to or baseline.max_quantity
        if resize_to > baseline.max_quantity:
            fixes.append(f"resize to {resize_to} lowered to the rules' maximum {baseline.max_quantity}")
            resize_to = baseline.max_quantity
        if resize_to < 1:
            action, resize_to = "Cancel", None
    else:
        resize_to = None
    if verdict == "Blocked" and action == "OK":
        fixes.append("action OK on a Blocked verdict changed to Cancel")
        action = "Cancel"

    reason = proposal.get("reason") or baseline.reason
    problem = check_text(reason, baseline)
    if problem:
        fixes.append(f"reason replaced: {problem}")
        reason = baseline.reason
    return Decision(verdict, action, resize_to, reason, levels, fixes)


# Which way is stricter for each rule
LOWER_IS_STRICTER = {
    "max_daily_loss",
    "max_risk_per_trade",
    "max_position_pct",
    "max_trades_per_day",
    "max_cost_pct_of_risk",
}
HIGHER_IS_STRICTER = {"cooldown_minutes"}
TRUE_IS_STRICTER = {"no_options_on_expiry_day", "require_stop_loss", "no_mis_after_1500"}


def tighten(rules: TraderRules, changes: dict) -> TraderRules:
    """Apply rule changes proposed by an agent. Only stricter changes pass; others raise GuardrailError.

    The trader can change their own rules any way they like, but not through an agent.
    """
    names = {f.name for f in fields(TraderRules)}
    for name, new in changes.items():
        if name not in names:
            raise GuardrailError(f"Unknown rule {name!r}.")
        old = getattr(rules, name)
        stricter = (
            (name in LOWER_IS_STRICTER and new <= old)
            or (name in HIGHER_IS_STRICTER and new >= old)
            or (name in TRUE_IS_STRICTER and (new is True or new == old))
        )
        if not stricter:
            raise GuardrailError(f"An agent can't loosen {name} (from {old} to {new}). Only the trader can.")
    return replace(rules, **changes)
