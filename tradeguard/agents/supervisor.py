"""The Supervisor Agent (#18): reads the four reports and gives the verdict, one action and the reason.

It runs the four specialists in parallel, then decides. The guardrail makes sure its decision is never
looser than the code's: Clear / Warning / Blocked, Cancel / Resize / OK, and the reason in rupees.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from ..guardrail import Decision, enforce
from ..models import Context, Order
from ..order_check import OrderCheck, check_order
from . import AGENTS, AgentReport, claude, order_brief, prompt, run_agent


@dataclass
class Supervision:
    baseline: OrderCheck
    reports: list[AgentReport]
    decision: Decision
    source: str  # "code" or "claude"

    def as_dict(self) -> dict:
        b, o = self.baseline, self.baseline.order
        return {
            "order": {
                "instrument": o.instrument.name,
                "side": o.side,
                "product": o.product,
                "quantity": o.quantity,
                "units": o.units,
                "price": o.price,
                "stop_loss": o.stop_loss,
            },
            "verdict": self.decision.verdict,
            "action": self.decision.action,
            "resize_to": self.decision.resize_to,
            "reason": self.decision.reason,
            "risk": b.risk,
            "charges": b.charges.total,
            "max_quantity": b.max_quantity,
            "reports": [r.as_dict() for r in self.reports],
            "guardrail_corrections": self.decision.corrections,
            "decided_by": self.source,
            "reminder": "TradeGuard only checks. It never places orders: you decide.",
        }


def supervise(order: Order, ctx: Context, client=None) -> Supervision:
    baseline = check_order(order, ctx)
    with ThreadPoolExecutor(max_workers=len(AGENTS)) as pool:
        reports = list(pool.map(lambda agent: run_agent(agent, baseline, client), AGENTS))
    proposal: dict = {"levels": {c["name"]: c["level"] for r in reports for c in r.checks}}
    source = "code"
    if client is not None:
        brief = (
            order_brief(baseline)
            + "\n\nCode's verdict: "
            + json.dumps(
                {
                    "verdict": baseline.verdict,
                    "action": baseline.action,
                    "resize_to": baseline.resize_to,
                    "max_quantity": baseline.max_quantity,
                }
            )
            + "\n\nThe four reports:\n"
            + json.dumps([r.as_dict() for r in reports], ensure_ascii=False)
        )
        try:
            answer = claude.ask(client, prompt("supervisor", shared=False), brief, effort="medium")
            proposal |= {k: answer[k] for k in ("verdict", "action", "resize_to", "reason") if k in answer}
            source = "claude"
        except claude.ClaudeUnavailable as err:
            proposal["reason"] = baseline.reason
            reports[0].corrections.append(f"Supervisor fell back to the code: {err}")
    return Supervision(baseline, reports, enforce(baseline, proposal), source)
