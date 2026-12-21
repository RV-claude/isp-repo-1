"""The same journal as ledger.Journal, kept in the trader's own Supabase project instead of a local file.

Each call uses the trader's own login token, so Supabase's row-level security (see docs/supabase.sql) only ever
shows a trader their own rows. The server needs no secret key: only the public key and the trader's token.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, replace
from datetime import date, datetime

from .engine import IST
from .ledger import RULE_FIELDS
from .precheck import Rules, TradeRecord


class StoreError(Exception):
    """Supabase could not read or save. The message is safe to show; details go to the server log."""


class Caller(str):
    """A signed-in trader: the user id (a plain string everywhere else) plus the token Supabase needs."""

    token: str

    def __new__(cls, user_id: str, token: str):
        self = super().__new__(cls, user_id)
        self.token = token
        return self


def _http(method: str, url: str, headers: dict, body: bytes | None) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:  # noqa: S310 (https URL from our own config)
            return r.status, r.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        raise StoreError("Could not reach the data store. Try again in a moment.") from err


class SupabaseJournal:
    def __init__(self, url: str, anon_key: str, http=_http):
        self.base, self.key, self.http = url.rstrip("/") + "/rest/v1/", anon_key, http

    def _req(self, user: str, method: str, table: str, query: dict | list | None = None, body=None,
             prefer: str = "return=representation"):
        token = getattr(user, "token", "")
        if not token:
            raise StoreError("Log in first.")
        url = self.base + table + ("?" + urllib.parse.urlencode(query) if query else "")
        headers = {"apikey": self.key, "Authorization": f"Bearer {token}", "Content-Type": "application/json",
                   "Prefer": prefer}
        status, out = self.http(method, url, headers, json.dumps(body).encode() if body is not None else None)
        if status >= 300:
            print(f"[tradeguard] supabase {method} {table}: {status} {out[:300]!r}")
            try:
                code = json.loads(out).get("code", "")
            except (ValueError, AttributeError):
                code = ""
            hint = " The owner must run docs/supabase.sql in Supabase first." if status in (401, 403, 404) else ""
            raise StoreError(f"Could not use the data store (Supabase said {status} {code}).".replace("  ", " ") + hint)
        return json.loads(out) if out else []

    # --- rules ---------------------------------------------------------------------------------------
    def rules(self, user: str) -> Rules:
        rows = self._req(user, "GET", "tg_rules", {"select": "rules"})
        saved = rows[0]["rules"] if rows else {}
        return Rules(**{k: v for k, v in saved.items() if k in RULE_FIELDS})

    def set_rules(self, user: str, changes: dict) -> Rules:
        unknown = sorted(set(changes) - RULE_FIELDS)
        if unknown:
            raise ValueError(f"Unknown rule(s): {', '.join(unknown)}. Rules are: {', '.join(sorted(RULE_FIELDS))}.")
        rules = replace(self.rules(user), **changes)  # Rules validates itself
        self._req(user, "POST", "tg_rules", {"on_conflict": "user_id"}, {"user_id": str(user), "rules": asdict(rules)},
                  "resolution=merge-duplicates,return=minimal")
        return rules

    # --- trades --------------------------------------------------------------------------------------
    @staticmethod
    def _trade(r: dict) -> TradeRecord:
        when = lambda s: datetime.fromisoformat(s).astimezone(IST)  # noqa: E731 (Supabase answers in UTC)
        return TradeRecord(when(r["opened_at"]), r["name"], r["segment"], r["product"], r["side"], r["qty"], r["risk"],
                           r["charges"], r["margin"], r["pnl"], bool(r["open"]),
                           when(r["closed_at"]) if r["closed_at"] else None, tuple(r["flags"]), bool(r["overridden"]),
                           r["id"])

    def trades(self, user: str, since: date | None = None) -> list[TradeRecord]:
        q = [("select", "*"), ("order", "opened_at.asc,id.asc")]
        if since:
            q.append(("opened_at", "gte." + datetime(since.year, since.month, since.day, tzinfo=IST).isoformat()))
        return [self._trade(r) for r in self._req(user, "GET", "tg_trades", q)]

    def add_trade(self, user: str, t: TradeRecord) -> int:
        row = {"user_id": str(user), "opened_at": t.opened_at.isoformat(), "name": t.name, "segment": t.segment,
               "product": t.product, "side": t.side, "qty": t.qty, "risk": t.risk, "charges": t.charges,
               "margin": t.margin, "flags": list(t.flags), "overridden": t.overridden}
        return int(self._req(user, "POST", "tg_trades", body=row)[0]["id"])

    def close_trade(self, user: str, trade_id: int, pnl: float, when: datetime) -> bool:
        rows = self._req(user, "PATCH", "tg_trades", {"id": f"eq.{int(trade_id)}", "open": "eq.true"},
                         {"open": False, "pnl": pnl, "closed_at": when.isoformat()})
        return len(rows) == 1

    # --- audit log -----------------------------------------------------------------------------------
    def log_check(self, user: str, at: datetime, level: str, request: dict, result: dict) -> int:
        row = {"user_id": str(user), "at": at.isoformat(), "level": level, "request": request, "result": result}
        return int(self._req(user, "POST", "tg_audit", body=row)[0]["id"])

    def audit(self, user: str, limit: int = 20) -> list[dict]:
        rows = self._req(user, "GET", "tg_audit", {"select": "*", "order": "id.desc", "limit": max(1, min(limit, 200))})
        return [{"id": r["id"], "at": r["at"], "level": r["level"], "request": r["request"], "result": r["result"]}
                for r in rows]
