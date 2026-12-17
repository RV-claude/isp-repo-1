"""Seam 1: the trade check. Expected numbers are worked out by hand."""

from datetime import UTC, datetime

import pytest

from tradeguard.engine import IST, ClosedTrade, Level, PlannedTrade, RuleSet, check_trade

NOW = datetime(2026, 12, 15, 11, 0, tzinfo=IST)
RULES = RuleSet(capital=100_000)  # 2% per trade = ₹2,000


def option_buy(entry, qty, stop_loss=None):
    return PlannedTrade(
        instrument="NIFTY 24000 CE", kind="option", side="buy", entry=entry, quantity=qty, stop_loss=stop_loss
    )


def test_option_buy_with_stop_loss_inside_the_limit_is_ok():
    verdict = check_trade(RULES, option_buy(120, 75, stop_loss=100), [], NOW)
    assert verdict.level is Level.OK
    assert verdict.risk == 1500  # (120 - 100) x 75
    assert verdict.risk_pct == 1.5
    assert verdict.max_loss == 9000  # whole premium: 120 x 75


def test_option_buy_risking_more_than_the_limit_breaks_a_rule():
    verdict = check_trade(RULES, option_buy(120, 75, stop_loss=90), [], NOW)
    assert verdict.level is Level.BREAKS_A_RULE
    assert verdict.risk == 2250  # (120 - 90) x 75 = 2.25% of capital
    broken = [r for r in verdict.results if r.level is Level.BREAKS_A_RULE]
    assert [r.rule for r in broken] == ["max_risk_per_trade"]


def test_risk_exactly_at_the_limit_is_ok():
    verdict = check_trade(RULES, option_buy(100, 100, stop_loss=80), [], NOW)
    assert verdict.risk == 2000
    assert verdict.level is Level.OK


def test_option_buy_without_stop_loss_risks_the_whole_premium_and_warns():
    verdict = check_trade(RULES, option_buy(20, 75), [], NOW)
    assert verdict.risk == 1500  # 20 x 75, all of it can go
    assert verdict.max_loss == 1500
    assert verdict.level is Level.WARNING
    assert "option_stop_loss" in [r.rule for r in verdict.results if r.level is Level.WARNING]


def test_every_result_names_its_rule_and_explains_with_numbers():
    verdict = check_trade(RULES, option_buy(120, 75, stop_loss=90), [], NOW)
    risk = next(r for r in verdict.results if r.rule == "max_risk_per_trade")
    assert "2,250" in risk.message and "2,000" in risk.message


def test_option_selling_is_not_supported_in_v1():
    trade = PlannedTrade(
        instrument="NIFTY 24000 PE", kind="option", side="sell", entry=100, quantity=75, stop_loss=150
    )
    with pytest.raises(ValueError, match="Option selling"):
        check_trade(RULES, trade, [], NOW)


def future(side, entry, qty, stop_loss=None):
    return PlannedTrade(
        instrument="NIFTY DEC FUT", kind="future", side=side, entry=entry, quantity=qty, stop_loss=stop_loss
    )


def test_futures_buy_risk_comes_from_the_stop_loss():
    verdict = check_trade(RULES, future("buy", 24000, 75, stop_loss=23980), [], NOW)
    assert verdict.risk == 1500  # (24000 - 23980) x 75
    assert verdict.max_loss == 1500
    assert verdict.level is Level.OK


def test_futures_sell_risk_comes_from_a_stop_loss_above_entry():
    verdict = check_trade(RULES, future("sell", 24000, 75, stop_loss=24030), [], NOW)
    assert verdict.risk == 2250  # (24030 - 24000) x 75 = 2.25%
    assert verdict.level is Level.BREAKS_A_RULE


def test_futures_without_stop_loss_breaks_a_rule_and_the_loss_has_no_limit():
    verdict = check_trade(RULES, future("buy", 24000, 75), [], NOW)
    assert verdict.level is Level.BREAKS_A_RULE
    assert verdict.max_loss is None
    assert verdict.risk is None
    assert "futures_stop_loss" in [r.rule for r in verdict.results if r.level is Level.BREAKS_A_RULE]


@pytest.mark.parametrize(
    "trade",
    [
        option_buy(120, 75, stop_loss=130),
        future("buy", 24000, 75, stop_loss=24010),
        future("sell", 24000, 75, stop_loss=23990),
        future("buy", 24000, 75, stop_loss=24000),
    ],
)
def test_a_stop_loss_on_the_wrong_side_of_entry_is_refused(trade):
    with pytest.raises(ValueError, match="stop-loss"):
        check_trade(RULES, trade, [], NOW)


def closed(hour, minute, pnl, day=15):
    return ClosedTrade(closed_at=datetime(2026, 12, day, hour, minute, tzinfo=IST), pnl=pnl)


SMALL_OK_TRADE = option_buy(120, 75, stop_loss=100)  # risk ₹1,500, passes on its own


def rule_level(verdict, rule):
    return next(r.level for r in verdict.results if r.rule == rule)


def test_reaching_the_daily_trade_limit_breaks_a_rule():
    today = [closed(9, 30, 500), closed(9, 50, 800), closed(10, 10, 300)]
    verdict = check_trade(RULES, SMALL_OK_TRADE, today, NOW)
    assert rule_level(verdict, "max_trades_per_day") is Level.BREAKS_A_RULE
    assert verdict.level is Level.BREAKS_A_RULE


def test_trades_from_yesterday_do_not_count():
    trades = [closed(14, 0, 100, day=14), closed(15, 0, 100, day=14), closed(10, 0, 100)]
    verdict = check_trade(RULES, SMALL_OK_TRADE, trades, NOW)
    assert rule_level(verdict, "max_trades_per_day") is Level.OK


