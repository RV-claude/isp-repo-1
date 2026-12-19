"""Unit tests for the calculators (#11-#14), and the 7 scenarios end to end (#15)."""

from dataclasses import replace
from datetime import datetime, time

import pytest

from tradeguard import scenarios
from tradeguard.calc import behaviour, costs, exchange, inr, risk, verdict_of
from tradeguard.models import IST, Context, Order, TodayTrade, TraderRules, instrument
from tradeguard.order_check import check_order

WED_11 = datetime(2026, 12, 16, 11, 0, tzinfo=IST)
SCENARIOS = scenarios.load()


def order(inst="RELIANCE", side="BUY", product="CNC", qty=10, price=1548.0, sl=1520.0):
    return Order(instrument(inst), side, product, qty, price, sl)


def levels(checks):
    return {c.name: c.level for c in checks}


# --- The 7 scenarios -------------------------------------------------------------------------------------


@pytest.mark.parametrize("s", SCENARIOS, ids=[s["name"] for s in SCENARIOS])
def test_scenario(s):
    result = check_order(scenarios.order_of(s), scenarios.context_of(s))
    e = s["expected"]
    assert result.verdict == e["verdict"]
    assert result.risk == e["risk"]
    assert result.charges.total == e["charges"]
    assert result.flags() == e["flags"]
    assert result.action == e["action"]
    if "loss_today" in e:
        assert result.numbers["loss_today"] == e["loss_today"]


# --- Exchange rules (#11) --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("when", "status"),
    [
        (datetime(2026, 12, 16, 8, 59), "Closed"),
        (datetime(2026, 12, 16, 9, 5), "Pre-open"),
        (datetime(2026, 12, 16, 9, 15), "Open"),
        (datetime(2026, 12, 16, 15, 29), "Open"),
        (datetime(2026, 12, 16, 15, 45), "Post-close"),
        (datetime(2026, 12, 16, 16, 0), "Closed"),
        (datetime(2026, 12, 19, 11, 0), "Closed"),  # Saturday
        (datetime(2026, 12, 25, 11, 0), "Closed"),  # Christmas
    ],
)
def test_market_sessions(when, status):
    assert exchange.session(when.replace(tzinfo=IST))[0] == status


def test_futures_are_closed_in_the_post_close_session_but_shares_only_warn():
    ctx = Context(now=datetime(2026, 12, 16, 15, 45, tzinfo=IST))
    assert levels(exchange.check(order(), ctx))["market_hours"] == "warning"
    fut = order("NIFTYFUT", product="NRML", qty=1, price=25770, sl=25700)
    assert levels(exchange.check(fut, ctx))["market_hours"] == "blocked"


def test_product_type_must_fit_the_segment():
    ctx = Context(now=WED_11)
    assert levels(exchange.check(order(product="NRML"), ctx))["product_type"] == "blocked"
    fut = order("NIFTYFUT", product="CNC", qty=1, price=25770, sl=25700)
    assert levels(exchange.check(fut, ctx))["product_type"] == "blocked"


def test_lot_size_turns_lots_into_units():
    o = order("NIFTYFUT", product="NRML", qty=2, price=25770, sl=25700)
    assert o.units == 130
    lot = next(c for c in exchange.check(o, Context(now=WED_11)) if c.name == "lot_size")
    assert lot.numbers == {"lot": 65, "units": 130}


def test_price_band_edges():
    assert exchange.price_band(order(price=1548)) == (1393.2, 1702.8)
    ctx = Context(now=WED_11)
    assert levels(exchange.check(order(price=1702.8, sl=1690), ctx))["price_band"] == "ok"
    assert levels(exchange.check(order(price=1702.9, sl=1690), ctx))["price_band"] == "blocked"


def test_margin_needed_against_free_margin():
    ctx = Context(now=WED_11, trades_today=(TodayTrade(time(10, 0), "X", 100, margin=490_000),))
    assert ctx.account.free_margin == 10_000
    assert levels(exchange.check(order(qty=10), ctx))["margin"] == "blocked"  # ₹15,480 needed
    assert exchange.margin_required(order(product="MIS", qty=10)) == pytest.approx(3096)


def test_option_selling_is_not_supported():
    o = order("NIFTY25800CE", side="SELL", product="NRML", qty=1, price=60, sl=80)
    assert levels(exchange.check(o, Context(now=WED_11)))["option_selling"] == "blocked"


def test_late_intraday_after_three():
    ctx = Context(now=datetime(2026, 12, 16, 15, 5, tzinfo=IST))
    assert levels(exchange.check(order(product="MIS"), ctx))["late_intraday"] == "warning"
    assert "late_intraday" not in levels(exchange.check(order(product="CNC"), ctx))


def test_expiry_day_flag_only_on_the_contracts_own_expiry():
    o = order("NIFTY25700CE", product="NRML", qty=1, price=45, sl=30)
    tue = Context(now=datetime(2026, 12, 15, 11, 0, tzinfo=IST))
    assert levels(exchange.check(o, tue))["expiry_day"] == "blocked"
    relaxed = Context(now=tue.now, rules=TraderRules(no_options_on_expiry_day=False))
    assert levels(exchange.check(o, relaxed))["expiry_day"] == "warning"
    assert "expiry_day" not in levels(exchange.check(order("NIFTY25800CE", "BUY", "NRML", 1, 60, 40), tue))


# --- Costs (#12) -----------------------------------------------------------------------------------------


def test_option_charges_by_hand():
    c = costs.charges(order("NIFTY25800CE", product="NRML", qty=1, price=60, sl=None))  # ₹3,900 premium
    assert c.brokerage == 40
    assert c.stt == pytest.approx(5.85)  # 0.15% of the sell premium
    assert c.stamp == pytest.approx(0.117)
    assert c.total == 56.45
    assert c.breakeven_move == pytest.approx(56.45 / 65, abs=1e-4)


