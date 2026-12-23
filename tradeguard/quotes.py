"""Delayed market prices for display. One free public source, read-only, about 15 minutes late.

This is only a number shown next to the trader's own price box. It never feeds a rule check (checks use
the price the trader types) and it is never a recommendation. If the source fails, we say so and nothing breaks.
"""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.request
from datetime import datetime

from .engine import IST

SOURCE = "Yahoo Finance (free, about 15 minutes delayed)"
INDEX = {"NIFTY": "^NSEI", "BANKNIFTY": "^NSEBANK", "SENSEX": "^BSESN"}
_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}?range=1d&interval=1d"
_OK = re.compile(r"[A-Z0-9&-]{1,20}")


def _http(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=4) as r:  # noqa: S310 (fixed https host)
        return json.load(r)


class Quotes:
    def __init__(self, fetch=_http, clock=time.time, ttl: float = 30.0):
        self._fetch, self._clock, self._ttl = fetch, clock, ttl
        self._cache: dict[str, tuple[float, dict | None]] = {}
        self._lock = threading.Lock()

    def get(self, symbol: str) -> dict | None:
        sym = symbol.strip().upper()
        if not _OK.fullmatch(sym):
            return None
        now = self._clock()
        with self._lock:
            hit = self._cache.get(sym)
            if hit and now - hit[0] < self._ttl:
                return hit[1]
        q = self._load(sym)
        with self._lock:
            self._cache[sym] = (now, q)
            if len(self._cache) > 500:
                self._cache.clear()
        return q

    def _load(self, sym: str) -> dict | None:
        try:
            m = self._fetch(_URL.format(INDEX.get(sym) or sym + ".NS"))["chart"]["result"][0]["meta"]
            price, when = float(m["regularMarketPrice"]), int(m["regularMarketTime"])
        except Exception:  # noqa: BLE001 (any failure means "no live price", never an error page)
            return None
        prev = m.get("chartPreviousClose") or m.get("previousClose")
        return {"symbol": sym, "price": round(price, 2), "prev_close": round(float(prev), 2) if prev else None,
                "as_of": datetime.fromtimestamp(when, IST).isoformat(timespec="seconds"),
                "delayed": True, "source": SOURCE}
