"""The journal and the Review Agent (#20)."""

from datetime import date, datetime, timedelta

from fake_claude import FakeClaude

from tradeguard import scenarios
from tradeguard.agents.supervisor import supervise
from tradeguard.journal import Journal
from tradeguard.models import IST, Context, Order, instrument
from tradeguard.review import week_summary, weekly_review

TUE = datetime(2026, 12, 15, 9, 30, tzinfo=IST)


def check(order, now, journal):
    return supervise(order, Context(now=now, trades_today=journal.trades_today(now)))


def option(qty=1, price=60, sl=40):
    return Order(instrument("NIFTY25800CE"), "BUY", "NRML", qty, price, sl)


def test_every_check_and_choice_is_logged(tmp_path):
    j = Journal(tmp_path)
    s = supervise(scenarios.order_of(scenarios.load()[6]), scenarios.context_of(scenarios.load()[6]))
    entry = j.record(s, "Place anyway", s.baseline.order and datetime(2026, 12, 15, 11, 5, tzinfo=IST))
    (e,) = j.entries(date(2026, 12, 15), date(2026, 12, 15))
    assert (
        e["id"] == entry and e["verdict"] == "Blocked" and e["choice"] == "Place anyway" and e["overridden"]
    )
    assert e["risk"] == 11700 and e["charges"] == 74.94 and "revenge_trade" in e["flags"]


def test_placed_trades_feed_the_next_check(tmp_path):
    j = Journal(tmp_path)
    first = check(option(), TUE, j)
    j.log_result(j.record(first, "Place anyway", TUE), pnl=-1300)
    later = TUE + timedelta(minutes=10)
    revenge = check(option(qty=3), later, j)  # 3× the size, 10 minutes after a loss
    assert "revenge_trade" in revenge.baseline.flags() and revenge.decision.verdict == "Blocked"
    skipped = check(option(), later, j)
    j.record(skipped, "Cancel", later)
    assert len(j.trades_today(later)) == 1  # a cancelled check isn't a trade


def test_resize_logs_the_smaller_quantity(tmp_path):
    j = Journal(tmp_path)
    s = check(option(qty=6), TUE, j)
    assert s.decision.action == "Resize"
    j.record(s, "Resize", TUE)
    (e,) = j.entries(TUE.date(), TUE.date())
    assert e["quantity"] == s.decision.resize_to == 3 and e["risk"] == 3900


def a_week(tmp_path):
    j = Journal(tmp_path)
    for day, qty, pnl, choice in [
        (14, 1, 900, "Place anyway"),
        (15, 1, -1300, "Place anyway"),
        (15, 3, -3900, "Place anyway"),
        (16, 1, 0, "Cancel"),
    ]:
        now = datetime(2026, 12, day, 10, 0, tzinfo=IST) + timedelta(minutes=10 * qty)
        s = check(option(qty=qty), now, j)
        entry = j.record(s, choice, now)
        if choice != "Cancel":
            j.log_result(entry, pnl)
    return j


def test_week_summary_finds_the_costliest_pattern(tmp_path):
    s = week_summary(a_week(tmp_path).week(date(2026, 12, 18)))
    assert (s["checks"], s["placed"], s["cancelled"], s["overrides"]) == (4, 3, 1, 1)
    assert s["biggest"]["pattern"] == "revenge_trade" and s["biggest"]["trades"] == 1
    assert s["biggest"]["cost"] == 3974.94  # the ₹3,900 loss plus ₹74.94 of charges


def test_offline_review_names_the_pattern_and_the_rule(tmp_path):
    r = weekly_review(a_week(tmp_path), date(2026, 12, 18))
    assert "revenge trades" in r["review"] and "cool-down" in r["review"] and r["source"] == "code"


def test_a_claude_review_with_invented_numbers_is_replaced(tmp_path):
    j = a_week(tmp_path)
    bad = weekly_review(j, date(2026, 12, 18), FakeClaude(lambda s, o: {"summary": "You lost ₹50,000."}))
    assert bad["source"] == "code" and bad["corrections"]
    net = week_summary(j.week(date(2026, 12, 18)))["net_pnl"]
    good = weekly_review(
        j, date(2026, 12, 18), FakeClaude(lambda s, o: {"summary": f"Net ₹{abs(net):,.2f}."})
    )
    assert good["source"] == "claude"
