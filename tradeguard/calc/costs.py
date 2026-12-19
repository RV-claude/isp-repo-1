"""Cost calculator (#12): full round-trip charges and the price move needed to break even."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from ..models import Order, charge_rates
from . import Check, inr


@dataclass(frozen=True)
class Charges:
    brokerage: float
    stt: float
    exchange: float
    sebi: float
    stamp: float
    gst: float
    dp: float
    total: float
    breakeven_move: float  # rupees per unit the price must move just to cover charges

    def as_dict(self) -> dict[str, float]:
        return {k: round(v, 2) for k, v in asdict(self).items()}


def _key(order: Order) -> str:
    seg = order.instrument.segment
    return f"EQ_{'CNC' if order.product == 'CNC' else 'MIS'}" if seg == "EQ" else seg


def charges(order: Order) -> Charges:
    """Round-trip charges if the trader exits at the entry price (a buy and a sell of the same value)."""
    r, key, v = charge_rates(), _key(order), order.value
    b = r["brokerage"][key]
    brokerage = 2 * (min(b["per_order"], v * b["pct"]) if b["type"] == "min_of" else b["per_order"])
    stt = v * (r["stt"][key]["buy"] + r["stt"][key]["sell"])
    exchange = 2 * v * r["exchange_txn"][order.instrument.segment][order.instrument.exchange]
    sebi = 2 * v * r["sebi_fee"]
    stamp = v * r["stamp_duty_buy"][key]
    gst = r["gst"] * (brokerage + exchange + sebi)
    dp = r["dp_charge_per_sell"].get(key, 0.0)
    total = brokerage + stt + exchange + sebi + stamp + gst + dp
    return Charges(
        brokerage, stt, exchange, sebi, stamp, gst, dp, round(total, 2), round(total / order.units, 4)
    )


def check(order: Order, risk: float, max_cost_pct_of_risk: float) -> list[Check]:
    c = charges(order)
    pct = c.total / risk * 100 if risk > 0 else 0.0
    parts = (
        f"Round trip about {inr(c.total, paise=True)} (STT {inr(c.stt, True)}, "
        f"exchange {inr(c.exchange, True)}, "
        f"stamp {inr(c.stamp, True)}, GST {inr(c.gst, True)}, brokerage {inr(c.brokerage, True)}"
        + (f", DP {inr(c.dp, True)}" if c.dp else "")
        + f"). The price must move ₹{c.breakeven_move:.2f} just to break even."
    )
    numbers = {**c.as_dict(), "cost_pct_of_risk": round(pct, 1)}
    if pct > max_cost_pct_of_risk:
        return [
            Check(
                "charges",
                "warning",
                f"{parts} That is {pct:.0f}% of the money at risk; your limit is {max_cost_pct_of_risk:g}%.",
                numbers,
            )
        ]
    return [Check("charges", "info", parts, numbers)]
