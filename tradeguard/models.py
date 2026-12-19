"""The data an order check works on (#6): the order, the account, the trader's rules and today's trades.

All money is in rupees. Times are India time (IST). See docs/data-schema.md for every field.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from functools import cache
from importlib.resources import files
from typing import Literal

IST = timezone(timedelta(hours=5, minutes=30), "IST")
Segment = Literal["EQ", "FUT", "OPT"]
Side = Literal["BUY", "SELL"]
Product = Literal["CNC", "MIS", "NRML"]


@cache
def _load(name: str) -> dict:
    return json.loads(files("tradeguard").joinpath("data", name).read_text("utf-8"))


def market_rules() -> dict:
    """Exchange rules and sample instruments (tradeguard/data/instruments.json)."""
    return _load("instruments.json")


def charge_rates() -> dict:
    """Charge rates (tradeguard/data/charges.json)."""
    return _load("charges.json")


@dataclass(frozen=True)
class Instrument:
    id: str
    name: str
    segment: Segment
    exchange: Literal["NSE", "BSE"]
    lot: int = 1
    price: float | None = None  # reference price (previous close or sample); None = unknown
    band_pct: float | None = None  # cash-market price band
    underlying: str | None = None
    expiry: date | None = None

    @classmethod
    def from_dict(cls, d: dict) -> Instrument:
        d = dict(d)
        if d.get("expiry"):
            d["expiry"] = date.fromisoformat(d["expiry"])
        return cls(**d)


def instrument(instrument_id: str) -> Instrument:
    """Look up a sample instrument by id."""
    for d in market_rules()["instruments"]:
        if d["id"] == instrument_id:
            return Instrument.from_dict(d)
    raise ValueError(f"Unknown instrument {instrument_id!r}.")


@dataclass(frozen=True)
class Order:
    """A planned order. quantity is shares for EQ and lots for F&O."""

    instrument: Instrument
    side: Side
    product: Product
    quantity: int
    price: float
    stop_loss: float | None = None

    @property
    def units(self) -> int:
        return self.quantity * self.instrument.lot

    @property
    def value(self) -> float:
        return self.price * self.units


@dataclass(frozen=True)
class TraderRules:
    """The trader's own rules. TradeGuard checks against these; it never loosens them."""

    capital: float = 500_000
    max_daily_loss: float = 10_000
    max_risk_per_trade: float = 5_000
    max_position_pct: float = 20
    max_trades_per_day: int = 6
    cooldown_minutes: int = 30
    max_cost_pct_of_risk: float = 15
    no_options_on_expiry_day: bool = True
    require_stop_loss: bool = True
    no_mis_after_1500: bool = True

    def __post_init__(self) -> None:
        for name in (
            "capital",
            "max_daily_loss",
            "max_risk_per_trade",
            "max_position_pct",
            "max_cost_pct_of_risk",
        ):
            if not isinstance(getattr(self, name), (int, float)) or getattr(self, name) <= 0:
                raise ValueError(f"{name} must be a number above zero.")
        if self.max_position_pct > 100:
            raise ValueError("max_position_pct can be at most 100.")
        if not isinstance(self.max_trades_per_day, int) or self.max_trades_per_day < 1:
            raise ValueError("max_trades_per_day must be a whole number, at least 1.")
        if not isinstance(self.cooldown_minutes, int) or self.cooldown_minutes < 0:
            raise ValueError("cooldown_minutes must be a whole number of minutes, 0 or more.")


@dataclass(frozen=True)
class TodayTrade:
    """A trade taken earlier today. pnl is None while it is still open."""

    at: time
    instrument_id: str
    risk: float
    charges: float = 0
    pnl: float | None = None
    margin: float = 0
    flags: tuple[str, ...] = ()
    overridden: bool = False

    @property
    def is_open(self) -> bool:
        return self.pnl is None


@dataclass(frozen=True)
class AccountState:
    capital: float
    margin_used: float = 0  # by open positions

    @property
    def free_margin(self) -> float:
        return self.capital - self.margin_used


@dataclass(frozen=True)
class Context:
    """Everything an order is checked against, at one moment."""

    now: datetime
    rules: TraderRules = field(default_factory=TraderRules)
    trades_today: tuple[TodayTrade, ...] = ()
    account: AccountState | None = None

    def __post_init__(self) -> None:
        if self.now.tzinfo is None:
            object.__setattr__(self, "now", self.now.replace(tzinfo=IST))
        if self.account is None:
            used = sum(t.margin for t in self.trades_today if t.is_open)
            object.__setattr__(self, "account", AccountState(self.rules.capital, used))
