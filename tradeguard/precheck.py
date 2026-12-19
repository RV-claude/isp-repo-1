"""The pre-trade check for shares, futures and options. Pure functions: every number the trader sees is made here.

A level is ok, warn or bad. A verdict only warns: nothing in this module blocks, places or changes an order.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from .charges import Charges, round_trip
from .engine import IST
from .market import EQ_PRODUCTS, FNO_PRODUCTS, T2T_SERIES, Instrument, Market

LEVELS = ("ok", "warn", "bad")
SEV = {"ok": 0, "info": 0, "warn": 1, "bad": 2}
MARGIN = {("EQ", "CNC"): 1.0, ("EQ", "MIS"): 0.2, ("FUT", "NRML"): 0.12, ("FUT", "MIS"): 0.12,
          ("OPT", "NRML"): 1.0, ("OPT", "MIS"): 1.0}


# --- Indian-style rupee text ------------------------------------------------------------------------
def _group(whole: int) -> str:
    s = str(whole)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join(([head] if head else []) + parts + [tail])


def inr(n: float) -> str:
    v = math.floor(abs(n) + 0.5)
    return ("−" if n < 0 and v else "") + "₹" + _group(v)


def inr2(n: float) -> str:
    v = math.floor(n * 100 + 0.5) / 100
    whole, frac = fx(abs(v), 2).split(".")
    return ("−" if v < 0 else "") + "₹" + _group(int(whole)) + "." + frac


def fx(x: float, digits: int) -> str:
    """Fixed decimals, rounding a tie up like JavaScript's toFixed (Python's format rounds ties to even)."""
    return str(Decimal(x).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def num(x: float) -> str:
    """A number the way the trader typed it: 1225 not 1225.0, and no rounding."""
    return f"{x:.12g}"


def tstr(t: datetime) -> str:
    t = t.astimezone(IST)
    return f"{t.hour:02d}:{t.minute:02d}"


# --- inputs ------------------------------------------------------------------------------------------
def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


@dataclass(frozen=True)
class Rules:
    capital: float = 500_000
    max_daily_loss: float = 10_000
    max_risk: float = 5_000
    max_pos_pct: float = 20
    max_trades: int = 6
    cooldown: int = 30
    max_cost_pct: float = 15
    no_expiry_opt: bool = True
    need_sl: bool = True
    no_mis_late: bool = True

    def __post_init__(self) -> None:
        for name in ("capital", "max_daily_loss", "max_risk"):
            if not _num(getattr(self, name)) or getattr(self, name) <= 0:
                raise ValueError(f"{name} must be a number above zero.")
        if not _num(self.max_pos_pct) or not 0 < self.max_pos_pct <= 100:
            raise ValueError("max_pos_pct must be above 0 and at most 100.")
        if not _num(self.max_cost_pct) or self.max_cost_pct <= 0:
            raise ValueError("max_cost_pct must be a number above zero.")
        for name in ("max_trades", "cooldown"):
            v = getattr(self, name)
            if not _num(v) or int(v) != v or v < 0 or (name == "max_trades" and v < 1):
                raise ValueError(f"{name} must be a whole number{', at least 1' if name == 'max_trades' else ''}.")
        for name in ("no_expiry_opt", "need_sl", "no_mis_late"):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be true or false.")


@dataclass(frozen=True)
class Order:
    instrument: Instrument
    side: str  # BUY or SELL
    product: str  # CNC, MIS or NRML
    qty: int  # shares for EQ, lots for FUT and OPT
    price: float
    stop_loss: float | None = None
    exchange: str = "NSE"

    def __post_init__(self) -> None:
        if self.side not in ("BUY", "SELL"):
            raise ValueError("Side must be BUY or SELL.")
        if self.product not in ("CNC", "MIS", "NRML"):
            raise ValueError("Product must be CNC, MIS or NRML.")
        if self.exchange not in ("NSE", "BSE"):
            raise ValueError("Exchange must be NSE or BSE.")
        if not _num(self.qty) or int(self.qty) != self.qty or self.qty < 1:
            raise ValueError("Quantity must be a whole number, at least 1.")
        if not _num(self.price) or self.price <= 0:
            raise ValueError("Price must be a number above zero.")
        if self.stop_loss is not None and (not _num(self.stop_loss) or self.stop_loss < 0):
            raise ValueError("The stop-loss must be a number, 0 or more, or left empty.")

    @property
    def units(self) -> int:
        return self.qty * self.instrument.lot

    @property
    def value(self) -> float:
        return self.price * self.qty * self.instrument.lot


@dataclass(frozen=True)
class TradeRecord:
    """One trade the trader says they placed in their own broker app."""
    opened_at: datetime
    name: str
    segment: str
    product: str
    side: str
    qty: int
    risk: float
    charges: float
    margin: float
    pnl: float = 0.0
    open: bool = True
    closed_at: datetime | None = None
    flags: tuple[str, ...] = ()
    overridden: bool = False
    id: int = 0


@dataclass(frozen=True)
class Check:
    group: str  # m exchange and market, c cost, p personal rules
    level: str  # ok, info, warn, bad
    name: str
    text: str
    flag: str | None = None


@dataclass
class Report:
    order: Order
    risk: float
    risk_per_lot: float
    assumed: str | bool
    value: float
    margin_required: float
    margin_free: float
    charges: Charges
    checks: list[Check] = field(default_factory=list)
    level: str = "ok"
    safe_qty: int = 0
    now: datetime | None = None
    loss_today: float = 0.0


def risk_of(o: Order) -> tuple[float, float, str | bool]:
    lot, units = o.instrument.lot, o.units
    if o.stop_loss and o.stop_loss > 0:
        d = o.price - o.stop_loss if o.side == "BUY" else o.stop_loss - o.price
        if d > 0:
            return d * units, d * lot, False
    if o.instrument.segment == "OPT" and o.side == "BUY":
        return o.price * units, o.price * lot, "the full premium is at risk"
    return o.price * units * 0.05, o.price * lot * 0.05, "we assume a 5% move against you"


def margin_required(o: Order, qty: int | None = None) -> float:
    q = o.qty if qty is None else qty
    return o.price * q * o.instrument.lot * MARGIN.get((o.instrument.segment, o.product), 1.0)


def net_today(trades: list[TradeRecord], now: datetime) -> float:
    day = now.astimezone(IST).date()
    return sum(t.pnl - t.charges for t in trades if not t.open and t.opened_at.astimezone(IST).date() == day)


def check(o: Order, rules: Rules, trades: list[TradeRecord], now: datetime, market: Market) -> Report:
    """Run an order against the exchange rules, the costs and the trader's own rules."""
    I, day = o.instrument, now.astimezone(IST).date()
    todays = [t for t in trades if t.opened_at.astimezone(IST).date() == day]
    loss_today = max(0.0, -net_today(trades, now))
    margin_used = sum(t.margin for t in trades if t.open)
    margin_free = rules.capital - margin_used
    risk, per, assumed = risk_of(o)
    ch = round_trip(I.segment, o.product, o.exchange if I.segment == "EQ" else I.exchange, o.price, o.qty, I.lot)
    mr, v = margin_required(o), o.value
    state, _, sdesc = market.session(now)
    clock = now.astimezone(IST)
    mins = clock.hour * 60 + clock.minute
    C: list[Check] = []
    add = lambda g, lv, name, txt, flag=None: C.append(Check(g, lv, name, txt, flag))  # noqa: E731

    # exchange and market rules
    if state == "Open":
        add("m", "ok", "Market hours", f"{tstr(now)} IST: {sdesc}.")
    elif state == "Pre-open":
        add("m", "warn", "Pre-open", sdesc + ".")
    elif state == "Post-close" and I.segment == "EQ":
        add("m", "warn", "Post-close session", f"{tstr(now)} IST. {sdesc}.")
    else:
        add("m", "bad", "Market closed",
            f"{tstr(now)} IST. {sdesc}. The exchange will not accept this order now.", "Market closed")
    if I.segment == "EQ" and o.product == "NRML":
        add("m", "bad", "Product type", "NRML is only for F&O. Use CNC to hold shares or MIS for intraday.", "Wrong product")
    elif I.segment != "EQ" and o.product == "CNC":
        add("m", "bad", "Product type", "CNC is only for shares. Use NRML to carry F&O or MIS for intraday.", "Wrong product")
    else:
        add("m", "ok", "Product type", {
            "CNC": "Delivery: shares settle to your demat on T+1.",
            "MIS": "Intraday: the broker squares it off automatically around 15:20 if you have not.",
            "NRML": "Carry forward until expiry or until you exit."}[o.product])
    if I.series in T2T_SERIES:
        if o.product == "MIS":
            add("m", "bad", "Trade-to-trade series", f"Series {I.series} is in NSE's trade-to-trade segment. Intraday is not "
                "allowed: every trade must be taken as delivery (CNC).", "Trade-to-trade")
        else:
            add("m", "info", "Trade-to-trade series",
                f"Series {I.series}: every trade settles as delivery, with no intraday square-off.")
    if I.segment in ("OPT", "FUT"):
        add("m", "ok", "Lot size", f"{o.qty} lot{'s' if o.qty > 1 else ''} × {I.lot} = {o.units} units "
            f"(current {I.underlying or 'contract'} lot size).")
    if I.segment == "EQ":
        if I.band_pct and I.ref_price:
            lo, hi = I.ref_price * (1 - I.band_pct / 100), I.ref_price * (1 + I.band_pct / 100)
            if not lo <= o.price <= hi:
                add("m", "bad", "Price band", f"₹{num(o.price)} is outside today's {I.band_pct:g}% band (₹{fx(lo, 2)}–₹{fx(hi, 2)}). "
                    "The exchange will reject it.", "Outside price band")
            else:
                add("m", "ok", "Price band", f"Within the {I.band_pct:g}% band around ₹{num(I.ref_price)}.")
        elif I.band_pct is None:
            add("m", "info", "Price band", "NSE sets no fixed price band on this share, so none is checked.")
        else:
            add("m", "info", "Price band", "No reference price on file, so the price band is not checked.")
    if I.banned:
        add("m", "bad", "F&O ban", "This stock is in the F&O ban period (open interest above 95% of the market-wide "
            "limit). New positions are not allowed; you can only reduce existing ones.", "F&O ban")
    if I.segment == "OPT" and o.side == "SELL":
        add("m", "bad", "Option selling", "Selling options needs ₹1 lakh+ margin per lot and has unlimited risk. "
            "TradeGuard is set up for option buying only.", "Option selling")
    if mr > margin_free:
        add("m", "bad", "Margin", f"Needs about {inr(mr)} margin; you have {inr(margin_free)} free. "
            "The broker will reject it.", "Insufficient margin")
    else:
        add("m", "ok", "Margin", f"Needs about {inr(mr)} of your {inr(margin_free)} free margin.")
    if o.product == "MIS" and 900 <= mins < 930 and rules.no_mis_late:
        add("m", "warn", "Late intraday", f"It's {tstr(now)}. Auto square-off is around 15:20, leaving little time "
            "for this trade to work.", "Late intraday")
    if I.segment == "OPT" and I.expires_on(day):
        if rules.no_expiry_opt and o.side == "BUY":
            add("m", "bad", "Expiry day", f"{I.underlying} {'weekly ' if I.weekly else ''}options expire today. Your rule says no buying options on "
                "expiry day: time value falls fastest in the last hours.", "Options on expiry day")
        else:
            add("m", "warn", "Expiry day", f"{I.underlying} {'weekly ' if I.weekly else ''}options expire today.")

    # costs
    cp = ch.total / risk * 100 if risk else 0.0
    brk_dp = f", DP {inr2(ch.dp)}" if ch.dp else ""
    over = cp > rules.max_cost_pct
    add("c", "warn" if over else "info", "Charges",
        f"Round trip about {inr2(ch.total)} (STT {inr2(ch.stt)}, exchange {inr2(ch.exchange)}, stamp {inr2(ch.stamp)}, "
        f"GST {inr2(ch.gst)}, brokerage {inr2(ch.brokerage)}{brk_dp}). Price must move ₹{fx(ch.breakeven_move, 2)} just to "
        f"break even.{f' That is {fx(cp, 0)}% of your money at risk.' if over else ''}", "High charges" if over else None)

    # the trader's own rules
    wrong_side = o.stop_loss and o.stop_loss > 0 and (o.stop_loss >= o.price if o.side == "BUY" else o.stop_loss <= o.price)
    no_sl = not o.stop_loss or o.stop_loss <= 0
    if wrong_side:
        add("p", "warn", "Stop-loss", f"A {o.side} stop-loss belongs {'below' if o.side == 'BUY' else 'above'} the entry "
            f"price (₹{num(o.price)}). ₹{num(o.stop_loss)} is on the wrong side, so {assumed}.", "Stop-loss on wrong side")
    elif rules.need_sl:
        if no_sl:
            add("p", "warn", "Stop-loss", f"No stop-loss set, so {assumed}.", "No stop-loss")
        else:
            add("p", "ok", "Stop-loss", f"Set at ₹{num(o.stop_loss)}.")
    if risk > rules.max_risk * 2:
        add("p", "bad", "Risk per trade", f"{inr(risk)} at risk, more than double your {inr(rules.max_risk)} limit.",
            "Risk above limit")
    elif risk > rules.max_risk:
        add("p", "warn", "Risk per trade", f"{inr(risk)} at risk, above your {inr(rules.max_risk)} limit.", "Risk above limit")
    else:
        add("p", "ok", "Risk per trade", f"{inr(risk)} at risk, within your {inr(rules.max_risk)} limit.")
    room = rules.max_daily_loss - loss_today
    worst = loss_today + risk + ch.total
    if risk + ch.total > room:
        add("p", "bad", "Daily loss limit", f"You are down {inr(loss_today)} today after charges. If this stop is hit, the "
            f"day's loss becomes {inr(worst)}, past your {inr(rules.max_daily_loss)} limit.", "Breaks daily loss limit")
    else:
        add("p", "ok", "Daily loss limit", f"Worst case today: {inr(worst)} of {inr(rules.max_daily_loss)}.")
    pct = v / rules.capital * 100
    if pct > rules.max_pos_pct:
        add("p", "warn", "Position size", f"{inr(v)} exposure is {fx(pct, 0)}% of capital; your limit is "
            f"{rules.max_pos_pct:g}%.", "Oversized position")
    else:
        add("p", "ok", "Position size", f"{fx(pct, 1)}% of capital.")
    if len(todays) >= rules.max_trades:
        add("p", "warn", "Overtrading", f"This would be trade {len(todays) + 1} today; your limit is {rules.max_trades}.",
            "Overtrading")
    else:
        add("p", "ok", "Trades today", f"Trade {len(todays) + 1} of {rules.max_trades}.")
    closed = [t for t in todays if not t.open]
    if closed:
        last = closed[-1]
        when = last.closed_at or last.opened_at
        gap = (now - when).total_seconds() / 60
        if last.pnl < 0 and 0 <= gap < rules.cooldown:
            avg = sum(t.risk for t in closed) / len(closed)
            m = int(gap)
            if risk >= avg * 1.3:
                add("p", "bad", "Revenge-trade pattern", f"Your last trade lost {inr(-last.pnl)} {m} min ago, and this one "
                    f"risks {inr(risk)}, {fx(risk / avg, 1)}× your usual size. Bigger bets right after a loss are how a bad "
                    "day becomes a very bad one.", "Revenge trade")
            else:
                add("p", "warn", "Cool-down", f"Your last trade lost {inr(-last.pnl)} {m} min ago. Your cool-down is "
                    f"{rules.cooldown} minutes.", "Inside cool-down")

    level = "bad" if any(c.level == "bad" for c in C) else "warn" if any(c.level == "warn" for c in C) else "ok"
    cap = min(rules.max_risk, max(0.0, room - ch.total))
    one = margin_required(o, 1) or 1
    safe = max(0, min(math.floor(cap / per), math.floor(margin_free / one))) if per > 0 else 0
    return Report(o, risk, per, assumed, v, mr, margin_free, ch, C, level, safe, now, loss_today)


def record_for(report: Report, now: datetime, overridden: bool | None = None) -> TradeRecord:
    """The journal entry for an order the trader says they placed, with every rule it broke flagged."""
    o = report.order
    flags = tuple(c.flag for c in report.checks if c.level in ("warn", "bad") and c.flag)
    return TradeRecord(
        opened_at=now, name=o.instrument.name.split(" (")[0], segment=o.instrument.segment, product=o.product,
        side=o.side, qty=o.qty, risk=round(report.risk), charges=round(report.charges.total),
        margin=round(report.margin_required), flags=flags,
        overridden=report.level != "ok" if overridden is None else overridden)


__all__ = ["Rules", "Order", "TradeRecord", "Check", "Report", "check", "inr", "inr2", "record_for", "replace",
           "EQ_PRODUCTS", "FNO_PRODUCTS"]
