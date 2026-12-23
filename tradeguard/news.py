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

SOURCE = "Trusted outlets' own news feeds"
# Each outlet's own public feed: read once every ten minutes for every stock, so nothing is throttled per search.
# Only add a feed here after opening it and seeing fresh, readable headlines.
OUTLET_FEEDS = (
    ("Business Standard", "https://www.business-standard.com/rss/markets-106.rss"),
    ("Business Standard", "https://www.business-standard.com/rss/companies-101.rss"),
)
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
                   r"dividend|bonus|split|rights issue|ed |cbi|gst demand|tax demand|show.cause|nclt|stake sale|"
                   r"promoter|pledge|buyback)\b", re.I)
# Price-page listings are not news.
LISTING = re.compile(r"\b(share price|stock price|price today|market cap|quote|live updates?)\b", re.I)
GROUPS = {"tata", "adani", "bajaj", "mahindra", "hdfc", "icici", "bharat", "state", "larsen", "aditya", "birla", "jsw",
          "power", "oil", "punjab"}
# Only these publishers are shown. Established business press, wire services and official bodies. Everything else
# (price pages, blogs, stock-screener sites, aggregators) is dropped, however well it matches. Edit with care: a
# short list that you would quote in front of a teacher is better than a long one.
TRUSTED = (
    "reuters.com", "bloomberg.com", "moneycontrol.com", "economictimes.indiatimes.com", "timesofindia.indiatimes.com",
    "business-standard.com", "livemint.com", "financialexpress.com", "thehindubusinessline.com", "thehindu.com",
    "cnbctv18.com", "ndtvprofit.com", "ndtv.com", "hindustantimes.com", "indianexpress.com", "businesstoday.in",
    "nseindia.com", "bseindia.com", "sebi.gov.in", "rbi.org.in", "pib.gov.in",
)
MAX_AGE_DAYS = 3


def _http(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=4) as r:  # noqa: S310 (fixed https host)
        return r.read(400_000).decode("utf-8", "replace")


def trusted(url: str) -> bool:
    host = urllib.parse.urlparse(url).hostname or ""
    return any(host == d or host.endswith("." + d) for d in TRUSTED)


_WORDS = re.compile(r"[a-z0-9]+")


def _same_story(a: str, b: str) -> bool:
    x, y = set(_WORDS.findall(a.lower())), set(_WORDS.findall(b.lower()))
    return bool(x and y) and len(x & y) / len(x | y) >= 0.5


def _entries_google(xml: str, now: float) -> list[dict]:
    """Search-feed items whose publisher is on the trusted list. The feed puts ' - Publisher' after each title."""
    out = []
    for it in ET.fromstring(xml).iter("item"):
        title, when, src = (it.findtext("title") or "").strip(), it.findtext("pubDate"), it.find("source")
        if not title or not when or src is None or not trusted(src.get("url") or ""):
            continue
        head, _, tail = title.rpartition(" - ")
        out.append({"head": head.strip() if head and len(tail) <= 40 else title, "source": (src.text or "").strip(),
                    "ts": parsedate_to_datetime(when)})
    return [e for e in out if now - e["ts"].timestamp() <= MAX_AGE_DAYS * 86400]


def _entries_outlet(xml: str, publisher: str, now: float) -> list[dict]:
    """An outlet's own feed: the publisher is known, so no filtering by name is needed."""
    out = []
    for it in ET.fromstring(xml).iter("item"):
        title, when = (it.findtext("title") or "").strip(), it.findtext("pubDate")
        if title and when:
            out.append({"head": title, "source": publisher, "ts": parsedate_to_datetime(when)})
    return [e for e in out if now - e["ts"].timestamp() <= MAX_AGE_DAYS * 86400]


def select(entries: list[dict], names: tuple[str, ...] = (), limit: int = 5) -> list[dict]:
    """Newest first. Drops advice and price-page listings, keeps headlines that name the stock, merges repeats."""
    out: list[dict] = []
    for e in sorted(entries, key=lambda x: x["ts"], reverse=True):
        head = e["head"]
        if ADVICE.search(head) or LISTING.search(head):
            continue
        if names and not any(re.search(rf"\b{re.escape(n)}\b", head, re.I) for n in names):
            continue  # must actually name the stock
        twin = next((o for o in out if _same_story(o["headline"], head)), None)
        if twin:
            if e["source"] and e["source"] != twin["source"] and e["source"] not in twin["also"]:
                twin["also"].append(e["source"])
            continue
        when = e["ts"].astimezone(IST).strftime("%d %b %H:%M")
        event = bool(EVENT.search(head))
        out.append({"headline": head, "source": e["source"], "also": [], "when": when, "event": event})
    return out[:limit]


def parse(xml: str, now: float, limit: int = 5, names: tuple[str, ...] = ()) -> list[dict]:
    if "<!DOCTYPE" in xml or "<!ENTITY" in xml:  # no entity tricks from a feed
        return []
    return select(_entries_google(xml, now), names, limit)


class News:
    def __init__(self, fetch=_http, clock=time.time, ttl: float = 600.0, outlets=OUTLET_FEEDS):
        self._fetch, self._clock, self._ttl, self._outlets = fetch, clock, ttl, outlets
        self._cache: dict[str, tuple[float, list[dict] | None]] = {}
        self._wire: tuple[float, list[dict] | None] = (-1e12, None)
        self._lock = threading.Lock()

    def _read_outlets(self, now: float) -> list[dict] | None:
        """Entries from every outlet feed that answered (None if none did). Cached and shared by all stocks."""
        with self._lock:
            at, got = self._wire
            if now - at < self._ttl:
                return got
        entries: list[dict] = []
        ok = False
        for pub, url in self._outlets:
            try:
                xml = self._fetch(url)
                if "<!DOCTYPE" in xml or "<!ENTITY" in xml:
                    continue
                entries += _entries_outlet(xml, pub, now)
                ok = True
            except Exception:  # noqa: BLE001 (one feed down must not hide the others)
                continue
        got = entries if ok else None
        with self._lock:
            self._wire = (now if ok else now - self._ttl + 60, got)  # retry a failed read after a minute
        return got

    def get(self, symbol: str, name: str = "") -> list[dict] | None:
        """Headlines, [] if none, None if no source could be read."""
        sym = symbol.strip().upper()
        if not _OK.fullmatch(sym):
            return None
        now = self._clock()
        with self._lock:
            hit = self._cache.get(sym)
            if hit and now - hit[0] < self._ttl:
                return hit[1]
        who = re.sub(r"\s+(ltd|limited|inc)\.?$", "", (name or sym).strip(), flags=re.I)
        first = who.split()[0]
        # a group name alone ('Tata') would match other companies, so those need the full name
        names = tuple({sym, who} | (set() if first.lower() in GROUPS else {first}))
        wire = self._read_outlets(now)
        extra: list[dict] | None
        try:  # the search feed is a bonus: trusted publishers only, and allowed to fail
            q = urllib.parse.quote_plus(f"{who} share NSE when:3d")
            xml = self._fetch(_URL.format(q))
            extra = [] if "<!DOCTYPE" in xml or "<!ENTITY" in xml else _entries_google(xml, now)
        except Exception:  # noqa: BLE001
            extra = None
        items = None if wire is None and extra is None else select((wire or []) + (extra or []), names)
        with self._lock:
            stamp = now if items is not None else now - self._ttl + 60  # retry a failed read after a minute
            self._cache[sym] = (stamp, items)
            if len(self._cache) > 300:
                self._cache.clear()
        return items
