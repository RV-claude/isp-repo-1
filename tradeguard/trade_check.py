"""Check a trader's Planned trade: the one use case behind the web API.

Everything that is not HTTP lives here: reading the request's trade, running the rules engine and the agent
team, and writing the Check log. Delivery (api.py) only does routing, login, limits and JSON, so every
entry point checks and logs a trade the same way. The JSON field is still called `order` (site/app.html);
in GLOSSARY terms it is a Planned trade. This is separate from order_check.py, which candidate 1 of the
architecture review will fold in.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime

from . import team
from .engine import IST
from .ledger import Journal
from .llm import AnthropicClient
from .market import Market
from .precheck import Order, Report, Rules, TradeRecord, check, record_for

DISCLAIMER = ("TradeGuard is a student project. It checks a trade you already planned against your own rules. "
              "It is not investment advice, never recommends what to buy or sell, and cannot place orders: you decide.")


class BadRequest(ValueError):
    """The caller's input is wrong; the message is safe to show to them."""


@dataclass(frozen=True)
class Account:
    """What a check needs to know about the trader: their Rule set, today's trades and the time."""

    rules: Rules
    trades: list[TradeRecord]
    now: datetime


def number(body: dict, key: str, required: bool = True):
    v = body.get(key)
    if v is None or v == "":
        if required:
            raise BadRequest(f"{key} is required.")
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise BadRequest(f"{key} must be a number.")
    return v


def _text(body: dict, key: str, default: str | None = None) -> str:
    v = body.get(key, default)
    if not isinstance(v, str) or not v.strip():
        raise BadRequest(f"{key} is required.")
    return v.strip().upper()


class TradeCheck:
    def __init__(self, market: Market, journal: Journal, llm: AnthropicClient | None, news=None):
        self.market, self.journal, self.llm, self.news = market, journal, llm, news

    def account(self, user: str, now: datetime) -> Account:
        return Account(self.journal.rules(user), self.journal.trades(user), now)

    def planned_trade(self, spec: object, now: datetime) -> Order:
        if not isinstance(spec, dict):
            raise BadRequest("order is required.")
        seg = _text(spec, "segment")
        if seg not in ("EQ", "FUT", "OPT"):
            raise BadRequest("segment must be EQ, FUT or OPT.")
        sym = _text(spec, "symbol")
        if seg == "EQ":
            inst = self.market.equity(sym)
        else:
            try:
                expiry = date.fromisoformat(str(spec.get("expiry")))
            except ValueError as err:
                raise BadRequest("expiry must be a date like 2026-12-29.") from err
            if expiry < now.astimezone(IST).date():
                raise BadRequest("That contract has already expired.")
            opt = spec.get("option_type")
            inst = self.market.derivative(sym, seg, expiry, number(spec, "strike", False),
                                          opt.upper() if isinstance(opt, str) else None)
        return Order(inst, _text(spec, "side"), _text(spec, "product"), number(spec, "quantity"),
                     number(spec, "price"), number(spec, "stop_loss", False), _text(spec, "exchange", inst.exchange))

    def check(self, user: str, spec: object, account: Account, with_team: bool = True, preview: bool = False) -> dict:
        """preview=True is for live as-you-type checks: engine wording, and nothing is written to the check log."""
        report = check(self.planned_trade(spec, account.now), account.rules, account.trades, account.now, self.market)
        out = report_view(report)
        out["data_as_of"] = self.market.as_of
        if with_team:
            inst = report.order.instrument
            # Headlines only on a real check (not on every keystroke), and only when a news source is set up.
            news = self.news.get(inst.underlying or inst.id, inst.name if inst.segment == "EQ" else "") if self.news and not preview else False
            out["team"] = team.run_team(report, account.rules, account.trades, self.market, None if preview else self.llm, news).as_dict()
        out["disclaimer"] = DISCLAIMER
        if not preview:
            out["audit_id"] = self.journal.log_check(user, account.now, report.level, spec,
                                                     {k: out[k] for k in ("level", "risk", "safe_qty", "checks")})
        return out

    def note_placed(self, user: str, spec: object, account: Account) -> dict:
        """The trader says they placed this order in their own broker app. Re-check it, then note it."""
        report = check(self.planned_trade(spec, account.now), account.rules, account.trades, account.now, self.market)
        rec = record_for(report, account.now)
        return {"id": self.journal.add_trade(user, rec), "flags": list(rec.flags), "overridden": rec.overridden,
                "level": report.level}


def report_view(r: Report) -> dict:
    o, I, c = r.order, r.order.instrument, r.charges
    return {
        "checked_at": r.now.isoformat() if r.now else None,
        "instrument": {"id": I.id, "name": I.name, "segment": I.segment, "exchange": I.exchange, "lot": I.lot,
                       "series": I.series, "last_close": I.ref_price, "band_pct": I.band_pct, "in_fno_ban": I.banned},
        "order": {"side": o.side, "product": o.product, "quantity": o.qty, "price": o.price, "stop_loss": o.stop_loss,
                  "units": o.units},
        "level": r.level,
        "risk": round(r.risk, 2), "risk_assumption": r.assumed or None, "exposure": round(r.value, 2),
        "margin_required": round(r.margin_required, 2), "margin_free": round(r.margin_free, 2),
        "loss_today": round(r.loss_today, 2), "safe_qty": r.safe_qty,
        "charges": {k: round(v, 2) for k, v in asdict(c).items()},
        "checks": [{"group": k.group, "level": k.level, "name": k.name, "text": k.text, "flag": k.flag}
                   for k in r.checks],
    }
