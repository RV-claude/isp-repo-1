"""The journal (#20): every order check, the verdict, the trader's choice (Cancel, Resize, Place
anyway), the charges and, once closed, the result. Stored in journal.db in the trader's data folder.
Nothing leaves the computer.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from .models import IST, TodayTrade

CHOICES = ("Cancel", "Resize", "Place anyway")
PLACED = ("Resize", "Place anyway")


class Journal:
    def __init__(self, data_dir: Path):
        self.path = Path(data_dir) / "journal.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS entries (
                    id INTEGER PRIMARY KEY, at TEXT NOT NULL, instrument TEXT NOT NULL,
                    order_json TEXT NOT NULL, verdict TEXT NOT NULL, action TEXT NOT NULL,
                    choice TEXT NOT NULL, overridden INTEGER NOT NULL, quantity INTEGER NOT NULL,
                    risk REAL NOT NULL, charges REAL NOT NULL, margin REAL NOT NULL,
                    flags TEXT NOT NULL, pnl REAL)"""
            )

    def _db(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def record(self, supervision, choice: str, at: datetime, quantity: int | None = None) -> int:
        """Log a check and the trader's choice. Returns the entry id (use it to log the result later)."""
        if choice not in CHOICES:
            raise ValueError(f"Choice must be one of {', '.join(CHOICES)}.")
        s, d = supervision.as_dict(), supervision.decision
        b = supervision.baseline
        qty = quantity or (d.resize_to if choice == "Resize" else b.order.quantity)
        share = qty / b.order.quantity
        overridden = choice == "Place anyway" and d.verdict != "Clear"
        flags = [name for name, level in d.levels.items() if level in ("warning", "blocked")]
        margin = next(
            (c.numbers.get("margin_required", 0) for c in b.checks["market"] if c.name == "margin"), 0
        )
        with self._db() as db:
            cur = db.execute(
                "INSERT INTO entries (at, instrument, order_json, verdict, action, choice, overridden, "
                "quantity, risk, charges, margin, flags) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    at.isoformat(),
                    b.order.instrument.id,
                    json.dumps(s["order"], ensure_ascii=False),
                    d.verdict,
                    d.action,
                    choice,
                    int(overridden),
                    qty,
                    round(b.risk * share, 2),
                    round(b.charges.total * share, 2),
                    round(margin * share, 2),
                    json.dumps(flags),
                ),
            )
            return cur.lastrowid

    def log_result(self, entry_id: int, pnl: float) -> None:
        """Record the profit or loss (before charges) once the trade is closed."""
        with self._db() as db:
            if db.execute("UPDATE entries SET pnl = ? WHERE id = ?", (pnl, entry_id)).rowcount == 0:
                raise ValueError(f"No journal entry {entry_id}.")

    def entries(self, start: date, end: date) -> list[dict]:
        """Entries from start to end (inclusive), oldest first."""
        with self._db() as db:
            db.row_factory = sqlite3.Row
            rows = db.execute(
                "SELECT * FROM entries WHERE substr(at, 1, 10) BETWEEN ? AND ? ORDER BY at",
                (start.isoformat(), end.isoformat()),
            ).fetchall()
        return [
            {**dict(r), "flags": json.loads(r["flags"]), "overridden": bool(r["overridden"])} for r in rows
        ]

    def trades_today(self, now: datetime) -> tuple[TodayTrade, ...]:
        """Today's placed trades, as the order check needs them."""
        return tuple(
            TodayTrade(
                at=datetime.fromisoformat(e["at"]).astimezone(IST).time(),
                instrument_id=e["instrument"],
                risk=e["risk"],
                charges=e["charges"],
                pnl=e["pnl"],
                margin=e["margin"] if e["pnl"] is None else 0,
                flags=tuple(e["flags"]),
                overridden=e["overridden"],
            )
            for e in self.entries(now.date(), now.date())
            if e["choice"] in PLACED
        )

    def week(self, end: date) -> list[dict]:
        return self.entries(end - timedelta(days=6), end)
