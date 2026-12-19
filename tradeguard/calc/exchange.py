"""Exchange-rule calculator (#11).

Market hours, product type, lot size, price band, F&O ban, margin and the expiry-day flag.
"""

from __future__ import annotations

from datetime import date, datetime, time

from ..models import Context, Order, market_rules
from . import Check, inr


def _hm(text: str) -> time:
    return time.fromisoformat(text)


def session(now: datetime) -> tuple[str, str]:
    """(status, explanation) for the market now. Status: Open, Pre-open, Post-close or Closed."""
    rules = market_rules()
    holiday = rules["holidays"].get(now.date().isoformat())
    if holiday:
        return "Closed", f"Exchange holiday ({holiday}). NSE and BSE are shut all day"
    if now.isoweekday() not in rules["trading_days"]:
        return "Closed", "Weekend: NSE and BSE are closed"
    s, t = rules["sessions"], now.time()
    if t < _hm(s["pre_open"]["start"]):
        return "Closed", "Pre-open starts 09:00"
    if t < _hm(s["normal"]["start"]):
        return "Pre-open", "Pre-open session 09:00–09:15: only limit orders, matched at 09:08"
    if t < _hm(s["normal"]["end"]):
        return "Open", "Normal market 09:15–15:30"
    if t < _hm(s["post_close"]["end"]):
        return (
            "Post-close",
            "Normal market closed at 15:30. Cash market only, at the closing price, until 16:00",
        )
    return "Closed", "Market closed for the day"


def is_expiry_day(order: Order, today: date) -> bool:
    return order.instrument.segment != "EQ" and order.instrument.expiry == today


def margin_required(order: Order) -> float:
    fraction = market_rules()["margin_fraction"][order.instrument.segment].get(order.product)
    return order.value * (1.0 if fraction is None else fraction)


def price_band(order: Order) -> tuple[float, float] | None:
    inst = order.instrument
    if inst.segment != "EQ" or inst.band_pct is None or inst.price is None:
        return None
    return round(inst.price * (1 - inst.band_pct / 100), 2), round(inst.price * (1 + inst.band_pct / 100), 2)


def check(order: Order, ctx: Context) -> list[Check]:
    inst, rules, now = order.instrument, ctx.rules, ctx.now
    out: list[Check] = []
    clock = now.strftime("%H:%M")

    status, why = session(now)
    if status == "Open":
        out.append(Check("market_hours", "ok", f"{clock} IST: {why}."))
    elif status == "Pre-open":
        out.append(Check("market_hours", "warning", f"{clock} IST. {why}."))
    elif status == "Post-close" and inst.segment == "EQ":
        out.append(Check("market_hours", "warning", f"{clock} IST. {why}."))
    else:
        out.append(
            Check(
                "market_hours", "blocked", f"{clock} IST. {why}. The exchange will not accept this order now."
            )
        )

    allowed = market_rules()["products"][order.product]["segments"]
    if inst.segment not in allowed:
        fix = (
            "Use CNC to hold shares or MIS for intraday."
            if inst.segment == "EQ"
            else ("Use NRML to carry F&O or MIS for intraday.")
        )
        out.append(
            Check("product_type", "blocked", f"{order.product} is not allowed for {inst.segment}. {fix}")
        )
    else:
        out.append(Check("product_type", "ok", market_rules()["products"][order.product]["meaning"]))

    if inst.segment != "EQ":
        out.append(
            Check(
                "lot_size",
                "ok",
                f"{order.quantity} lot(s) × {inst.lot} = {order.units} units.",
                {"lot": inst.lot, "units": order.units},
            )
        )

    band = price_band(order)
    if band:
        lo, hi = band
        if not lo <= order.price <= hi:
            out.append(
                Check(
                    "price_band",
                    "blocked",
                    f"₹{order.price} is outside today's {inst.band_pct:g}% band (₹{lo:.2f}–₹{hi:.2f}). "
                    "The exchange will reject it.",
                    {"band_low": lo, "band_high": hi},
                )
            )
        else:
            out.append(
                Check(
                    "price_band",
                    "ok",
                    f"Within the {inst.band_pct:g}% band (₹{lo:.2f}–₹{hi:.2f}).",
                    {"band_low": lo, "band_high": hi},
                )
            )

    if inst.segment != "EQ" and (inst.underlying or inst.id) in market_rules()["fno_ban"]:
        out.append(
            Check(
                "fno_ban",
                "blocked",
                "This stock is in the F&O ban period: new positions are not allowed, only reducing "
                "existing ones.",
            )
        )

    if inst.segment == "OPT" and order.side == "SELL":
        out.append(
            Check(
                "option_selling",
                "blocked",
                "Selling options needs large margin and has unlimited risk. TradeGuard v1 checks option "
                "buying only.",
            )
        )

    need, free = margin_required(order), ctx.account.free_margin
    numbers = {"margin_required": round(need, 2), "free_margin": round(free, 2)}
    if need > free:
        out.append(
            Check(
                "margin",
                "blocked",
                f"Needs about {inr(need)} margin; you have {inr(free)} free. The broker will reject it.",
                numbers,
            )
        )
    else:
        out.append(
            Check("margin", "ok", f"Needs about {inr(need)} of your {inr(free)} free margin.", numbers)
        )

    if order.product == "MIS" and rules.no_mis_after_1500 and time(15, 0) <= now.time() < time(15, 30):
        out.append(
            Check(
                "late_intraday",
                "warning",
                f"It's {clock}. Your rule is no new intraday trades after 15:00; auto square-off is "
                "around 15:20.",
            )
        )

    if is_expiry_day(order, now.date()) and inst.segment == "OPT":
        if rules.no_options_on_expiry_day and order.side == "BUY":
            out.append(
                Check(
                    "expiry_day",
                    "blocked",
                    f"{inst.underlying} options expire today. Your rule says no buying options on expiry "
                    "day: time value falls fastest in the last hours.",
                )
            )
        else:
            out.append(Check("expiry_day", "warning", f"{inst.underlying} options expire today."))
    return out
