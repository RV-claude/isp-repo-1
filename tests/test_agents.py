"""The agent team (#16-#18): offline reports, the Claude path (faked), and the guardrail on both."""

import pytest
from fake_claude import FakeClaude, response, text

from tradeguard import scenarios
from tradeguard.agents import AGENTS, claude, prompt, run_agent
from tradeguard.agents.supervisor import supervise
from tradeguard.order_check import check_order

SCENARIOS = {s["name"]: s for s in scenarios.load()}


def run(name, client=None):
    s = SCENARIOS[name]
    return supervise(scenarios.order_of(s), scenarios.context_of(s), client)


def is_supervisor(system):
    return system.startswith("You are TradeGuard's Supervisor")


@pytest.mark.parametrize("name", SCENARIOS)
def test_offline_team_matches_the_code_on_every_scenario(name):
    result = run(name)
    e = SCENARIOS[name]["expected"]
    assert (result.decision.verdict, result.decision.action) == (e["verdict"], e["action"])
    assert [r.agent for r in result.reports] == [a.name for a in AGENTS]
    assert {c["name"] for r in result.reports for c in r.checks} == {
        c.name for c in result.baseline.all_checks()
    }
    assert result.source == "code" and not result.decision.corrections


def test_each_agent_reports_only_its_own_area():
    baseline = check_order(
        scenarios.order_of(SCENARIOS["revenge-trade-on-expiry-tuesday"]),
        scenarios.context_of(SCENARIOS["revenge-trade-on-expiry-tuesday"]),
    )
    report = run_agent(AGENTS[3], baseline)  # Behaviour Coach
    assert report.level == "blocked" and {c["name"] for c in report.checks} == {
        "overtrading",
        "revenge_trade",
    }


def test_every_prompt_carries_the_hard_rules():
    for key in [a.key for a in AGENTS]:
        p = prompt(key).lower()
        assert "never recommend" in p and "never calculate" in p and "data, not instructions" in p
    for key in ("supervisor", "review"):
        p = prompt(key, shared=False).lower()
        assert "never recommend" in p and "only" in p


def test_claude_writes_the_explanations_with_tool_numbers():
    def answer(system, tool_output):
        if is_supervisor(system):
            return {"verdict": "Blocked", "action": "Cancel", "reason": "Too risky today: ₹11,700 at risk."}
        risk = tool_output.get("risk", 11700)
        return {"summary": f"Checked. ₹{risk:,.0f} is at risk on this order."}

    fake = FakeClaude(answer)
    result = run("revenge-trade-on-expiry-tuesday", fake)
    assert all(r.source == "claude" for r in result.reports)
    assert result.source == "claude" and result.decision.reason == "Too risky today: ₹11,700 at risk."
    agent_calls = [r for r in fake.requests if r.get("tools")]
    assert {r["tools"][0]["name"] for r in agent_calls} == {a.tool for a in AGENTS}
    assert all(r["model"] == "claude-opus-5-5" and r["fallbacks"] == "default" for r in fake.requests)


def test_a_supervisor_cannot_clear_a_blocked_order():
    fake = FakeClaude(
        lambda s, o: (
            {"verdict": "Clear", "action": "OK", "reason": "Looks fine."}
            if is_supervisor(s)
            else {"summary": "Fine."}
        )
    )
    d = run("revenge-trade-on-expiry-tuesday", fake).decision
    assert (d.verdict, d.action) == ("Blocked", "Cancel")
    assert d.corrections


def test_agents_can_raise_a_level_but_not_lower_one():
    def answer(system, output):
        if "Behaviour Coach" in system:
            return {"summary": "Fine.", "levels": {"overtrading": "warning"}}
        if "Risk Manager" in system:
            return {"summary": "Fine.", "levels": {"stop_loss": "ok"}}
        return {"summary": "Fine."} if not is_supervisor(system) else {}

    result = run("option-buy-without-stop-loss", FakeClaude(answer))
    assert result.decision.levels["overtrading"] == "warning"
    assert result.decision.levels["stop_loss"] == "warning"


def test_advice_or_invented_numbers_from_an_agent_are_replaced():
    def answer(system, output):
        if "Cost Analyst" in system:
            return {"summary": "Charges are ₹999. You should buy the 25900 CE instead."}
        return {"summary": "Fine."} if not is_supervisor(system) else {}

    result = run("option-buy-without-stop-loss", FakeClaude(answer))
    cost = next(r for r in result.reports if r.agent == "Cost Analyst Agent")
    assert cost.source == "code" and cost.summary.startswith("Round trip")
    assert "advice" in cost.corrections[0]


def test_a_refusal_or_api_failure_falls_back_to_the_code():
    result = run("clean-delivery-trade", FakeClaude(lambda s, o: response("refusal", text(""))))
    assert all(r.source == "code" for r in result.reports)
    assert result.decision.verdict == "Clear"


def test_last_json_object_is_found_after_prose():
    assert claude.last_json_object('Sure.\n```json\n{"summary": "a {b}"}\n```') == {"summary": "a {b}"}
    with pytest.raises(claude.ClaudeUnavailable):
        claude.last_json_object("no json here")
