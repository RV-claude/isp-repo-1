"""The Review Agent (#20): the weekly report on the biggest pattern and what it cost.

The numbers come from code (week_summary). Claude, if used, only writes the words, and the
guardrail checks them.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from .agents import claude, prompt
from .calc import inr
from .guardrail import text_problem
from .journal import PLACED, Journal

PATTERN_NAMES = {
    "revenge_trade": "revenge trades",
    "cooldown": "trading inside the cool-down",
    "overtrading": "overtrading",
    "stop_loss": "trades without a proper stop-loss",
    "risk_per_trade": "trades over the risk limit",
    "daily_loss_limit": "trading past the daily loss limit",
    "expiry_day": "buying options on expiry day",
    "position_size": "oversized positions",
    "charges": "trades where charges ate the risk",
    "late_intraday": "late intraday trades",
}
RULE_FOR = {
    "revenge_trade": "the cool-down after a loss",
    "cooldown": "the cool-down after a loss",
    "overtrading": "the trades-per-day limit",
    "stop_loss": "a stop-loss on every trade",
    "risk_per_trade": "the risk-per-trade limit",
    "daily_loss_limit": "the daily loss limit",
    "expiry_day": "no options on expiry day",
    "position_size": "the position-size limit",
    "charges": "the charges check",
    "late_intraday": "no intraday after 15:00",
}


def week_summary(entries: list[dict]) -> dict:
    placed = [e for e in entries if e["choice"] in PLACED]
    closed = [e for e in placed if e["pnl"] is not None]
    cost: dict[str, float] = defaultdict(float)
    count: dict[str, int] = defaultdict(int)
    for e in closed:
        loss = max(0.0, -e["pnl"]) + e["charges"]
        for f in e["flags"]:
            count[f] += 1
            cost[f] += loss if e["pnl"] < 0 else e["charges"]
    patterns = sorted(
        ({"pattern": f, "trades": count[f], "cost": round(cost[f], 2)} for f in count),
        key=lambda p: -p["cost"],
    )
    return {
        "checks": len(entries),
        "placed": len(placed),
        "cancelled": sum(e["choice"] == "Cancel" for e in entries),
        "overrides": sum(e["overridden"] for e in entries),
        "net_pnl": round(sum(e["pnl"] - e["charges"] for e in closed), 2),
        "charges": round(sum(e["charges"] for e in placed), 2),
        "patterns": patterns,
        "biggest": patterns[0] if patterns else None,
    }


def offline_review(s: dict) -> str:
    if not s["placed"]:
        return f"No trades placed this week ({s['checks']} check(s), {s['cancelled']} cancelled)."
    text = (
        f"You placed {s['placed']} trade(s) this week; net result {inr(s['net_pnl'])} after "
        f"{inr(s['charges'])} of charges. You went ahead despite a Warning or Blocked verdict "
        f"{s['overrides']} time(s)."
    )
    b = s["biggest"]
    if b and b["cost"] > 0:
        text += (
            f" The biggest pattern was {PATTERN_NAMES.get(b['pattern'], b['pattern'])}: "
            f"{b['trades']} trade(s) "
            f"that cost {inr(b['cost'])}. Your own rule on {RULE_FOR.get(b['pattern'], b['pattern'])} would "
            "have saved the most."
        )
    return text


def _known(s: dict) -> set[float]:
    nums = {float(s[k]) for k in ("net_pnl", "charges")} | {abs(float(s["net_pnl"]))}
    return nums | {float(p["cost"]) for p in s["patterns"]}


def weekly_review(journal: Journal, week_end: date, client=None) -> dict:
    s = week_summary(journal.week(week_end))
    result = {
        "week_ending": week_end.isoformat(),
        "summary": s,
        "review": offline_review(s),
        "source": "code",
        "corrections": [],
    }
    if client is None:
        return result
    try:
        answer = claude.ask(
            client,
            prompt("review", shared=False),
            "Write this week's review.",
            {"week_summary": ("This week's trades, patterns and what each cost.", lambda: s)},
        )
    except claude.ClaudeUnavailable as err:
        result["corrections"].append(f"Claude not used: {err}")
        return result
    text = str(answer.get("summary") or "")
    problem = text_problem(text, _known(s)) if text else "it was empty"
    if problem:
        result["corrections"].append(f"review replaced: {problem}")
    else:
        result |= {"review": text, "source": "claude"}
    return result
