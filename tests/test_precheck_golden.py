"""The Python engine must give the same numbers and wording as the original browser engine.

tests/golden_precheck.json holds cases recorded from the browser demo's rule engine (site/demo.html) with
made-up trades. Each case sets the same account, rules, clock and order, then compares every check.
"""

import json
from datetime import date, datetime
from pathlib import Path

import pytest

from tradeguard import data, market
from tradeguard.engine import IST
from tradeguard.precheck import Order, Rules, TradeRecord, check

CASES = json.loads((Path(__file__).parent / "golden_precheck.json").read_text(encoding="utf-8"))
MARKET = market.Market(data.load())
RULE_KEYS = {"capital": "capital", "maxDailyLoss": "max_daily_loss", "maxRisk": "max_risk", "maxPos": "max_pos_pct",
             "maxTrades": "max_trades", "cooldown": "cooldown", "maxCostPct": "max_cost_pct",
             "noExpiryOpt": "no_expiry_opt", "needSL": "need_sl", "noMISlate": "no_mis_late"}


def stamp(day: date, minutes: int) -> datetime:
    return datetime(day.year, day.month, day.day, minutes // 60, minutes % 60, tzinfo=IST)


def build(case):
    day = date(2026, 12, case["day"])
    i = case["inst"]
    expiry = day if case["expires_today"] else date(2026, 12, 29)
    inst = market.Instrument(
        id=i["id"], name=i["name"], segment=i["seg"], exchange=i["ex"], lot=i["lot"], ref_price=i["px"],
        band_pct=i["band"], banned=i["ban"], underlying=i["under"], expiry=None if i["seg"] == "EQ" else expiry,
        weekly=case["expires_today"])
    o = case["order"]
    order = Order(inst, o["side"], o["prod"], o["qty"], o["px"], o["sl"], o["ex"])
    rules = Rules(**{RULE_KEYS[k]: v for k, v in case["rules"].items()})
    trades = []
    for t in case["trades"]:
        when = stamp(day, t["t"])
        trades.append(TradeRecord(when, t["nm"], t["seg"], t["prod"], t["side"], t["qty"], t["risk"], t["chg"], t["mar"],
                                  t["pnl"], t["open"], None if t["open"] else when))
    return order, rules, trades, stamp(day, case["clock"])


@pytest.mark.parametrize("n", range(len(CASES)))
def test_matches_browser_engine(n):
    case = CASES[n]
    order, rules, trades, now = build(case)
    got = check(order, rules, trades, now, MARKET)
    want = case["expected"]
    assert got.level == want["lv"]
    # Only deliberate wording change: the product is no longer "this demo account".
    fix = lambda s: s.replace("This demo account is set up", "TradeGuard is set up")  # noqa: E731
    assert [(c.group, c.level, c.name, c.text) for c in got.checks] == [
        (c["g"], c["lv"], c["name"], fix(c["txt"])) for c in want["C"]]
    assert got.safe_qty == want["safe"]
    assert got.risk == pytest.approx(want["risk"])
    assert got.margin_required == pytest.approx(want["mr"])
    assert got.charges.total == pytest.approx(want["chg"])
