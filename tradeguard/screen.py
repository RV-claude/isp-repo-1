"""tradeguard-order: the order check screen (#19).

Shows the verdict and every check, grouped by agent, with three choices: Cancel, Resize or Place anyway.
Nothing is placed by TradeGuard: the choice is written to the journal, and placing the order is up to
the trader in their own broker app.

    tradeguard-order --scenario revenge-trade-on-expiry-tuesday
    tradeguard-order --instrument NIFTY25800CE --side BUY --product NRML --qty 2 --price 60 --sl 40
    tradeguard-order --list
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from . import scenarios
from .agents import claude
from .agents.supervisor import Supervision, supervise
from .calc import inr
from .journal import Journal
from .models import IST, Context, Order, instrument, market_rules

ICON = {"ok": "✅", "info": "ℹ️ ", "warning": "⚠️ ", "blocked": "⛔"}
VERDICT_ICON = {"Clear": "✅", "Warning": "⚠️ ", "Blocked": "⛔"}
NOTHING_PLACED = (
    "Nothing was sent to any broker. TradeGuard never places orders: if you go ahead, it's your call."
)


def parse_args(argv):
    p = argparse.ArgumentParser(
        prog="tradeguard-order", description="Check a planned order before you place it."
    )
    p.add_argument("--scenario", help="run one of the 7 demo scenarios by name")
    p.add_argument("--list", action="store_true", help="list the demo scenarios and sample instruments")
    p.add_argument("--instrument", help="sample instrument id, e.g. NIFTY25800CE (see --list)")
    p.add_argument("--side", choices=["BUY", "SELL"], default="BUY")
    p.add_argument("--product", choices=["CNC", "MIS", "NRML"])
    p.add_argument("--qty", type=int, help="shares, or lots for F&O")
    p.add_argument("--price", type=float)
    p.add_argument("--sl", type=float, help="stop-loss price")
    p.add_argument("--now", help="check as of this time, e.g. 2026-12-15T11:05 (default: now)")
    p.add_argument(
        "--ai", action="store_true", help="let Claude write the agents' explanations (needs a key)"
    )
    p.add_argument("--choice", choices=["cancel", "resize", "place-anyway"], help="answer without asking")
    p.add_argument("--data-dir", type=Path, help="where the journal lives (default ~/.tradeguard)")
    return p.parse_args(argv)


def render(s: Supervision, now: datetime) -> str:
    b, d, o = s.baseline, s.decision, s.baseline.order
    stop = f"stop-loss ₹{o.stop_loss:g}" if o.stop_loss else "no stop-loss"
    unit = f"lot(s) × {o.instrument.lot}" if o.instrument.segment != "EQ" else "shares"
    action = d.action + (f" to {d.resize_to}" if d.action == "Resize" else "")
    lines = [
        f"TradeGuard order check · {now:%a %d %b %Y %H:%M} IST",
        f"{o.side} {o.quantity} {unit} {o.instrument.name} @ ₹{o.price:g} ({o.product}), {stop}",
        f"Money at risk {inr(b.risk)} · charges {inr(b.charges.total, paise=True)}",
        "",
        f"{VERDICT_ICON[d.verdict]} {d.verdict.upper()}  ·  Supervisor: {action}",
        f"   {d.reason}",
        "",
    ]
    for r in s.reports:
        lines.append(f"{ICON[r.level]} {r.agent}: {r.summary}")
        lines += [f"     {ICON[c['level']]} {c['message']}" for c in r.checks]
    if d.corrections:
        lines += ["", "Guardrail: " + "; ".join(d.corrections)]
    return "\n".join(lines)


def choose(s: Supervision, ask: Callable[[str], str], preset: str | None) -> str:
    d = s.decision
    options = {"c": "Cancel", "p": "Place anyway"} | ({"r": "Resize"} if d.resize_to else {})
    if preset:
        choice = {"cancel": "Cancel", "resize": "Resize", "place-anyway": "Place anyway"}[preset]
        if choice not in options.values():
            raise SystemExit("Resize isn't offered for this order.")
    else:
        menu = "[C]ancel" + (f"  [R]esize to {d.resize_to}" if d.resize_to else "") + "  [P]lace anyway"
        while (key := ask(f"\n{menu}: ").strip().lower()[:1]) not in options:
            pass
        choice = options[key]
    if choice == "Place anyway" and d.verdict == "Blocked" and not preset:
        if ask("This order is Blocked. Type 'place anyway' to confirm: ").strip().lower() != "place anyway":
            return "Cancel"
    return choice


def main(argv: list[str] | None = None, ask: Callable[[str], str] = input) -> int:
    args = parse_args(argv)
    if args.list:
        print("Scenarios:\n" + "\n".join(f"  {s['name']}: {s['story']}" for s in scenarios.load()))
        print(
            "Instruments:\n" + "\n".join(f"  {i['id']}: {i['name']}" for i in market_rules()["instruments"])
        )
        return 0
    data_dir = args.data_dir or Path(os.environ.get("TRADEGUARD_DATA_DIR", Path.home() / ".tradeguard"))
    journal = Journal(data_dir)
    if args.scenario:
        found = [s for s in scenarios.load() if s["name"] == args.scenario]
        if not found:
            raise SystemExit(f"No scenario {args.scenario!r}. Use --list.")
        order, ctx = scenarios.order_of(found[0]), scenarios.context_of(found[0])
    else:
        missing = [f for f in ("instrument", "product", "qty", "price") if getattr(args, f) is None]
        if missing:
            raise SystemExit(f"Give --scenario, or all of: {', '.join('--' + m for m in missing)}.")
        now = datetime.fromisoformat(args.now).replace(tzinfo=IST) if args.now else datetime.now(IST)
        order = Order(instrument(args.instrument), args.side, args.product, args.qty, args.price, args.sl)
        ctx = Context(now=now, trades_today=journal.trades_today(now))
    client = None
    if args.ai:
        try:
            client = claude.make_client()
        except claude.ClaudeUnavailable as err:
            print(f"({err} Showing the agents' code reports instead.)")
    result = supervise(order, ctx, client)
    print(render(result, ctx.now))
    choice = choose(result, ask, args.choice)
    entry = journal.record(result, choice, ctx.now)
    print(f"\nYou chose: {choice}. Logged in your journal (entry {entry}). {NOTHING_PLACED}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
