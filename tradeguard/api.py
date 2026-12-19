"""The web service: a JSON API over the rules engine and the agent team, plus the website's static files.

Read-only by design: there is no route that places, changes or cancels an order, and none that touches a
broker account. A trade in the journal is a note the trader makes after placing an order themselves.
Run it with `tradeguard-web` (see docs/deploy.md).
"""

from __future__ import annotations

import json
import mimetypes
import os
import re
import sys
import threading
import time
from collections import defaultdict, deque
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import agents, auth, data
from .engine import IST
from .journal import Journal
from .llm import AnthropicClient
from .market import Market, UnknownInstrument
from .precheck import Order, Report, Rules, TradeRecord, check, record_for

MAX_BODY = 64 * 1024
DISCLAIMER = ("TradeGuard is a student project. It checks a trade you already planned against your own rules. "
              "It is not investment advice, never recommends what to buy or sell, and cannot place orders: you decide.")
STATIC_TYPES = {".html", ".js", ".css", ".json", ".png", ".jpg", ".jpeg", ".svg", ".mp4", ".webp", ".ico", ".woff2"}


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


@dataclass
class Config:
    data_dir: Path
    site_dir: Path | None = None
    jwt_secret: str = ""
    allowed_origins: tuple[str, ...] = ()
    allow_client_state: bool = False  # lets a request carry its own rules, trades and clock: demos and tests only
    rate_per_minute: int = 60

    @classmethod
    def from_env(cls) -> Config:
        env = os.environ.get
        repo_site = Path(__file__).resolve().parent.parent / "site"
        site = Path(env("TRADEGUARD_SITE_DIR", repo_site))
        return cls(
            data_dir=Path(env("TRADEGUARD_DATA_DIR", Path.home() / ".tradeguard")),
            site_dir=site if site.is_dir() else None,
            jwt_secret=env("SUPABASE_JWT_SECRET", ""),
            allowed_origins=tuple(o.strip() for o in env("TRADEGUARD_ALLOWED_ORIGINS", "").split(",") if o.strip()),
            allow_client_state=env("TRADEGUARD_ALLOW_CLIENT_STATE", "") == "1",
            rate_per_minute=int(env("TRADEGUARD_RATE_PER_MINUTE", "60")),
        )


def _when(text: str) -> datetime:
    try:
        d = datetime.fromisoformat(text)
    except (TypeError, ValueError) as err:
        raise ApiError(400, f"Couldn't read the time {text!r}. Use a form like 2026-12-18T11:20:00+05:30.") from err
    return d if d.tzinfo else d.replace(tzinfo=IST)


def _num(body: dict, key: str, required: bool = True):
    v = body.get(key)
    if v is None or v == "":
        if required:
            raise ApiError(400, f"{key} is required.")
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ApiError(400, f"{key} must be a number.")
    return v


def _s(body: dict, key: str, default: str | None = None) -> str:
    v = body.get(key, default)
    if not isinstance(v, str) or not v.strip():
        raise ApiError(400, f"{key} is required.")
    return v.strip().upper()


