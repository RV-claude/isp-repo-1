"""Run the made-up sample trades through TradeGuard and print each verdict. No real data."""

from __future__ import annotations

import json
import tempfile
from datetime import datetime, timedelta
from importlib.resources import files
from pathlib import Path

from .engine import IST, rupees
from .service import DEFAULT_CAPITAL, TradeGuard

SAMPLES: list[dict] = json.loads(files("tradeguard").joinpath("sample_trades.json").read_text("utf-8"))
DEMO_NOW = datetime(2026, 12, 15, 11, 0, tzinfo=IST)
ICONS = {"OK": "✅", "Warning": "⚠️ ", "Breaks a rule": "⛔"}


def run_sample(sample: dict, data_dir: Path) -> dict:
    """Run one sample in its own data folder, with the clock fixed at DEMO_NOW."""
    tg = TradeGuard(data_dir=data_dir, clock=lambda: DEMO_NOW)
    tg.update_rules(capital=DEFAULT_CAPITAL)
    for trade in sample["closed_today"]:
        closed_at = DEMO_NOW - timedelta(minutes=trade["minutes_ago"])
        tg.log_closed_trade(pnl=trade["pnl"], closed_at=closed_at.isoformat())
    return tg.check(**sample["planned_trade"])


def verdict_card(sample: dict, result: dict) -> str:
    t = sample["planned_trade"]
    stop = f"stop-loss {t['stop_loss']}" if t.get("stop_loss") is not None else "no stop-loss"
    lines = [
        f"{ICONS[result['verdict']]} {result['verdict'].upper()}  ·  {sample['story']}",
        f"   Planned: {t['side']} {t['quantity']} × {t['instrument']} @ {t['entry']}, {stop}",
        f"   Risk {result['risk']}"
        + ("" if result["risk_pct_of_capital"] is None else f" ({result['risk_pct_of_capital']}% of capital)")
        + f" · max loss {result['max_loss']}",
    ]
    lines += [f"   {ICONS[r['level']]} {r['message']}" for r in result["rule_results"] if r["level"] != "OK"]
    return "\n".join(lines)


def main() -> None:
    print(f"TradeGuard v1 demo · capital {rupees(DEFAULT_CAPITAL)} · default rules · made-up trades\n")
    for sample in SAMPLES:
        with tempfile.TemporaryDirectory() as tmp:
            print(verdict_card(sample, run_sample(sample, Path(tmp))), end="\n\n")
    print("TradeGuard checks your own rules. It never recommends trades or places orders: you decide.")


if __name__ == "__main__":
    main()
