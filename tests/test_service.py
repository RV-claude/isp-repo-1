"""Seam 2: the TradeGuard operations the MCP server exposes, on a temporary data folder."""

from datetime import datetime

import pytest

from tradeguard.engine import IST
from tradeguard.service import TradeGuard


@pytest.fixture
def clock():
    class Clock:
        now = datetime(2026, 12, 15, 11, 0, tzinfo=IST)

        def __call__(self):
            return self.now

    return Clock()


@pytest.fixture
def tg(tmp_path, clock):
    return TradeGuard(data_dir=tmp_path, clock=clock)


def test_check_uses_default_rules_and_reports_the_verdict_with_numbers(tg):
    result = tg.check(
        instrument="NIFTY 24000 CE", kind="option", side="buy", entry=120, quantity=75, stop_loss=90
    )
    assert result["verdict"] == "Breaks a rule"
    assert result["risk"] == "₹2,250"
    assert result["risk_pct_of_capital"] == 2.25
    assert result["max_loss"] == "₹9,000"
    broken = [r["rule"] for r in result["rule_results"] if r["level"] == "Breaks a rule"]
    assert broken == ["max_risk_per_trade"]


def test_every_check_reminds_the_trader_that_they_decide(tg):
    result = tg.check(
        instrument="NIFTY 24000 CE", kind="option", side="buy", entry=120, quantity=75, stop_loss=100
    )
    assert result["verdict"] == "OK"
    assert "you decide" in result["reminder"].lower()


def test_bad_input_comes_back_as_a_clear_error_not_a_verdict(tg):
    result = tg.check(
        instrument="NIFTY 24000 PE", kind="option", side="sell", entry=100, quantity=75, stop_loss=150
    )
    assert "verdict" not in result
    assert "Option selling" in result["error"]


def test_futures_without_stop_loss_shows_unlimited_loss(tg):
    result = tg.check(instrument="NIFTY DEC FUT", kind="future", side="sell", entry=24000, quantity=75)
    assert result["verdict"] == "Breaks a rule"
    assert result["max_loss"] == "unlimited"


def test_a_new_trader_starts_on_the_default_rule_set(tg):
    rules = tg.get_rules()
    assert rules["capital"] == 100_000
    assert rules["max_risk_per_trade_pct"] == 2
    assert rules["max_trades_per_day"] == 3
    assert rules["daily_loss_limit_pct"] == 5
    assert rules["revenge_losses"] == 2
    assert rules["revenge_window_minutes"] == 30


def test_changed_rules_are_saved_between_sessions(tmp_path, clock):
    TradeGuard(data_dir=tmp_path, clock=clock).update_rules(capital=500_000, max_trades_per_day=2)
    rules = TradeGuard(data_dir=tmp_path, clock=clock).get_rules()
    assert rules["capital"] == 500_000
    assert rules["max_trades_per_day"] == 2
    assert rules["max_risk_per_trade_pct"] == 2  # untouched rules keep their value


def test_checks_use_the_traders_own_capital(tg):
    tg.update_rules(capital=200_000)  # 2% is now ₹4,000
    result = tg.check(
        instrument="NIFTY 24000 CE", kind="option", side="buy", entry=120, quantity=75, stop_loss=90
    )
    assert result["verdict"] == "OK"
    assert result["risk_pct_of_capital"] == 1.12  # 2,250 / 2,00,000


@pytest.mark.parametrize(
    "change",
    [
        {"capital": 0},
        {"capital": -5},
        {"max_risk_per_trade_pct": 0},
        {"max_risk_per_trade_pct": 150},
        {"daily_loss_limit_pct": 101},
        {"max_trades_per_day": 0},
        {"revenge_losses": 0},
        {"revenge_window_minutes": -1},
        {"favourite_stock": "RELIANCE"},
    ],
)
def test_invalid_rules_are_refused_with_a_reason_and_nothing_is_saved(tg, change):
    result = tg.update_rules(**change)
    assert "error" in result
    assert tg.get_rules()["capital"] == 100_000


def test_default_capital_comes_with_a_note_to_set_your_own(tg):
    assert "placeholder" in tg.get_rules()["note"]
    tg.update_rules(capital=300_000)
    assert "note" not in tg.get_rules()


def test_logged_closed_trades_feed_the_daily_limits(tg):
    for minute in (0, 10, 20):
        tg.log_closed_trade(pnl=400, closed_at=f"2026-12-15T10:{minute:02d}:00+05:30")
    result = tg.check(
        instrument="NIFTY 24000 CE", kind="option", side="buy", entry=120, quantity=75, stop_loss=100
    )
    assert result["verdict"] == "Breaks a rule"
    assert "max_trades_per_day" in [
        r["rule"] for r in result["rule_results"] if r["level"] == "Breaks a rule"
    ]


def test_a_closed_trade_without_a_time_is_logged_now(tg, clock):
    logged = tg.log_closed_trade(pnl=-1200)
    assert logged["closed_at"] == clock.now.isoformat()
    assert logged["pnl"] == "-₹1,200"


def test_a_closed_trade_with_a_bad_time_is_refused(tg):
    assert "error" in tg.log_closed_trade(pnl=100, closed_at="yesterday afternoon")


def test_every_check_is_saved_to_the_check_log_newest_first(tg, clock):
    tg.check(instrument="NIFTY 24000 CE", kind="option", side="buy", entry=120, quantity=75, stop_loss=100)
    clock.now = clock.now.replace(minute=5)
    tg.check(instrument="NIFTY DEC FUT", kind="future", side="buy", entry=24000, quantity=75)
    log = tg.check_log()
    assert [entry["verdict"] for entry in log] == ["Breaks a rule", "OK"]
    assert log[0]["planned_trade"]["instrument"] == "NIFTY DEC FUT"
    assert log[0]["checked_at"] == "2026-12-15T11:05:00+05:30"


def test_the_check_log_can_be_limited(tg):
    for _ in range(3):
        tg.check(
            instrument="NIFTY 24000 CE", kind="option", side="buy", entry=120, quantity=75, stop_loss=100
        )
    assert len(tg.check_log(limit=2)) == 2
    assert len(tg.check_log()) == 3


# --- Fixes from code review -------------------------------------------------


def test_kind_and_side_are_read_case_insensitively(tg):
    result = tg.check(
        instrument="NIFTY 24000 CE", kind="Option", side="BUY", entry=120, quantity=75, stop_loss=100
    )
    assert result["verdict"] == "OK"


def test_a_capitalised_option_sell_is_still_refused(tg):
    result = tg.check(
        instrument="NIFTY 24000 PE", kind="Option", side="Sell", entry=100, quantity=75, stop_loss=150
    )
    assert "Option selling" in result["error"]


def test_a_closed_trade_in_the_future_is_refused(tg):
    assert "error" in tg.log_closed_trade(pnl=-100, closed_at="2026-12-15T12:00:00")


def test_refused_checks_are_also_saved_to_the_check_log(tg):
    tg.check(instrument="NIFTY 24000 PE", kind="option", side="sell", entry=100, quantity=75)
    entry = tg.check_log()[0]
    assert "Option selling" in entry["error"]
    assert entry["planned_trade"]["side"] == "sell"


def test_an_old_rules_file_with_unknown_keys_still_loads(tmp_path, clock):
    (tmp_path / "rules.json").write_text('{"capital": 300000, "old_setting": 1}', encoding="utf-8")
    assert TradeGuard(data_dir=tmp_path, clock=clock).get_rules()["capital"] == 300000
