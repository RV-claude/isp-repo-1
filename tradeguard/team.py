"""The agent team: Cost Analyst, Risk Manager, Behaviour Coach, a Supervisor, and the weekly Review Agent.

Each agent owns a slice of the rules engine's checks. The engine decides every level and number. When an
AI client is configured, each agent also gets read-only tools and writes its findings in plain language;
that text goes through the guardrails in llm.py and falls back to the engine's wording if it fails them.
No agent can place, change or cancel an order, and none can make the verdict looser than the engine's.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime

from .engine import IST
from .llm import AnthropicClient, Tool, allowed_numbers, guard
from .market import Market
from .precheck import SEV, Check, Report, Rules, TradeRecord, inr, inr2, net_today, tstr

WORD = {"ok": "CLEAR", "warn": "WARNING", "bad": "BLOCK"}
LV = ("ok", "warn", "bad")
BEHAVIOUR = ("Revenge-trade pattern", "Cool-down", "Overtrading", "Trades today")

SPECIALISTS = [
    {"id": "cost", "name": "Cost Analyst Agent",
     "job": "Does the job of: an accountant working out brokerage, STT, stamp duty, exchange fees and GST.",
     "pick": lambda c: c.group == "c",
     "brief": "You are the Cost Analyst Agent. Work out what this trade really costs and compare it with the money at risk.",
     "tools": ["get_order", "get_charge_breakdown", "run_cost_check"]},
    {"id": "risk", "name": "Risk Manager Agent",
     "job": "Does the job of: a personal risk manager enforcing the trader's loss limits, stop-loss and position size.",
     "pick": lambda c: c.group == "p" and c.name not in BEHAVIOUR,
     "brief": "You are the Risk Manager Agent. Enforce the trader's own rules: stop-loss, risk per trade, daily loss limit "
              "and position size. Say the largest size their rules allow.",
     "tools": ["get_order", "get_rules", "get_account", "run_risk_checks"]},
    {"id": "beh", "name": "Behaviour Coach Agent",
     "job": "Does the job of: a trading coach who spots revenge trading, overtrading and tilt.",
     "pick": lambda c: c.name in BEHAVIOUR,
     "brief": "You are the Behaviour Coach Agent. Use today's trades and their timing to spot revenge trading, trading "
              "inside the cool-down, and overtrading. Be kind but direct.",
     "tools": ["get_order", "get_today_trades", "get_rules", "run_behaviour_checks"]},
]
SUPERVISOR = {"id": "sup", "name": "Supervisor Agent",
              "job": "Does the job of: a senior risk officer who reads every report and signs off on the decision."}


@dataclass
class AgentReport:
    id: str
    name: str
    job: str
    level: str
    text: str
    source: str = "rules"  # "rules" (engine wording) or "ai" (AI wording that passed the guardrails)
    tools_used: list[str] = field(default_factory=list)
    note: str = ""


@dataclass
class Team:
    agents: list[AgentReport]
    supervisor: AgentReport
    action: str
    guardrail: str = ""

    def as_dict(self) -> dict:
        return {"agents": [asdict(a) for a in self.agents], "supervisor": asdict(self.supervisor),
                "action": self.action, "guardrail": self.guardrail}


def news_report(items: list[dict] | None) -> AgentReport:
    """The News and events agent. Plain code: headlines as published, never advice. A heads-up, not a verdict."""
    job = "Does the job of: a market-desk analyst who reads today's headlines on the stock before you place the trade."
    if items is None:
        return AgentReport("news", "News and Events Agent", job, "ok", "Could not read the news feed just now. Check the news yourself before you place this.")
    if not items:
        return AgentReport("news", "News and Events Agent", job, "ok", "No headlines from trusted outlets on this stock in the last 3 days.")
    events = [i for i in items if i["event"]]
    lines = [f"• {i['headline']} ({i['source']}, {i['when']}" + (f"; also {', '.join(i['also'][:3])}" if i["also"] else "") + ")"
             for i in items]
    head = ("Event headlines found: these can move the price against your stop. Read them before you place this.\n"
            if events else "Headlines from trusted outlets only, newest first. Nothing here says what to do; read and decide.\n")
    return AgentReport("news", "News and Events Agent", job, "warn" if events else "ok", head + "\n".join(lines), note=SOURCE_NOTE)


SOURCE_NOTE = "Trusted outlets only (business press, wire services, official bodies). A heads-up only: it does not change the verdict."


def _level(checks: list[Check]) -> str:
    return LV[max((SEV[c.level] for c in checks), default=0)]


def _bullets(checks: list[Check]) -> str:
    flagged = [c for c in checks if SEV[c.level] > 0]
    show = (flagged or checks)[:3]
    return "\n".join(f"- {c.name}: {c.text}" for c in show) or "- Nothing to flag."


def explain(report: Report, rules: Rules, hard: bool) -> str:
    """The Supervisor's plain-language reason, built from the engine's checks."""
    flagged = [c for c in report.checks if c.level in ("warn", "bad")]
    if not flagged:
        return (f"This trade fits every rule. {inr(report.risk)} is at risk and the round trip costs about "
                f"{inr2(report.charges.total)}. You still have {inr(rules.max_daily_loss - report.loss_today)} of "
                "today's loss limit left. The decision is yours.")
    first = (next((c for c in flagged if c.level == "bad" and c.group == "m"), None)
             or next((c for c in flagged if c.name == "Revenge-trade pattern"), None)
             or next((c for c in flagged if c.level == "bad"), None) or flagged[0])
    unit = "lot" if report.order.instrument.lot > 1 else "share"
    n = len(flagged)
    head = f"{n} check{'s flag' if n > 1 else ' flags'} this order. Most important: {first.text}\n"
    if hard:
        return head + "The exchange or broker would refuse this order, so it cannot be placed."
    if report.safe_qty > 0:
        sl = ", with a stop-loss" if not report.order.stop_loss else ""
        return head + (f"Within your own limits and free margin, the most you could trade is {report.safe_qty} "
                       f"{unit}{'' if report.safe_qty == 1 else 's'}{sl}. The decision is yours.")
    return head + "Your own rules leave no room for this trade today. The decision is yours."


def _tools(report: Report, rules: Rules, trades: list[TradeRecord], market: Market, mine: list[Check],
           names: list[str]) -> list[Tool]:
    o, I = report.order, report.order.instrument
    now = report.now
    cks = [{"rule": c.name, "level": c.level, "detail": c.text} for c in mine]
    ch = report.charges
    r2 = lambda x: round(x, 2)  # noqa: E731
    table = {
        "get_order": ("The order being checked.", lambda: {
            "instrument": I.name, "segment": I.segment, "exchange": I.exchange, "product": o.product, "side": o.side,
            "qty": o.qty, "lotSize": I.lot, "units": o.units, "price": o.price, "stopLoss": o.stop_loss,
            "exposure": round(report.value), "moneyAtRisk": round(report.risk)}),
        "get_charge_breakdown": ("Round-trip charges for this order at 2026 rates.", lambda: {
            "brokerage": r2(ch.brokerage), "stt": r2(ch.stt), "exchangeFees": r2(ch.exchange), "sebiFee": r2(ch.sebi),
            "stampDuty": r2(ch.stamp), "gst": r2(ch.gst), "dpCharge": r2(ch.dp), "total": r2(ch.total),
            "breakevenMovePerUnit": r2(ch.breakeven_move),
            "chargesAsPctOfRisk": r2(ch.total / report.risk * 100) if report.risk else None,
            "warnAbovePct": rules.max_cost_pct}),
        "get_rules": ("The trader's own risk rules.", lambda: asdict(rules)),
        "get_account": ("Account state today.", lambda: {
            "capital": rules.capital, "netPnlToday": round(net_today(trades, now)), "lossToday": round(report.loss_today),
            "dailyLossRoomLeft": round(rules.max_daily_loss - report.loss_today), "marginFree": round(report.margin_free),
            "maxSizeWithinRules": report.safe_qty}),
        "get_today_trades": ("Today's trades in time order.", lambda: [
            {"time": tstr(t.opened_at), "instrument": t.name, "side": t.side, "qty": t.qty, "risk": t.risk,
             "netPnl": None if t.open else round(t.pnl - t.charges), "open": t.open, "overridden": t.overridden}
            for t in trades if t.opened_at.astimezone(IST).date() == now.astimezone(IST).date()] + [{"now": tstr(now)}]),
        "run_cost_check": ("Run the cost calculator and return its results.", lambda: cks),
        "run_risk_checks": ("Run the risk-limit calculator and return its results.", lambda: cks),
        "run_behaviour_checks": ("Run the behaviour-pattern detector and return its results.", lambda: cks),
    }
    return [Tool(n, table[n][0], table[n][1]) for n in names]


def _narrate(llm: AnthropicClient | None, instructions: str, task: str, tools: list[Tool], facts: list,
             fallback: str, label: str) -> tuple[str, str, list[str], str]:
    """(text, source, tools_used, note). AI wording only if it passes the guardrails."""
    if llm is None:
        return fallback, "rules", [], ""
    try:
        text, used = llm.run(instructions, task, tools)
    except Exception as err:  # noqa: BLE001 (network, rate limit, bad response: keep the engine's wording)
        return fallback, "rules", [], f"AI unavailable ({type(err).__name__}); showing the rules engine's wording."
    ok, why = guard(text, allowed_numbers(facts, fallback))
    if not ok:
        return fallback, "rules", used, f"AI wording for {label} was dropped: {why}."
    return text, "ai", used, ""


def run_team(report: Report, rules: Rules, trades: list[TradeRecord], market: Market,
             llm: AnthropicClient | None = None, news: list[dict] | None | bool = False) -> Team:
    hard = any(c.group == "m" and c.level == "bad" for c in report.checks)
    out: list[AgentReport] = []
    fmt = ("\n\nReply with at most 3 short bullets, each under 25 words, with the rupee figures from your tools. "
           "Do not state a verdict: the engine has already decided it.")
    for a in SPECIALISTS:
        mine = [c for c in report.checks if a["pick"](c)]
        fallback = _bullets(mine)
        tools = _tools(report, rules, trades, market, mine, a["tools"])
        facts = [report.risk, report.value, report.margin_required, report.safe_qty, mine, rules, report.loss_today]
        text, src, used, note = _narrate(llm, a["brief"], "Check this order and report your findings." + fmt, tools,
                                         facts + [t.run() for t in tools], fallback, a["name"])
        out.append(AgentReport(a["id"], a["name"], a["job"], _level(mine), text, src, used, note))

    if news is not False:  # False: not asked (offline, demo, live typing). None: asked, feed unreadable.
        out.append(news_report(news))

    # Exchange and market rules belong to the rules engine itself, so they are always in the Supervisor's reading.
    market_checks = [c for c in report.checks if c.group == "m"]
    reasons = explain(report, rules, hard)
    if hard:
        action = "Cancel"
    elif report.level == "ok":
        action = "OK to place"
    elif 0 < report.safe_qty < report.order.qty:
        action = f"Resize to {report.safe_qty}"
    else:
        action = "Cancel"
    reports = "\n\n".join(
        [f"Exchange and market rules (rules engine) — {WORD[_level(market_checks)]}\n{_bullets(market_checks)}"]
        + [f"{r.name} — {WORD[r.level]}\n{r.text}" for r in out])
    sup_tools = [Tool("get_reports", "The specialist reports and the engine's decision.",
                      lambda: {"reports": reports, "decision": WORD[report.level], "action": action,
                               "largestSizeWithinRules": report.safe_qty})]
    text, src, used, note = _narrate(
        llm, "You are the Supervisor Agent, a senior risk officer who reads every specialist report and signs off.",
        "Explain the decision in two or three plain sentences with the key rupee numbers. End by saying the final "
        "decision is the trader's. Do not restate the action; it is shown separately.",
        sup_tools, [reports, action, report.safe_qty, rules], reasons, "the Supervisor")
    # The engine's level is the floor, and it already covers every check: no agent or AI text can loosen it.
    level = report.level
    guardrail = ""
    sup = AgentReport(SUPERVISOR["id"], SUPERVISOR["name"], SUPERVISOR["job"], level, text, src, used, note)
    if hard:
        guardrail = "A hard exchange rule cannot be overridden by an agent, so the action is Cancel."
    return Team(out, sup, action, guardrail)


# --- weekly review --------------------------------------------------------------------------------
def day_stats(trades: list[TradeRecord], day, rules: Rules) -> dict:
    ts = [t for t in trades if t.opened_at.astimezone(IST).date() == day]
    count = lambda f: sum(1 for t in ts if f in t.flags)  # noqa: E731
    now_end = datetime(day.year, day.month, day.day, 23, 59, tzinfo=IST)
    return {"d": day.strftime("%a %d %b"), "date": day.isoformat(), "pnl": round(net_today(trades, now_end)),
            "rev": count("Revenge trade"), "over": 1 if len(ts) > rules.max_trades else 0,
            "exp": count("Options on expiry day"), "nosl": count("No stop-loss"),
            "ovr": sum(1 for t in ts if t.overridden), "brk": sum(len(t.flags) for t in ts),
            "chg": round(sum(t.charges for t in ts))}


def week_template(days: list[dict], rules: Rules) -> str:
    if not days:
        return "No trades logged yet. Log the trades you place and TradeGuard will review your last five sessions."
    tot, chg = sum(d["pnl"] for d in days), sum(d["chg"] for d in days)
    worst = min(days, key=lambda d: d["pnl"])
    ovr, rev = sum(d["ovr"] for d in days), sum(d["rev"] for d in days)
    return (f"Last {len(days)} sessions: {inr(tot)} net, after paying {inr(chg)} in charges and taxes. Worst session: "
            f"{worst['d']} ({inr(worst['pnl'])}).\nYou overrode {ovr} warnings and placed {rev} revenge trades (a bigger "
            f"trade soon after a loss).\nFocus for next week: respect the {rules.cooldown}-minute cool-down after a loss, "
            f"and size every trade to your {inr(rules.max_risk)} risk limit.")


def review(trades: list[TradeRecord], rules: Rules, now: datetime, llm: AnthropicClient | None = None,
           sessions: int = 5) -> dict:
    """The Review Agent: the last few trading days from the journal, with the engine's totals."""
    days_with_trades = sorted({t.opened_at.astimezone(IST).date() for t in trades if t.opened_at <= now})[-sessions:]
    days = [day_stats(trades, d, rules) for d in days_with_trades]
    fallback = week_template(days, rules)
    text, src, used, note = fallback, "rules", [], ""
    if days:
        tools = [Tool("get_sessions", "The last sessions with P&L, charges and rule breaks.", lambda: days),
                 Tool("get_rules", "The trader's own risk rules.", lambda: asdict(rules))]
        text, src, used, note = _narrate(
            llm, "You are the Review Agent, doing the job of a trading mentor.",
            "Write a weekly behaviour review in at most 6 short sentences: the biggest pattern, what it cost in rupees "
            "including charges, and one habit to try next week. Do not recommend any trade.",
            tools, [days, asdict(rules), fallback], fallback, "the Review Agent")
    return {"sessions": days, "text": text, "source": src, "tools_used": used, "note": note,
            "as_of": now.isoformat()}
