"""The trader's journal on disk: their own rules, the trades they say they placed, and the audit log.

One SQLite file, one row set per user. TradeGuard never sends an order anywhere: a "trade" here is a note
the trader makes that they placed an order in their own broker app.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, fields, replace
from datetime import date, datetime
from pathlib import Path

from .engine import IST
from .precheck import Rules, TradeRecord

RULE_FIELDS = {f.name for f in fields(Rules)}
SCHEMA = """
CREATE TABLE IF NOT EXISTS rules (user TEXT PRIMARY KEY, json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trades (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user TEXT NOT NULL, opened_at TEXT NOT NULL, closed_at TEXT,
  name TEXT NOT NULL, segment TEXT NOT NULL, product TEXT NOT NULL, side TEXT NOT NULL, qty INTEGER NOT NULL,
  risk REAL NOT NULL, charges REAL NOT NULL, margin REAL NOT NULL, pnl REAL NOT NULL DEFAULT 0,
  open INTEGER NOT NULL DEFAULT 1, flags TEXT NOT NULL DEFAULT '[]', overridden INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS trades_user ON trades (user, opened_at);
CREATE TABLE IF NOT EXISTS audit (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user TEXT NOT NULL, at TEXT NOT NULL, level TEXT NOT NULL,
  request TEXT NOT NULL, result TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS audit_user ON audit (user, id);
"""


class Journal:
    def __init__(self, path: Path | str):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._mem = sqlite3.connect(":memory:", check_same_thread=False) if self.path == ":memory:" else None
        with self._db() as db:
            db.executescript(SCHEMA)

    def _db(self) -> sqlite3.Connection:
        if self._mem is not None:
            return self._mem
        db = sqlite3.connect(self.path, timeout=10)
        db.execute("PRAGMA journal_mode=WAL")
        return db

    # --- rules ---------------------------------------------------------------------------------------
    def rules(self, user: str) -> Rules:
        with self._db() as db:
            row = db.execute("SELECT json FROM rules WHERE user=?", (user,)).fetchone()
        saved = json.loads(row[0]) if row else {}
        return Rules(**{k: v for k, v in saved.items() if k in RULE_FIELDS})

    def set_rules(self, user: str, changes: dict) -> Rules:
        unknown = sorted(set(changes) - RULE_FIELDS)
        if unknown:
            raise ValueError(f"Unknown rule(s): {', '.join(unknown)}. Rules are: {', '.join(sorted(RULE_FIELDS))}.")
        rules = replace(self.rules(user), **changes)  # Rules validates itself
        with self._db() as db:
            db.execute("INSERT INTO rules VALUES (?, ?) ON CONFLICT(user) DO UPDATE SET json=excluded.json",
                       (user, json.dumps(asdict(rules))))
        return rules

    # --- trades --------------------------------------------------------------------------------------
    @staticmethod
    def _trade(r: tuple) -> TradeRecord:
        (id_, opened, closed, name, seg, prod, side, qty, risk, chg, margin, pnl, is_open, flags, ovr) = r
        return TradeRecord(datetime.fromisoformat(opened), name, seg, prod, side, qty, risk, chg, margin, pnl,
                           bool(is_open), datetime.fromisoformat(closed) if closed else None, tuple(json.loads(flags)),
                           bool(ovr), id_)

    _COLS = "id, opened_at, closed_at, name, segment, product, side, qty, risk, charges, margin, pnl, open, flags, overridden"

    def trades(self, user: str, since: date | None = None) -> list[TradeRecord]:
        sql, args = f"SELECT {self._COLS} FROM trades WHERE user=?", [user]
        if since:
            sql += " AND opened_at >= ?"
            args.append(datetime(since.year, since.month, since.day, tzinfo=IST).isoformat())
        with self._db() as db:
            rows = db.execute(sql + " ORDER BY opened_at, id", args).fetchall()
        return [self._trade(r) for r in rows]

    def add_trade(self, user: str, t: TradeRecord) -> int:
        with self._db() as db:
            cur = db.execute(
                "INSERT INTO trades (user, opened_at, name, segment, product, side, qty, risk, charges, margin, flags,"
                " overridden) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (user, t.opened_at.isoformat(), t.name, t.segment, t.product, t.side, t.qty, t.risk, t.charges,
                 t.margin, json.dumps(list(t.flags)), int(t.overridden)))
            return int(cur.lastrowid)

    def close_trade(self, user: str, trade_id: int, pnl: float, when: datetime) -> bool:
        with self._db() as db:
            cur = db.execute("UPDATE trades SET open=0, pnl=?, closed_at=? WHERE id=? AND user=? AND open=1",
                             (pnl, when.isoformat(), trade_id, user))
            return cur.rowcount == 1

    # --- audit log -----------------------------------------------------------------------------------
    def log_check(self, user: str, at: datetime, level: str, request: dict, result: dict) -> int:
        with self._db() as db:
            cur = db.execute("INSERT INTO audit (user, at, level, request, result) VALUES (?,?,?,?,?)",
                             (user, at.isoformat(), level, json.dumps(request, ensure_ascii=False),
                              json.dumps(result, ensure_ascii=False)))
            return int(cur.lastrowid)

    def audit(self, user: str, limit: int = 20) -> list[dict]:
        with self._db() as db:
            rows = db.execute("SELECT id, at, level, request, result FROM audit WHERE user=? ORDER BY id DESC LIMIT ?",
                              (user, max(1, min(limit, 200)))).fetchall()
        return [{"id": i, "at": at, "level": lv, "request": json.loads(rq), "result": json.loads(rs)}
                for i, at, lv, rq, rs in rows]
