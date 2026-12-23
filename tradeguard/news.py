"""Recent headlines for the stock in a planned trade, so the trader sees what is going on before placing it.

Headlines are shown as written, with source and date. Nothing here says what to buy or sell: a headline that
gives advice (ratings, targets, "stocks to buy") is dropped, and an event headline (results, a probe, a merger)
only raises a heads-up. A heads-up never changes the verdict, which comes from the trader's own rules.
"""

from __future__ import annotations

import re
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

from .engine import IST

SOURCE = "Google News (free feed, headlines only)"
_URL = "https://news.google.com/rss/search?q={}&hl=en-IN&gl=IN&ceid=IN:en"
_OK = re.compile(r"[A-Z0-9&-]{1,20}")
# Third-party advice is not ours to show.
ADVICE = re.compile(
    r"\b(buy|sell|hold|accumulate|target|ratings?|upgrade[sd]?|downgrade[sd]?|recommend\w*|outperform|underperform|"
    r"stocks? to (buy|watch)|picks?|multibagger|bullish|bearish|undervalued|overvalued|analysts?|brokerages?)\b",
    re.I,
)
# Events that can move a price against a stop. This only decides whether to show a heads-up.
EVENT = re.compile(r"\b(results?|earnings|quarterly|q[1-4]|sebi|probe|fraud|raid|default|insolvency|resign\w*|merger|"
                   r"acquisition|demerger|block deal|penalty|fine[sd]?|lawsuit|ban(ned)?|suspend\w*|halt\w*|"
                   r"dividend|bonus|split|rights issue|ed |cbi)\b", re.I)
# Price-page listings are not news.
LISTING = re.compile(r"\b(share price|stock price|price today|market cap|quote|live updates?)\b", re.I)
GROUPS = {"tata", "adani", "bajaj", "mahindra", "hdfc", "icici", "bharat", "state", "larsen", "aditya", "birla", "jsw",
          "power", "oil", "punjab"}
MAX_AGE_DAYS = 3


def _http(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=4) as r:  # noqa: S310 (fixed https host)
        return r.read(400_000).decode("utf-8", "replace")


def parse(xml: str, now: float, limit: int = 5, names: tuple[str, ...] = ()) -> list[dict]:
    if "<!DOCTYPE" in xml or "<!ENTITY" in xml:  # no entity tricks from a feed
        return []
    out = []
    for it in ET.fromstring(xml).iter("item"):
        title, when = (it.findtext("title") or "").strip(), it.findtext("pubDate")
        if not title or not when:
            continue
        ts = parsedate_to_datetime(when)
        if now - ts.timestamp() > MAX_AGE_DAYS * 86400:
            continue
        head, _, src = title.rpartition(" - ")
        head, src = (head or title).strip(), (src if head else "").strip()
        if ADVICE.search(head) or LISTING.search(head):
            continue
        if names and not any(re.search(rf"\b{re.escape(n)}\b", head, re.I) for n in names):
            continue  # must actually name the stock
        out.append({"headline": head, "source": src, "when": ts.astimezone(IST).strftime("%d %b %H:%M"),
                    "event": bool(EVENT.search(head))})
        if len(out) >= limit:
            break
    return out


class News:
    def __init__(self, fetch=_http, clock=time.time, ttl: float = 600.0):
        self._fetch, self._clock, self._ttl = fetch, clock, ttl
        self._cache: dict[str, tuple[float, list[dict] | None]] = {}
        self._lock = threading.Lock()

    def get(self, symbol: str, name: str = "") -> list[dict] | None:
        """Headlines, [] if none, None if the feed could not be read."""
        sym = symbol.strip().upper()
        if not _OK.fullmatch(sym):
            return None
        now = self._clock()
        with self._lock:
            hit = self._cache.get(sym)
            if hit and now - hit[0] < self._ttl:
                return hit[1]
        try:
            who = re.sub(r"\s+(ltd|limited|inc)\.?$", "", (name or sym).strip(), flags=re.I)
            q = urllib.parse.quote_plus(f"{who} share NSE when:3d")
            first = who.split()[0]
            # a group name alone ('Tata') would match other companies, so those need the full name
            names = tuple({sym, who} | (set() if first.lower() in GROUPS else {first}))
            items: list[dict] | None = parse(self._fetch(_URL.format(q)), now, names=names)
        except Exception:  # noqa: BLE001 (any failure means "no news", never an error page)
            items = None
        with self._lock:
            stamp = now if items is not None else now - self._ttl + 60  # retry a failed read after a minute
            self._cache[sym] = (stamp, items)
            if len(self._cache) > 300:
                self._cache.clear()
        return items
