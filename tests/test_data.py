"""The data files for order checks load and agree with each other (#6-#10)."""

import json
import subprocess
from datetime import datetime, time
from importlib.resources import files
from pathlib import Path

import pytest

from tradeguard.models import (
    Context,
    Order,
    TodayTrade,
    TraderRules,
    charge_rates,
    instrument,
    market_rules,
)

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = json.loads(files("tradeguard").joinpath("data", "scenarios.json").read_text("utf-8"))["scenarios"]


def test_every_sample_instrument_loads_with_a_current_lot_size():
    rules = market_rules()
    for d in rules["instruments"]:
        inst = instrument(d["id"])
        if inst.underlying in rules["lot_sizes"]:
            assert inst.lot == rules["lot_sizes"][inst.underlying], inst.id
        if inst.segment == "EQ":
            assert inst.lot == 1 and inst.band_pct in rules["price_bands_pct"]


def test_2026_stt_rates():
    stt = charge_rates()["stt"]
    assert stt["FUT"]["sell"] == 0.0005
    assert stt["OPT"]["sell"] == 0.0015


def test_weekly_expiry_days():
    expiry = market_rules()["expiry"]
    assert expiry["NIFTY"]["weekly_weekday"] == 2  # Tuesday
    assert expiry["SENSEX"]["weekly_weekday"] == 4  # Thursday


def test_there_are_seven_scenarios_covering_every_verdict():
    assert len(SCENARIOS) == 7
    assert {s["expected"]["verdict"] for s in SCENARIOS} == {"Clear", "Warning", "Blocked"}


@pytest.mark.parametrize("s", SCENARIOS, ids=[s["name"] for s in SCENARIOS])
def test_scenarios_build_valid_orders_and_contexts(s):
    o = s["order"]
    order = Order(
        instrument(o["instrument"]), o["side"], o["product"], o["quantity"], o["price"], o.get("stop_loss")
    )
    trades = tuple(
        TodayTrade(**{**t, "at": time.fromisoformat(t["at"]), "flags": tuple(t.get("flags", ()))})
        for t in s["trades_today"]
    )
    ctx = Context(now=datetime.fromisoformat(s["now"]), trades_today=trades)
    assert order.units > 0 and ctx.account.free_margin <= ctx.rules.capital


def test_rules_refuse_nonsense():
    with pytest.raises(ValueError):
        TraderRules(max_trades_per_day=0)
    with pytest.raises(ValueError):
        TraderRules(capital=-1)


def test_env_is_ignored_and_the_example_is_not():
    ignored = subprocess.run(["git", "check-ignore", ".env"], cwd=ROOT, capture_output=True)
    example = subprocess.run(["git", "check-ignore", ".env.example"], cwd=ROOT, capture_output=True)
    assert ignored.returncode == 0 and example.returncode == 1
