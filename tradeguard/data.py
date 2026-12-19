"""Official NSE end-of-day files: share list, price bands, F&O lot sizes and ban list, closing prices.

Everything comes from nsearchives.nseindia.com (public files NSE publishes every trading day). A snapshot is
saved to disk and a copy ships with the package, so a check still works when NSE is unreachable. Prices are
closing prices, not live quotes: the trader types the price they see on their broker app.
"""

from __future__ import annotations

import csv
import io
import json
import time
import urllib.request
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse

NSE_HOST = "nsearchives.nseindia.com"
BASE = f"https://{NSE_HOST}"
BUNDLED = Path(__file__).parent / "data" / "nse.json"
Fetcher = Callable[[str], bytes]


def fetch(url: str, timeout: float = 25) -> bytes:
    """GET one NSE archive file. Only the NSE archive host is ever contacted."""
    if urlparse(url).hostname != NSE_HOST or not url.startswith("https://"):
        raise ValueError("Only https://nsearchives.nseindia.com files are fetched.")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (TradeGuard data refresh)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (host checked above)
        return resp.read()


def _rows(raw: bytes) -> list[dict[str, str]]:
    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.reader(io.StringIO(text))
    head = [h.strip() for h in next(reader, [])]
    return [{h: (v or "").strip() for h, v in zip(head, row, strict=False)} for row in reader if row]


def _num(text: str) -> float | None:
    try:
        return float(text.replace(",", ""))
    except ValueError:
        return None


def build_snapshot(get: Fetcher = fetch, today: date | None = None, lookback: int = 8) -> dict:
    """Download the latest trading day's files and return one snapshot dict."""
    day, bhav = (today or date.today()), None
    for _ in range(lookback):
        stamp = day.strftime("%d%m%Y")
        if day.weekday() < 5:
            try:
                bhav = get(f"{BASE}/products/content/sec_bhavdata_full_{stamp}.csv")
                break
            except Exception:  # noqa: BLE001 (404 on weekends and holidays is expected)
                pass
        day -= timedelta(days=1)
    if bhav is None:
        raise RuntimeError("No NSE price file found for the last week.")
    stamp = day.strftime("%d%m%Y")

    eq = {}
    for r in _rows(get(f"{BASE}/content/equities/EQUITY_L.csv")):
        eq[r["SYMBOL"]] = {"name": r["NAME OF COMPANY"], "series": r["SERIES"], "lot": int(_num(r["MARKET LOT"]) or 1)}
    for r in _rows(get(f"{BASE}/content/equities/sec_list.csv")):
        band = _num(r.get("Band", ""))
        if r["Symbol"] in eq and band is not None:
            eq[r["Symbol"]]["band"] = band
    close = {}
    for r in _rows(bhav):
        if r["SERIES"] in ("EQ", "BE", "BZ", "SM", "ST") and r["SYMBOL"] in eq:
            prev, last = _num(r["PREV_CLOSE"]), _num(r["CLOSE_PRICE"])
            if last:
                close[r["SYMBOL"]] = [prev, last]

    lots = _rows(get(f"{BASE}/content/fo/fo_mktlots.csv"))
    months = [h for h in lots[0] if h not in ("UNDERLYING", "SYMBOL")] if lots else []
    fo = {}
    for r in lots:
        sym = r["SYMBOL"]
        if sym:
            fo[sym] = {"name": r["UNDERLYING"], "lots": [int(_num(r[m]) or 0) for m in months]}
    idx = {}
    try:
        for r in _rows(get(f"{BASE}/content/indices/ind_close_all_{stamp}.csv")):
            val, chg = _num(r["Closing Index Value"]), _num(r["Change(%)"])
            if val:
                idx[r["Index Name"]] = [val, chg]
    except Exception:  # noqa: BLE001 (index file is optional)
        pass
    ban = []
    try:
        lines = get(f"{BASE}/archives/fo/sec_ban/fo_secban_{stamp}.csv").decode("utf-8", "replace").splitlines()
        ban = [ln.split(",")[1].strip() for ln in lines[1:] if "," in ln]
    except Exception:  # noqa: BLE001 (no ban list file means nothing in ban)
        pass
    return {
        "as_of": day.isoformat(),
        "built_at": int(time.time()),
        "src": "NSE archives: EQUITY_L, sec_list, fo_mktlots, sec_bhavdata_full, fo_secban, ind_close_all",
        "months": months, "eq": eq, "fo": fo, "close": close, "idx": idx, "ban": ban,
    }


def save(snapshot: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(snapshot, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)


def load(cache: Path | None = None) -> dict:
    """The newest snapshot available: the cache file if it is newer than the bundled copy."""
    best = json.loads(BUNDLED.read_text(encoding="utf-8"))
    if cache and cache.exists():
        try:
            mine = json.loads(cache.read_text(encoding="utf-8"))
            if mine.get("as_of", "") >= best["as_of"]:
                best = mine
        except (OSError, ValueError):
            pass
    return best


def refresh(cache: Path, max_age_hours: float = 12, get: Fetcher = fetch, today: date | None = None) -> dict:
    """Refresh the cache when it is older than max_age_hours. Never raises: falls back to what is on disk."""
    snap = load(cache)
    if time.time() - snap.get("built_at", 0) < max_age_hours * 3600:
        return snap
    try:
        snap = build_snapshot(get, today)
        save(snap, cache)
    except Exception:  # noqa: BLE001 (offline: keep the old snapshot)
        pass
    return snap


def main() -> None:
    """`python -m tradeguard.data` rebuilds the bundled snapshot from NSE."""
    snap = build_snapshot()
    save(snap, BUNDLED)
    print(f"Saved {len(snap['eq'])} shares, {len(snap['fo'])} F&O underlyings, as of {snap['as_of']}.")


if __name__ == "__main__":
    main()
