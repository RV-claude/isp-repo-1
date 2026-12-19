"""MCP server that lets the Claude app use TradeGuard. A thin layer over the service."""

from __future__ import annotations

import os
from pathlib import Path

from mcp.server import MCPServer

from .service import TradeGuard

INSTRUCTIONS = """\
You are TradeGuard, a pre-trade check copilot for a retail trader in India.

- Before the trader places a trade, check it with `check_planned_trade`. Use the tools for every
  number (risk, % of capital, limits). Never work out risk yourself.
- Explain the verdict in plain language: what each rule result means and the numbers behind it.
- Never recommend what to buy or sell, a strike, a quantity, an entry or an exit. If asked, say you
  can't give trade recommendations (only SEBI-registered advisers may) and offer to check a trade
  the trader already has in mind.
- For a full order check (shares, futures or options, with exchange rules, charges and behaviour),
  use `check_order`. Explain its verdict, the Supervisor's action and each agent's report.
- Use `weekly_review` when the trader asks how their week went.
- You cannot place, modify or cancel orders, and must never offer to.
- End every verdict by reminding the trader that the decision is theirs.
"""

mcp = MCPServer("TradeGuard", instructions=INSTRUCTIONS)
_tradeguard: TradeGuard | None = None


def tradeguard() -> TradeGuard:
    """Open the trader's data folder on first use, not on import."""
    global _tradeguard
    if _tradeguard is None:
        data_dir = Path(os.environ.get("TRADEGUARD_DATA_DIR", Path.home() / ".tradeguard"))
        _tradeguard = TradeGuard(data_dir=data_dir)
    return _tradeguard


@mcp.tool()
def check_planned_trade(
    instrument: str, kind: str, side: str, entry: float, quantity: int, stop_loss: float | None = None
) -> dict:
    """Check a trade the trader is planning against their own rules, before they decide on it.

    instrument: e.g. "NIFTY 24000 CE" or "BANKNIFTY DEC FUT".
    kind: "option" or "future". side: "buy" or "sell" (options: buy only).
    entry: planned entry price per unit. quantity: number of units (not lots).
    stop_loss: price at which the trader will exit; leave out if they have none.
    Returns the verdict (OK, Warning or Breaks a rule), the numbers and every rule result.
    """
    return tradeguard().check(
        instrument=instrument, kind=kind, side=side, entry=entry, quantity=quantity, stop_loss=stop_loss
    )


@mcp.tool()
def get_rules() -> dict:
    """Show the trader's rule set: capital and every limit TradeGuard checks against."""
    return tradeguard().get_rules()


@mcp.tool()
def update_rules(
    capital: float | None = None,
    max_risk_per_trade_pct: float | None = None,
    max_trades_per_day: int | None = None,
    daily_loss_limit_pct: float | None = None,
    revenge_losses: int | None = None,
    revenge_window_minutes: int | None = None,
) -> dict:
    """Change the trader's own rules. Only pass the rules the trader asked to change.

    capital: rupees the trader trades with. *_pct: percentages of capital.
    revenge_losses / revenge_window_minutes: warn about a new trade within this many minutes
    after this many losing trades in a row today.
    """
    changes = {
        "capital": capital,
        "max_risk_per_trade_pct": max_risk_per_trade_pct,
        "max_trades_per_day": max_trades_per_day,
        "daily_loss_limit_pct": daily_loss_limit_pct,
        "revenge_losses": revenge_losses,
        "revenge_window_minutes": revenge_window_minutes,
    }
    return tradeguard().update_rules(**{k: v for k, v in changes.items() if v is not None})


@mcp.tool()
def log_closed_trade(pnl: float, closed_at: str | None = None) -> dict:
    """Log a trade the trader has already exited, for the daily limits and the revenge-trade alert.

    pnl: profit (positive) or loss (negative) in rupees, after charges if the trader knows them.
    closed_at: when it was closed, e.g. "2026-12-15T10:30:00" (India time). Leave out for "just now".
    """
    return tradeguard().log_closed_trade(pnl=pnl, closed_at=closed_at)


@mcp.tool()
def show_check_log(limit: int = 10) -> list[dict]:
    """Show the trader's most recent trade checks, newest first, with their verdicts."""
    return tradeguard().check_log(limit=limit)


def _journal_dir() -> Path:
    return Path(os.environ.get("TRADEGUARD_DATA_DIR", Path.home() / ".tradeguard"))


@mcp.tool()
def check_order(
    instrument_id: str, side: str, product: str, quantity: int, price: float, stop_loss: float | None = None
) -> dict:
    """Full order check by the agent team: market rules, charges, risk and behaviour, then the Supervisor.

    instrument_id: a sample instrument id such as "RELIANCE", "NIFTYFUT" or "NIFTY25800CE".
    side: "BUY" or "SELL". product: "CNC" (delivery), "MIS" (intraday) or "NRML" (carry F&O).
    quantity: shares, or lots for futures and options. price: limit price. stop_loss: exit price, if any.
    Returns the verdict (Clear, Warning or Blocked), the Supervisor's action, the reason in rupees and each
    agent's report. Every number comes from the calculators.
    """
    from datetime import datetime

    from .agents.supervisor import supervise
    from .journal import Journal
    from .models import IST, Context, Order, instrument

    try:
        order = Order(instrument(instrument_id), side.upper(), product.upper(), quantity, price, stop_loss)
        now = datetime.now(IST)
        ctx = Context(now=now, trades_today=Journal(_journal_dir()).trades_today(now))
        return supervise(order, ctx).as_dict()
    except ValueError as err:
        return {"error": str(err)}


@mcp.tool()
def weekly_review() -> dict:
    """The trader's weekly review from their journal: trades, charges, overrides and the costliest pattern."""
    from datetime import datetime

    from .journal import Journal
    from .models import IST
    from .review import weekly_review as review

    return review(Journal(_journal_dir()), datetime.now(IST).date())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
