"""The guardrail (#15): agents and the Supervisor can only make things stricter."""

import pytest

from tradeguard import scenarios
from tradeguard.guardrail import GuardrailError, check_text, enforce, tighten
from tradeguard.models import TraderRules
from tradeguard.order_check import check_order

BY_NAME = {s["name"]: s for s in scenarios.load()}


def baseline(name):
    s = BY_NAME[name]
    return check_order(scenarios.order_of(s), scenarios.context_of(s))


def test_a_blocked_verdict_cannot_be_softened():
    d = enforce(baseline("revenge-trade-on-expiry-tuesday"), {"verdict": "Clear", "action": "OK"})
    assert (d.verdict, d.action) == ("Blocked", "Cancel")
    assert any("verdict" in f for f in d.corrections) and any("action" in f for f in d.corrections)


def test_a_check_level_cannot_be_lowered_but_can_be_raised():
    d = enforce(baseline("option-buy-without-stop-loss"), {"levels": {"stop_loss": "ok"}})
    assert d.levels["stop_loss"] == "warning" and d.verdict == "Warning"
    d = enforce(baseline("option-buy-without-stop-loss"), {"levels": {"stop_loss": "blocked"}})
    assert d.levels["stop_loss"] == "blocked" and d.verdict == "Blocked" and d.action == "Cancel"


def test_stricter_actions_pass_and_resize_is_capped():
    b = baseline("clean-delivery-trade")
    assert enforce(b, {"action": "Cancel"}).action == "Cancel"
    d = enforce(b, {"action": "Resize", "resize_to": 500})
    assert d.resize_to == b.max_quantity == 64


def test_advice_in_the_reason_is_replaced_by_the_code_reason():
    b = baseline("option-buy-without-stop-loss")
    d = enforce(b, {"reason": "You should buy the 25900 CE instead, NIFTY will go up."})
    assert d.reason == b.reason and "advice" in d.corrections[0]


def test_made_up_rupee_amounts_are_rejected_and_real_ones_pass():
    b = baseline("revenge-trade-on-expiry-tuesday")
    assert check_text("This risks ₹11,700 and you are down ₹7,623 today.", b) is None
    assert "₹2500" in (check_text("This risks ₹2,500.", b) or "")


def test_agents_can_only_tighten_the_traders_rules():
    rules = TraderRules()
    assert tighten(rules, {"max_daily_loss": 8000, "cooldown_minutes": 45}).max_daily_loss == 8000
    for loosen in (
        {"max_daily_loss": 20000},
        {"cooldown_minutes": 5},
        {"require_stop_loss": False},
        {"max_trades_per_day": 10},
        {"capital": 900000},
    ):
        with pytest.raises(GuardrailError):
            tighten(rules, loosen)
