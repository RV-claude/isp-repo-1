"""Instruments, lot sizes, price bands, the F&O ban list and the exchange clock. No network here."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from .engine import IST

SEGMENTS = ("EQ", "FUT", "OPT")
EQ_PRODUCTS, FNO_PRODUCTS = ("CNC", "MIS"), ("NRML", "MIS")
T2T_SERIES = ("BE", "BZ")
# Index options and futures that are not in the NSE files. SENSEX trades on BSE; check the lot size
# against the latest BSE circular before relying on it.
BSE_INDEX = {"SENSEX": {"name": "SENSEX (BSE)", "lot": 20}}
WEEKLY_EXPIRY_WEEKDAY = {"NIFTY": 1, "SENSEX": 3}  # Tuesday for NIFTY, Thursday for SENSEX (Monday is 0)
# Exchange holidays on weekdays. Only dates confirmed from NSE's circular belong here: add the rest
# of the year from https://www.nseindia.com/resources/exchange-communication-holidays before launch.
HOLIDAYS = {date(2026, 12, 25): "Christmas"}


@dataclass(frozen=True)
class Instrument:
    id: str
    name: str
    segment: str  # EQ, FUT or OPT
    exchange: str  # NSE or BSE
    lot: int
    ref_price: float | None  # last close, used for the price band only
    series: str | None = None
    band_pct: float | None = None  # None: the exchange sets no band
    banned: bool = False
    underlying: str | None = None
    expiry: date | None = None
    weekly: bool = False

    def expires_on(self, day: date) -> bool:
        return self.segment != "EQ" and self.expiry == day


class UnknownInstrument(ValueError):
    pass


class Market:
    def __init__(self, snapshot: dict, holidays: dict[date, str] | None = None):
        self.s = snapshot
        self.as_of = snapshot["as_of"]
        self.holidays = HOLIDAYS if holidays is None else holidays
        self._ban = set(snapshot.get("ban", []))

    # --- lookup ------------------------------------------------------------
    def search(self, query: str, limit: int = 12) -> list[dict]:
        q = query.strip().lower()
        if not q:
            return []
        out = []
        for sym, r in self.s["eq"].items():
            if sym.lower().startswith(q) or q in r["name"].lower():
                out.append((0 if sym.lower().startswith(q) else 1, sym))
        ranked = [sym for _, sym in sorted(out)][:limit]
        res = [{"symbol": s, "name": self.s["eq"][s]["name"], "fno": s in self.s["fo"]} for s in ranked]
        for sym, r in {**self.s["fo"], **{k: {"name": v["name"]} for k, v in BSE_INDEX.items()}}.items():
            if q in sym.lower() and sym not in ranked and len(res) < limit:
                res.append({"symbol": sym, "name": r["name"], "fno": True})
        return res[:limit]

    def quotes(self, symbols: list[str], limit: int = 20) -> list[dict]:
        """Reference closes (end-of-day) for a watchlist. Unknown symbols are skipped."""
        out = []
        for sym in [x.strip().upper() for x in symbols if x.strip()][:limit]:
            r, px = self.s["eq"].get(sym), self.s["close"].get(sym)
            if r:
                out.append({"symbol": sym, "name": r["name"], "last_close": px[1] if px else None, "fno": sym in self.s["fo"]})
        return out

    def is_fno(self, symbol: str) -> bool:
        return symbol in self.s["fo"] or symbol in BSE_INDEX

    def equity(self, symbol: str) -> Instrument:
        sym = symbol.strip().upper()
        r = self.s["eq"].get(sym)
        if not r:
            raise UnknownInstrument(
                f"No NSE-listed share matches {symbol!r}. BSE-only companies are not in the NSE list."
            )
        px = self.s["close"].get(sym)
        return Instrument(sym, f"{sym} · {r['name']}", "EQ", "NSE", r["lot"] or 1, px[1] if px else None,
                          r["series"], r.get("band"), False)

    def lot_size(self, underlying: str, expiry: date) -> int:
        if underlying in BSE_INDEX:
            return BSE_INDEX[underlying]["lot"]
        row = self.s["fo"].get(underlying)
        if not row:
            raise UnknownInstrument(f"{underlying!r} is not an NSE F&O underlying.")
        key = f"{expiry.strftime('%b').upper()}-{expiry.strftime('%y')}"
        months = self.s["months"]
        if key in months and row["lots"][months.index(key)]:
            return row["lots"][months.index(key)]
        return next((x for x in row["lots"] if x), 1)

    def derivative(self, underlying: str, kind: str, expiry: date, strike: float | None = None,
                   option_type: str | None = None, price: float | None = None) -> Instrument:
        u = underlying.strip().upper()
        if not self.is_fno(u):
            raise UnknownInstrument(f"{underlying!r} is not an F&O underlying.")
        if kind not in ("FUT", "OPT"):
            raise ValueError("Derivative kind must be FUT or OPT.")
        if kind == "OPT" and (not strike or strike <= 0 or option_type not in ("CE", "PE")):
            raise ValueError("An option needs a strike above zero and a type, CE or PE.")
        lot = self.lot_size(u, expiry)
        exch = "BSE" if u in BSE_INDEX else "NSE"
        label = f"{u} {expiry.strftime('%d %b %Y')}" + (f" {strike:g} {option_type}" if kind == "OPT" else " futures")
        weekly = kind == "OPT" and u in WEEKLY_EXPIRY_WEEKDAY and expiry.weekday() == WEEKLY_EXPIRY_WEEKDAY[u]
        ident = f"{kind}|{u}|{expiry.isoformat()}" + (f"|{strike:g}|{option_type}" if kind == "OPT" else "")
        return Instrument(ident, label, kind, exch, lot, None, None, None, u in self._ban, u, expiry, weekly)

    def index_close(self, name: str) -> tuple[float, float] | None:
        v = self.s["idx"].get(name)
        return (v[0], v[1]) if v else None

    # --- the exchange clock ------------------------------------------------
    def session(self, now: datetime) -> tuple[str, str, str]:
        """(state, level, text). state: Closed, Pre-open, Open or Post-close. level: ok, warn or bad."""
        t = now.astimezone(IST)
        if t.date() in self.holidays:
            return "Closed", "bad", f"Exchange holiday ({self.holidays[t.date()]}). NSE and BSE are shut all day"
        if t.weekday() >= 5:
            return "Closed", "bad", "Weekend: NSE and BSE are closed"
        m = t.hour * 60 + t.minute
        if m < 540:
            return "Closed", "bad", "Pre-open starts 09:00"
        if m < 555:
            return "Pre-open", "warn", "Pre-open session 09:00–09:15: only limit orders, matched at 09:08"
        if m < 930:
            return "Open", "ok", "Normal market 09:15–15:30"
        if m < 960:
            return ("Post-close", "warn", "Normal market closed at 15:30. Cash market only: orders at the closing price "
                    "until 16:00. Futures and options are closed")
        return "Closed", "bad", "Market closed for the day (cash market closed at 16:00)"

    def expiring_today(self, now: datetime) -> str:
        d = now.astimezone(IST).weekday()
        if d == 1:
            return "NIFTY weekly options expire today (NSE)"
        if d == 3:
            return "SENSEX weekly options expire today (BSE)"
        return "No index expiry today. NIFTY weekly expires on Tuesday, SENSEX weekly on Thursday"


def last_trading_expiry(year: int, month: int) -> date:
    """Monthly F&O expiry: the last Tuesday of the month (it moves earlier on an exchange holiday)."""
    d = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    while d.weekday() != 1:
        d -= timedelta(days=1)
    return d


def at(day: date, hh: int, mm: int = 0) -> datetime:
    return datetime.combine(day, time(hh, mm), tzinfo=IST)
