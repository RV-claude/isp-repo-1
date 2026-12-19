"""Behaviour pattern detector (#14): revenge trade, trading inside the cool-down, overtrading."""

from __future__ import annotations

from datetime import datetime

from ..models import Context
from . import Check, inr

REVENGE_SIZE = 1.3  # a bet this many times the day's usual risk, right after a loss, is a revenge trade


def minutes_since(ctx: Context, at) -> int:
    then = datetime.combine(ctx.now.date(), at, tzinfo=ctx.now.tzinfo)
    return int((ctx.now - then).total_seconds() // 60)


def check(risk: float, ctx: Context) -> list[Check]:
    rules, trades = ctx.rules, ctx.trades_today
    out: list[Check] = []

    n = len(trades) + 1
    if len(trades) >= rules.max_trades_per_day:
        out.append(
            Check(
                "overtrading",
                "warning",
                f"This would be trade {n} today; your limit is {rules.max_trades_per_day}.",
                {"trade_number": n, "limit": rules.max_trades_per_day},
            )
        )
    else:
        out.append(
            Check(
                "overtrading",
                "ok",
                f"Trade {n} of {rules.max_trades_per_day} today.",
                {"trade_number": n, "limit": rules.max_trades_per_day},
            )
        )

    closed = sorted((t for t in trades if not t.is_open), key=lambda t: t.at)
    if closed and closed[-1].pnl < 0:
        last = closed[-1]
        mins = minutes_since(ctx, last.at)
        if 0 <= mins < rules.cooldown_minutes:
            usual = sum(t.risk for t in closed) / len(closed)
            numbers = {
                "last_loss": -last.pnl,
                "minutes_ago": mins,
                "usual_risk": round(usual, 2),
                "times_usual": round(risk / usual, 1) if usual else 0.0,
            }
            if usual and risk >= REVENGE_SIZE * usual:
                out.append(
                    Check(
                        "revenge_trade",
                        "blocked",
                        f"Your last trade lost {inr(-last.pnl)} {mins} min ago, and this one risks "
                        f"{inr(risk)}, {risk / usual:.1f}× your usual size today. A bigger bet right after "
                        "a loss is how a bad day becomes a very bad one.",
                        numbers,
                    )
                )
            else:
                out.append(
                    Check(
                        "cooldown",
                        "warning",
                        f"Your last trade lost {inr(-last.pnl)} {mins} min ago. Your cool-down is "
                        f"{rules.cooldown_minutes} minutes.",
                        numbers,
                    )
                )
    return out
