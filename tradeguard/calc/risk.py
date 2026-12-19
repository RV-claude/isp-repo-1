"""Risk calculator (#13).

Risk per trade, worst-case daily loss against the limit, and the largest size the rules allow.
"""

from __future__ import annotations

import math
from dataclasses import replace

from ..models import Context, Order
from . import Check, inr
from .exchange import margin_required

ASSUMED_MOVE = 0.05  # with no usable stop-loss on a non-option trade, assume a 5% move against the trader


def risk_of(order: Order) -> tuple[float, float, str | None]:
    """(money at risk, risk per lot or share, assumption). The assumption is None with a stop-loss."""
    lot = order.instrument.lot
    sl = order.stop_loss
    if sl is not None and sl > 0:
        per_unit = order.price - sl if order.side == "BUY" else sl - order.price
        if per_unit > 0:
            return round(per_unit * order.units, 2), round(per_unit * lot, 2), None
    if order.instrument.segment == "OPT" and order.side == "BUY":
        return round(order.value, 2), round(order.price * lot, 2), "the full premium is at risk"
    return (
        round(order.value * ASSUMED_MOVE, 2),
        round(order.price * lot * ASSUMED_MOVE, 2),
        "TradeGuard assumes a 5% move against you",
    )


def loss_today(ctx: Context) -> float:
    """Net loss so far today after charges (0 if the day is up)."""
    net = sum(t.pnl - t.charges for t in ctx.trades_today if not t.is_open)
    return round(max(0.0, -net), 2)


def max_quantity(order: Order, ctx: Context, charges_total: float) -> int:
    """The largest quantity (shares or lots) that keeps every size rule: risk per trade, the day's loss limit,
    free margin and position size. 0 means no size fits."""
    rules = ctx.rules
    _, per, _ = risk_of(order)
    room = rules.max_daily_loss - loss_today(ctx) - charges_total
    by_risk = math.floor(min(rules.max_risk_per_trade, max(0.0, room)) / per) if per > 0 else 0
    one = replace(order, quantity=1)
    by_margin = math.floor(ctx.account.free_margin / margin_required(one)) if margin_required(one) > 0 else 0
    by_size = math.floor(rules.capital * rules.max_position_pct / 100 / one.value) if one.value > 0 else 0
    return max(0, min(by_risk, by_margin, by_size))


def check(order: Order, ctx: Context, charges_total: float) -> list[Check]:
    rules = ctx.rules
    risk, _, assumed = risk_of(order)
    out: list[Check] = []

    sl = order.stop_loss
    wrong_side = (
        sl is not None and sl > 0 and (sl >= order.price if order.side == "BUY" else sl <= order.price)
    )
    if wrong_side:
        where = "below" if order.side == "BUY" else "above"
        out.append(
            Check(
                "stop_loss",
                "warning",
                f"A {order.side} stop-loss belongs {where} the entry (₹{order.price}). ₹{sl} is on the "
                f"wrong side, so {assumed}.",
            )
        )
    elif sl is None or sl <= 0:
        if rules.require_stop_loss:
            out.append(
                Check(
                    "stop_loss",
                    "warning",
                    f"No stop-loss set, so {assumed}. Your rule is a stop-loss on every trade.",
                )
            )
    else:
        out.append(Check("stop_loss", "ok", f"Set at ₹{sl}."))

    limit = rules.max_risk_per_trade
    n = {"risk": risk, "limit": limit}
    if risk > 2 * limit:
        out.append(
            Check(
                "risk_per_trade",
                "blocked",
                f"{inr(risk)} at risk, more than double your {inr(limit)} limit.",
                n,
            )
        )
    elif risk > limit:
        out.append(
            Check("risk_per_trade", "warning", f"{inr(risk)} at risk, above your {inr(limit)} limit.", n)
        )
    else:
        out.append(Check("risk_per_trade", "ok", f"{inr(risk)} at risk, within your {inr(limit)} limit.", n))

    lost = loss_today(ctx)
    worst = round(lost + risk + charges_total, 2)
    n = {"loss_today": lost, "worst_case": worst, "limit": rules.max_daily_loss}
    if worst > rules.max_daily_loss:
        out.append(
            Check(
                "daily_loss_limit",
                "blocked",
                f"You are down {inr(lost)} today after charges. If this stop is hit, the day's loss "
                f"becomes {inr(worst)}, past your {inr(rules.max_daily_loss)} limit.",
                n,
            )
        )
    else:
        out.append(
            Check(
                "daily_loss_limit",
                "ok",
                f"Worst case today: {inr(worst)} of your {inr(rules.max_daily_loss)} limit.",
                n,
            )
        )

    pct = order.value / rules.capital * 100
    n = {"value": round(order.value, 2), "pct_of_capital": round(pct, 1), "limit_pct": rules.max_position_pct}
    if pct > rules.max_position_pct:
        out.append(
            Check(
                "position_size",
                "warning",
                f"{inr(order.value)} is {pct:.1f}% of your capital; your limit is "
                f"{rules.max_position_pct:g}%.",
                n,
            )
        )
    else:
        out.append(Check("position_size", "ok", f"{inr(order.value)} is {pct:.1f}% of your capital.", n))
    return out
