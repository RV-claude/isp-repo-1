"""tradeguard-order, the order check screen (#19)."""

import pytest

from tradeguard.journal import Journal
from tradeguard.screen import main


def answers(*replies):
    it = iter(replies)
    return lambda prompt: next(it)


def test_a_scenario_shows_every_agent_and_logs_the_choice(tmp_path, capsys):
    assert (
        main(["--scenario", "revenge-trade-on-expiry-tuesday", "--data-dir", str(tmp_path)], answers("c"))
        == 0
    )
    out = capsys.readouterr().out
    assert "BLOCKED" in out and "Supervisor: Cancel" in out
    for agent in ("Market Rules", "Cost Analyst", "Risk Manager", "Behaviour Coach"):
        assert f"{agent} Agent" in out
    assert "You chose: Cancel" in out and "never places orders" in out


def test_placing_a_blocked_order_anyway_needs_a_typed_confirmation(tmp_path, capsys):
    main(["--scenario", "option-buy-on-expiry-day", "--data-dir", str(tmp_path)], answers("p", "no"))
    assert "You chose: Cancel" in capsys.readouterr().out
    main(
        ["--scenario", "option-buy-on-expiry-day", "--data-dir", str(tmp_path)], answers("p", "place anyway")
    )
    assert "You chose: Place anyway" in capsys.readouterr().out
    entries = Journal(tmp_path).entries(
        __import__("datetime").date(2026, 12, 15), __import__("datetime").date(2026, 12, 15)
    )
    assert [e["overridden"] for e in entries] == [False, True]


def test_resize_is_offered_and_logged(tmp_path, capsys):
    args = [
        "--instrument",
        "NIFTY25800CE",
        "--product",
        "NRML",
        "--qty",
        "6",
        "--price",
        "60",
        "--sl",
        "40",
        "--now",
        "2026-12-16T11:00",
        "--data-dir",
        str(tmp_path),
    ]
    main(args, answers("x", "r"))
    out = capsys.readouterr().out
    assert "Supervisor: Resize to 3" in out and "You chose: Resize" in out


def test_list_and_bad_input(tmp_path, capsys):
    assert main(["--list"]) == 0
    assert "revenge-trade-on-expiry-tuesday" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main(["--instrument", "RELIANCE", "--data-dir", str(tmp_path)])
    with pytest.raises(SystemExit):
        main(["--scenario", "clean-delivery-trade", "--choice", "resize", "--data-dir", str(tmp_path)])