def test_futures_charges_use_the_0_05_percent_stt():
    c = costs.charges(order("NIFTYFUT", product="NRML", qty=1, price=25770, sl=25700))
    assert c.stt == pytest.approx(25770 * 65 * 0.0005)
    assert c.brokerage == 40  # ₹20 cap per order, both sides


def test_charges_warn_when_they_eat_too_much_of_the_risk():
    o = order(qty=1, price=1548, sl=1545)  # ₹3 of risk
    assert costs.check(o, 3, 15)[0].level == "warning"
    assert costs.check(o, 3000, 15)[0].level == "info"


# --- Risk (#13) ------------------------------------------------------------------------------------------


def test_risk_from_stop_loss_premium_or_assumed_move():
    assert risk.risk_of(order(qty=10, price=100, sl=90))[0] == 100
    assert risk.risk_of(order("NIFTY25800CE", product="NRML", qty=1, price=60, sl=None))[:2] == (3900, 3900)
    r, _, why = risk.risk_of(order(qty=10, price=100, sl=None))
    assert r == 50 and "5%" in why
    assert risk.risk_of(order(side="SELL", qty=10, price=100, sl=110))[0] == 100


def test_stop_loss_on_the_wrong_side_warns():
    ctx = Context(now=WED_11)
    assert levels(risk.check(order(price=100, sl=105), ctx, 0))["stop_loss"] == "warning"


def test_risk_per_trade_levels():
    ctx = Context(now=WED_11)
    assert levels(risk.check(order(qty=100, price=100, sl=50), ctx, 0))["risk_per_trade"] == "ok"  # 5,000
    assert levels(risk.check(order(qty=101, price=100, sl=50), ctx, 0))["risk_per_trade"] == "warning"
    assert levels(risk.check(order(qty=201, price=100, sl=50), ctx, 0))["risk_per_trade"] == "blocked"


def test_worst_case_daily_loss_counts_charges():
    trades = (TodayTrade(time(10, 0), "X", 1000, charges=100, pnl=-8000),)
    ctx = Context(now=WED_11, trades_today=trades)
    assert risk.loss_today(ctx) == 8100
    assert levels(risk.check(order(qty=10, price=100, sl=10), ctx, 50))["daily_loss_limit"] == "ok"  # 9,050
    assert (
        levels(risk.check(order(qty=25, price=100, sl=10), ctx, 50))["daily_loss_limit"] == "blocked"
    )  # 10,400


def test_largest_size_the_rules_allow():
    o = order("NIFTY25800CE", product="NRML", qty=3, price=60, sl=40)  # ₹1,300 a lot
    assert risk.max_quantity(o, Context(now=WED_11), 0) == 3  # ₹5,000 / ₹1,300
    down = Context(now=WED_11, trades_today=(TodayTrade(time(10, 0), "X", 1, pnl=-7500),))
    assert risk.max_quantity(o, down, 0) == 1  # only ₹2,500 of the day left


def test_position_size_against_capital():
    ctx = Context(now=WED_11)
    assert levels(risk.check(order(qty=70, price=1548, sl=1547), ctx, 0))["position_size"] == "warning"


# --- Behaviour (#14) -------------------------------------------------------------------------------------


def losing_morning(*extra):
    return (
        TodayTrade(time(10, 0), "A", 2000, pnl=500),
        TodayTrade(time(10, 45), "B", 2000, pnl=-1500),
        *extra,
    )


def test_inside_the_cooldown_after_a_loss():
    ctx = Context(now=WED_11, trades_today=losing_morning())
    assert levels(behaviour.check(2000, ctx)) == {"overtrading": "ok", "cooldown": "warning"}


def test_a_bigger_bet_right_after_a_loss_is_a_revenge_trade():
    ctx = Context(now=WED_11, trades_today=losing_morning())
    assert levels(behaviour.check(2600, ctx))["revenge_trade"] == "blocked"  # 1.3× the usual ₹2,000


def test_no_cooldown_once_it_has_passed_or_after_a_win():
    later = Context(now=datetime(2026, 12, 16, 11, 15, tzinfo=IST), trades_today=losing_morning())
    assert set(levels(behaviour.check(5000, later))) == {"overtrading"}
    win = Context(now=WED_11, trades_today=(TodayTrade(time(10, 50), "A", 2000, pnl=800),))
    assert set(levels(behaviour.check(5000, win))) == {"overtrading"}


def test_overtrading():
    six = tuple(TodayTrade(time(9, 30 + i), "A", 100, pnl=10) for i in range(6))
    assert levels(behaviour.check(100, Context(now=WED_11, trades_today=six)))["overtrading"] == "warning"


# --- Helpers ---------------------------------------------------------------------------------------------


def test_verdict_is_the_worst_level_and_rupees_are_indian_style():
    from tradeguard.calc import Check

    assert verdict_of([Check("a", "ok", ""), Check("b", "info", "")]) == "Clear"
    assert verdict_of([Check("a", "warning", ""), Check("b", "blocked", "")]) == "Blocked"
    assert inr(148000) == "₹1,48,000" and inr(-7623) == "−₹7,623" and inr(34.649, paise=True) == "₹34.65"


def test_resize_is_offered_when_only_size_breaks_a_rule():
    o = order("NIFTY25800CE", product="NRML", qty=6, price=60, sl=40)  # ₹7,800 risk
    result = check_order(o, Context(now=WED_11))
    assert result.verdict == "Warning" and result.action == "Resize" and result.resize_to == 3
    assert "At most 3 lot(s)" in result.reason


def test_bad_quantities_are_refused():
    with pytest.raises(ValueError):
        check_order(replace(order(), quantity=0), Context(now=WED_11))
