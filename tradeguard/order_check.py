"""Run every calculator on one order and decide the code's verdict and action (milestone 3).

This is the baseline the agents explain and the guardrail enforces: Clear / Warning / Blocked, one
action (Cancel, Resize or OK) and the reason in rupees. TradeGuard never places the order; the trader
decides.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .calc import Check, behaviour, costs, exchange, risk, verdict_of
from .calc.costs import Charges
from .models import Context, Order

AREAS = ("market", "costs", "risk", "behaviour")
SIZE_FIXABLE = {"risk_per_trade", "daily_loss_limit", "position_size", "margin", "charges"}


@dataclass(frozen=True)
class OrderCheck:
    order: Order
    checks: dict[str, list[Check]]  # by area: market, costs, risk, behaviour
    verdict: str
    action: str  # Cancel, Resize or OK
    resize_to: int | None
    max_quantity: int
    risk: float
    risk_assumption: str | None
    charges: Charges
    reason: str
    numbers: dict[str, float] = field(default_factory=dict)

    def all_checks(self) -> list[Check]:
        return [c for area in AREAS for c in self.checks[area]]

    def flags(self) -> list[str]:
        return [c.name for c in self.all_checks() if c.flagged]


def decide_action(checks: list[Check], order: Order, max_qty: int) -> tuple[str, int | None]:
    flagged = [c for c in checks if c.flagged]
    if not flagged:
        return "OK", None
    hard = [c for c in flagged if c.level == "blocked" and c.name not in SIZE_FIXABLE]
    if hard:
        return "Cancel", None
    if any(c.name in SIZE_FIXABLE for c in flagged) and 1 <= max_qty < order.quantity:
        return "Resize", max_qty
    if any(c.level == "blocked" for c in flagged):
        return "Cancel", None
    return "OK", None


def reason_for(checks: list[Check], action: str, resize_to: int | None, order: Order) -> str:
    flagged = sorted((c for c in checks if c.flagged), key=lambda c: c.level != "blocked")
    if not flagged:
        return "Every check passed against your own rules."
    text = " ".join(c.message for c in flagged[:2])
    if action == "Resize":
        unit = "lot(s)" if order.instrument.segment != "EQ" else "shares"
        text += f" At most {resize_to} {unit} keeps you inside your rules."
    return text


def check_order(order: Order, ctx: Context) -> OrderCheck:
    if order.quantity < 1 or order.price <= 0:
        raise ValueError("Quantity must be at least 1 and the price above zero.")
    money_at_risk, _, assumed = risk.risk_of(order)
    ch = costs.charges(order)
    checks = {
        "market": exchange.check(order, ctx),
        "costs": costs.check(order, money_at_risk, ctx.rules.max_cost_pct_of_risk),
        "risk": risk.check(order, ctx, ch.total),
        "behaviour": behaviour.check(money_at_risk, ctx),
    }
    flat = [c for a in AREAS for c in checks[a]]
    max_qty = risk.max_quantity(order, ctx, ch.total)
    action, resize_to = decide_action(flat, order, max_qty)
    numbers = {
        "risk": money_at_risk,
        "charges": ch.total,
        "value": round(order.value, 2),
        "loss_today": risk.loss_today(ctx),
        "max_quantity": max_qty,
    }
    return OrderCheck(
        order,
        checks,
        verdict_of(flat),
        action,
        resize_to,
        max_qty,
        money_at_risk,
        assumed,
        ch,
        reason_for(flat, action, resize_to, order),
        numbers,
    )
