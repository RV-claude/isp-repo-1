"""The MCP layer is thin: we only check which tools it exposes to Claude."""

import asyncio

from tradeguard import server


def tool_names():
    return {t.name for t in asyncio.run(server.mcp.list_tools())}


def test_server_exposes_the_check_tool():
    assert "check_planned_trade" in tool_names()


def test_server_exposes_the_rule_set_tools():
    assert {"get_rules", "update_rules"} <= tool_names()


def test_server_exposes_the_closed_trade_tool():
    assert "log_closed_trade" in tool_names()


def test_the_server_exposes_exactly_the_agreed_tools_and_none_can_touch_orders():
    tools = asyncio.run(server.mcp.list_tools())
    assert {t.name for t in tools} == {
        "check_planned_trade",
        "get_rules",
        "update_rules",
        "log_closed_trade",
        "show_check_log",
        "check_order",
        "weekly_review",
    }
    for t in tools:
        text = f"{t.name} {t.description} {t.input_schema}".lower()
        for word in (
            "place_order",
            "modify_order",
            "cancel_order",
            "order_id",
            "places an order",
            "place an order",
            "places orders",
            "modify",
            "cancel",
        ):
            assert word not in text, (t.name, word)


def test_importing_the_server_does_not_touch_the_home_folder(tmp_path, monkeypatch):
    import importlib

    monkeypatch.setenv("HOME", str(tmp_path))
    importlib.reload(server)
    assert not (tmp_path / ".tradeguard").exists()


def test_the_instructions_forbid_recommendations_and_orders():
    text = server.INSTRUCTIONS.lower()
    assert "never recommend" in text
    assert "cannot place, modify or cancel orders" in text
