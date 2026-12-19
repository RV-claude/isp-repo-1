"""Load the 7 demo scenarios (tradeguard/data/scenarios.json) as orders and contexts."""

from __future__ import annotations

import json
from datetime import datetime, time
from importlib.resources import files

from .models import Context, Order, TodayTrade, instrument


def load() -> list[dict]:
    return json.loads(files("tradeguard").joinpath("data", "scenarios.json").read_text("utf-8"))["scenarios"]


def order_of(s: dict) -> Order:
    o = s["order"]
    return Order(
        instrument(o["instrument"]), o["side"], o["product"], o["quantity"], o["price"], o.get("stop_loss")
    )


def context_of(s: dict) -> Context:
    trades = tuple(
        TodayTrade(**{**t, "at": time.fromisoformat(t["at"]), "flags": tuple(t.get("flags", ()))})
        for t in s["trades_today"]
    )
    return Context(now=datetime.fromisoformat(s["now"]), trades_today=trades)