class App:
    def __init__(self, cfg: Config, market: Market | None = None, llm: AnthropicClient | None = None,
                 clock=lambda: datetime.now(IST)):
        self.cfg, self.clock = cfg, clock
        cfg.data_dir.mkdir(parents=True, exist_ok=True)
        self.snapshot_file = cfg.data_dir / "nse.json"
        self.market = market or Market(data.load(self.snapshot_file))
        self.llm = llm if llm is not None else AnthropicClient.from_env()
        self.journal = Journal(cfg.data_dir / "tradeguard.db")
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    # --- plumbing ------------------------------------------------------------------------------------
    def refresh_market(self) -> None:
        """Pull the latest NSE files (when the cache is stale) and swap the market in place."""
        snap = data.refresh(self.snapshot_file)
        if snap.get("as_of") != self.market.as_of:
            self.market = Market(snap)

    def _limit(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= self.cfg.rate_per_minute:
                raise ApiError(429, "Too many requests. Wait a minute and try again.")
            q.append(now)
            if len(self._hits) > 5000:  # forget idle keys
                for k in [k for k, v in self._hits.items() if not v or now - v[-1] > 60]:
                    del self._hits[k]

    def _user(self, headers: dict) -> str:
        if not self.cfg.jwt_secret:
            return "local"
        h = headers.get("authorization", "")
        if not h.lower().startswith("bearer "):
            raise ApiError(401, "Log in first.")
        try:
            return auth.verify(h[7:].strip(), self.cfg.jwt_secret, self.clock().timestamp())["sub"]
        except auth.AuthError as err:
            raise ApiError(401, f"Log in again: {err}") from err

    def _cors(self, headers: dict) -> dict:
        origin = headers.get("origin", "")
        if origin and origin in self.cfg.allowed_origins:
            return {"Access-Control-Allow-Origin": origin, "Vary": "Origin",
                    "Access-Control-Allow-Headers": "authorization, content-type",
                    "Access-Control-Allow-Methods": "GET, POST, PUT, OPTIONS"}
        return {}

    # --- the single entry point (tests call this directly) -------------------------------------------
    def handle(self, method: str, target: str, headers: dict[str, str], body: bytes = b"",
               client: str = "-") -> tuple[int, dict[str, str], bytes]:
        headers = {k.lower(): v for k, v in headers.items()}
        url = urlparse(target)
        base = {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", **self._cors(headers)}
        try:
            if method == "OPTIONS":
                return 204, base, b""
            if not url.path.startswith("/api/"):
                if method not in ("GET", "HEAD"):
                    raise ApiError(405, "Not allowed.")
                return self._static(url.path, headers, base)
            if len(body) > MAX_BODY:
                raise ApiError(413, "Request too large.")
            self._limit(client)
            result = self._route(method, url.path, parse_qs(url.query), headers, body)
            return 200, {**base, "Content-Type": "application/json", "Cache-Control": "no-store"}, \
                json.dumps(result, ensure_ascii=False).encode()
        except ApiError as err:
            return err.status, {**base, "Content-Type": "application/json"}, json.dumps({"error": err.message}).encode()
        except (ValueError, UnknownInstrument) as err:
            return 400, {**base, "Content-Type": "application/json"}, json.dumps({"error": str(err)}).encode()
        except Exception as err:  # noqa: BLE001 (never show a stack trace to a caller)
            print(f"[tradeguard] {type(err).__name__}: {err}", file=sys.stderr)
            return 500, {**base, "Content-Type": "application/json"}, b'{"error":"Something went wrong on our side."}'

    def _route(self, method, path, query, headers, raw):
        if path == "/api/health" and method == "GET":
            return {"status": "ok", "data_as_of": self.market.as_of, "ai": self.llm is not None,
                    "login_required": bool(self.cfg.jwt_secret), "time": self.clock().isoformat(),
                    "session": self.market.session(self.clock())[0], "disclaimer": DISCLAIMER}
        user = self._user(headers)
        body = {}
        if method in ("POST", "PUT") and raw:
            try:
                body = json.loads(raw)
            except ValueError as err:
                raise ApiError(400, "The request body is not valid JSON.") from err
            if not isinstance(body, dict):
                raise ApiError(400, "The request body must be a JSON object.")
        if path == "/api/instruments" and method == "GET":
            return {"results": self.market.search((query.get("q") or [""])[0])}
        if path == "/api/rules":
            if method == "GET":
                return {"rules": asdict(self.journal.rules(user))}
            if method == "PUT":
                return {"rules": asdict(self.journal.set_rules(user, body))}
        if path == "/api/check" and method == "POST":
            return self._check(user, body)
        if path == "/api/trades":
            if method == "GET":
                since = (query.get("since") or [""])[0]
                rows = self.journal.trades(user, date.fromisoformat(since) if since else None)
                return {"trades": [_trade_view(t) for t in rows]}
            if method == "POST":
                return self._log_trade(user, body)
        m = re.fullmatch(r"/api/trades/(\d+)/close", path)
        if m and method == "POST":
            pnl = _num(body, "pnl")
            if not self.journal.close_trade(user, int(m[1]), pnl, self.clock()):
                raise ApiError(404, "No open trade with that number.")
            return {"closed": int(m[1]), "pnl": pnl}
        if path == "/api/review" and method == "GET":
            return agents.review(self.journal.trades(user), self.journal.rules(user), self.clock(), self.llm)
        if path == "/api/audit" and method == "GET":
            return {"checks": self.journal.audit(user, int((query.get("limit") or ["20"])[0]))}
        raise ApiError(404, "No such route.")

    # --- checks --------------------------------------------------------------------------------------
    def _order(self, spec: object, now: datetime) -> Order:
        if not isinstance(spec, dict):
            raise ApiError(400, "order is required.")
        seg = _s(spec, "segment")
        if seg not in ("EQ", "FUT", "OPT"):
            raise ApiError(400, "segment must be EQ, FUT or OPT.")
        sym = _s(spec, "symbol")
        if seg == "EQ":
            inst = self.market.equity(sym)
        else:
            try:
                expiry = date.fromisoformat(str(spec.get("expiry")))
            except ValueError as err:
                raise ApiError(400, "expiry must be a date like 2026-12-29.") from err
            if expiry < now.astimezone(IST).date():
                raise ApiError(400, "That contract has already expired.")
            opt = spec.get("option_type")
            inst = self.market.derivative(sym, seg, expiry, _num(spec, "strike", False), opt.upper() if isinstance(opt, str) else None)
        exchange = _s(spec, "exchange", inst.exchange)
        qty = _num(spec, "quantity")
        return Order(inst, _s(spec, "side"), _s(spec, "product"), qty, _num(spec, "price"),
                     _num(spec, "stop_loss", False), exchange)

    def _account(self, user: str, body: dict) -> tuple[Rules, list[TradeRecord], datetime]:
        acct = body.get("account")
        if acct is not None:
            if not self.cfg.allow_client_state:
                raise ApiError(403, "This server uses your saved rules and journal; it does not accept them in the request.")
            if not isinstance(acct, dict):
                raise ApiError(400, "account must be an object.")
            r = acct.get("rules") or {}
            bad = set(r) - {f.name for f in fields(Rules)}
            if bad:
                raise ApiError(400, f"Unknown rule(s): {', '.join(sorted(bad))}.")
            rules = Rules(**r)
            trades = [_client_trade(t) for t in acct.get("trades", [])]
            return rules, trades, _when(acct["now"]) if acct.get("now") else self.clock()
        return self.journal.rules(user), self.journal.trades(user), self.clock()

    def _check(self, user: str, body: dict) -> dict:
        rules, trades, now = self._account(user, body)
        order = self._order(body.get("order"), now)
        report = check(order, rules, trades, now, self.market)
        out = report_view(report)
        out["data_as_of"] = self.market.as_of
        if body.get("agents", True):
            out["team"] = agents.run_team(report, rules, trades, self.market, self.llm).as_dict()
        out["disclaimer"] = DISCLAIMER
        out["audit_id"] = self.journal.log_check(user, now, report.level, body.get("order", {}),
                                                 {k: out[k] for k in ("level", "risk", "safe_qty", "checks")})
        return out

    def _log_trade(self, user: str, body: dict) -> dict:
        """The trader says they placed this order in their own broker app. Re-check it here, then note it."""
        rules, trades, now = self._account(user, {})
        order = self._order(body.get("order"), now)
        report = check(order, rules, trades, now, self.market)
        rec = record_for(report, now)
        return {"id": self.journal.add_trade(user, rec), "flags": list(rec.flags), "overridden": rec.overridden,
                "level": report.level}

    # --- the website ---------------------------------------------------------------------------------
    def _static(self, path: str, headers: dict, base: dict) -> tuple[int, dict, bytes]:
        root = self.cfg.site_dir
        if root is None:
            raise ApiError(404, "No website is served here; use the /api routes.")
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        f = (root / rel).resolve()
        if root.resolve() not in f.parents or f.suffix.lower() not in STATIC_TYPES or not f.is_file():
            raise ApiError(404, "Not found.")
        blob = f.read_bytes()
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        hdr = {**base, "Content-Type": ctype, "Accept-Ranges": "bytes",
               "Cache-Control": "public, max-age=300" if f.suffix != ".html" else "no-cache"}
        rng = re.fullmatch(r"bytes=(\d*)-(\d*)", headers.get("range", ""))
        if rng and (rng[1] or rng[2]):  # the scroll film needs byte ranges to seek
            size = len(blob)
            a = int(rng[1]) if rng[1] else max(0, size - int(rng[2]))
            b = min(int(rng[2]), size - 1) if rng[1] and rng[2] else size - 1
            if a > b or a >= size:
                return 416, {**hdr, "Content-Range": f"bytes */{size}"}, b""
            return 206, {**hdr, "Content-Range": f"bytes {a}-{b}/{size}"}, blob[a:b + 1]
        return 200, hdr, blob


def _client_trade(t: object) -> TradeRecord:
    if not isinstance(t, dict):
        raise ApiError(400, "Each trade must be an object.")
    opened = _when(t["opened_at"]) if t.get("opened_at") else None
    if opened is None:
        raise ApiError(400, "Each trade needs opened_at.")
    closed = _when(t["closed_at"]) if t.get("closed_at") else None
    return TradeRecord(opened, str(t.get("name", "")), str(t.get("segment", "EQ")), str(t.get("product", "MIS")),
                       str(t.get("side", "BUY")), int(t.get("qty", 1)), float(t.get("risk", 0)), float(t.get("charges", 0)),
                       float(t.get("margin", 0)), float(t.get("pnl", 0)), bool(t.get("open", closed is None)), closed,
                       tuple(t.get("flags", ())), bool(t.get("overridden", False)))


def _trade_view(t: TradeRecord) -> dict:
    d = asdict(t)
    d["opened_at"] = t.opened_at.isoformat()
    d["closed_at"] = t.closed_at.isoformat() if t.closed_at else None
    d["flags"] = list(t.flags)
    return d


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


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "TradeGuard"

        def _go(self) -> None:
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(n) if 0 < n <= MAX_BODY + 1 else b""
            ip = (self.headers.get("X-Forwarded-For", "").split(",")[0].strip() or self.client_address[0])
            status, hdrs, out = app.handle(self.command, self.path, dict(self.headers), body, ip)
            self.send_response(status)
            for k, v in hdrs.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(out) if self.command != "HEAD" else 0))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(out)

        do_GET = do_POST = do_PUT = do_OPTIONS = do_HEAD = _go

        def log_message(self, fmt, *args):  # request lines only, never headers or bodies
            print(f"[tradeguard] {self.address_string()} {fmt % args}", file=sys.stderr)

    return Handler


def main() -> None:
    cfg = Config.from_env()
    app = App(cfg)
    app.refresh_market()

    def loop() -> None:
        while True:
            time.sleep(6 * 3600)
            app.refresh_market()

    threading.Thread(target=loop, daemon=True).start()
    host, port = os.environ.get("HOST", "0.0.0.0"), int(os.environ.get("PORT", "8080"))
    mode = "login required" if cfg.jwt_secret else "OPEN MODE: no login (set SUPABASE_JWT_SECRET before going public)"
    print(f"TradeGuard on http://{host}:{port}  data as of {app.market.as_of}  AI {'on' if app.llm else 'off'}  {mode}")
    ThreadingHTTPServer((host, port), make_handler(app)).serve_forever()


if __name__ == "__main__":
    main()