def test_today_means_the_calendar_day_in_india():
    just_after_midnight = datetime(2026, 12, 16, 0, 5, tzinfo=IST)
    trades = [closed(23, 0, -3000), closed(23, 30, -3000)]  # late on the 15th
    verdict = check_trade(RULES, SMALL_OK_TRADE, trades, just_after_midnight)
    assert verdict.level is Level.OK


def test_closed_trades_recorded_in_utc_are_counted_on_the_india_date():
    utc_trade = ClosedTrade(closed_at=datetime(2026, 12, 14, 19, 0, tzinfo=UTC), pnl=-5000)
    verdict = check_trade(RULES, SMALL_OK_TRADE, [utc_trade], NOW)  # = 15 Dec 00:30 IST
    assert rule_level(verdict, "daily_loss_limit") is Level.BREAKS_A_RULE


def test_reaching_the_daily_loss_limit_breaks_a_rule():
    verdict = check_trade(RULES, SMALL_OK_TRADE, [closed(9, 30, -2000), closed(10, 0, -3000)], NOW)
    assert rule_level(verdict, "daily_loss_limit") is Level.BREAKS_A_RULE  # -5,000 = 5%
    assert "5,000" in next(r.message for r in verdict.results if r.rule == "daily_loss_limit")


def test_losses_just_under_the_limit_are_ok_and_wins_offset_losses():
    under = check_trade(RULES, SMALL_OK_TRADE, [closed(9, 30, -4999)], NOW)
    assert rule_level(under, "daily_loss_limit") is Level.OK
    netted = check_trade(RULES, SMALL_OK_TRADE, [closed(9, 30, 2000), closed(10, 0, -6000)], NOW)
    assert rule_level(netted, "daily_loss_limit") is Level.OK  # net -4,000


def test_a_trade_soon_after_two_losses_in_a_row_warns_of_revenge_trading():
    trades = [closed(10, 20, -800), closed(10, 45, -600)]  # last loss 15 min ago
    verdict = check_trade(RULES, SMALL_OK_TRADE, trades, NOW)
    assert rule_level(verdict, "revenge_trade") is Level.WARNING
    assert verdict.level is Level.WARNING


def test_no_revenge_warning_once_the_window_has_passed():
    trades = [closed(10, 0, -800), closed(10, 20, -600)]  # last loss 40 min ago
    assert rule_level(check_trade(RULES, SMALL_OK_TRADE, trades, NOW), "revenge_trade") is Level.OK


def test_a_win_breaks_the_losing_run():
    trades = [closed(10, 0, -800), closed(10, 20, 500), closed(10, 45, -600)]
    assert rule_level(check_trade(RULES, SMALL_OK_TRADE, trades, NOW), "revenge_trade") is Level.OK


def test_one_loss_is_not_a_losing_run():
    assert (
        rule_level(check_trade(RULES, SMALL_OK_TRADE, [closed(10, 50, -600)], NOW), "revenge_trade")
        is Level.OK
    )


def test_the_losing_run_and_window_come_from_the_traders_rules():
    strict = RuleSet(capital=100_000, revenge_losses=3, revenge_window_minutes=60)
    two = [closed(10, 20, -800), closed(10, 45, -600)]
    three = [closed(10, 10, -300)] + two
    assert rule_level(check_trade(strict, SMALL_OK_TRADE, two, NOW), "revenge_trade") is Level.OK
    assert rule_level(check_trade(strict, SMALL_OK_TRADE, three, NOW), "revenge_trade") is Level.WARNING


# --- Fixes from code review -------------------------------------------------


def test_risk_exactly_at_the_limit_is_ok_even_with_decimal_prices():
    verdict = check_trade(RULES, option_buy(128.3, 100, stop_loss=108.3), [], NOW)  # 20 x 100
    assert verdict.level is Level.OK


def test_a_message_shows_the_rupee_limit_so_it_never_contradicts_the_verdict():
    verdict = check_trade(RULES, option_buy(120.01, 100, stop_loss=100), [], NOW)  # ₹2,001
    message = next(r.message for r in verdict.results if r.rule == "max_risk_per_trade")
    assert "₹2,001" in message and "₹2,000" in message and verdict.level is Level.BREAKS_A_RULE


@pytest.mark.parametrize("kind, side", [("stock", "buy"), ("option", "short"), ("future", "long")])
def test_unknown_kinds_and_sides_are_refused(kind, side):
    trade = PlannedTrade(instrument="X", kind=kind, side=side, entry=100, quantity=10, stop_loss=90)
    with pytest.raises(ValueError):
        check_trade(RULES, trade, [], NOW)


@pytest.mark.parametrize(
    "entry, qty, stop_loss", [(120, -75, 100), (120, 0, 100), (-120, 75, None), (20, 75, -100)]
)
def test_impossible_quantities_and_prices_are_refused(entry, qty, stop_loss):
    with pytest.raises(ValueError):
        check_trade(RULES, option_buy(entry, qty, stop_loss=stop_loss), [], NOW)


def test_closed_trades_after_now_are_ignored():
    later = [closed(15, 0, -800), closed(15, 10, -600)]
    verdict = check_trade(RULES, SMALL_OK_TRADE, later, NOW)
    assert verdict.level is Level.OK


@pytest.mark.parametrize(
    "change",
    [
        {"capital": float("nan")},
        {"capital": float("inf")},
        {"max_trades_per_day": 2.5},
        {"revenge_losses": 2.5},
        {"revenge_window_minutes": 1.5},
    ],
)
def test_rule_sets_refuse_nonsense_numbers(change):
    with pytest.raises(ValueError):
        RuleSet(**{"capital": 100_000, **change})
