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
from dataclasses import asdict, dataclass
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import auth, data, team
from .engine import IST
from .ledger import Journal
from .llm import AnthropicClient
from .market import Market, UnknownInstrument
from .news import News
from .precheck import TradeRecord
from .quotes import Quotes
from .supabase_store import Caller, StoreError, SupabaseJournal
from .trade_check import DISCLAIMER, TradeCheck, number

MAX_BODY = 64 * 1024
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
    supabase_url: str = ""  # with the anon key: lets any Supabase token type log in, and tells the console where to sign in
    supabase_anon_key: str = ""  # public by design (it ships to every browser)
    store: str = "sqlite"  # "supabase" keeps the journal in the trader's Supabase project (run docs/supabase.sql first)
    allowed_origins: tuple[str, ...] = ()
    rate_per_minute: int = 300  # per client address; an expo shares one Wi-Fi address

    @classmethod
    def from_env(cls) -> Config:
        env = os.environ.get
        repo_site = Path(__file__).resolve().parent.parent / "site"
        site = Path(env("TRADEGUARD_SITE_DIR", repo_site))
        return cls(
            data_dir=Path(env("TRADEGUARD_DATA_DIR", Path.home() / ".tradeguard")),
            site_dir=site if site.is_dir() else None,
            jwt_secret=env("SUPABASE_JWT_SECRET", ""),
            supabase_url=env("SUPABASE_URL", "").rstrip("/"),
            supabase_anon_key=env("SUPABASE_ANON_KEY", ""),
            store=env("TRADEGUARD_STORE", "sqlite").lower(),
            allowed_origins=tuple(o.strip() for o in env("TRADEGUARD_ALLOWED_ORIGINS", "").split(",") if o.strip()),
            rate_per_minute=int(env("TRADEGUARD_RATE_PER_MINUTE", "300")),
        )


class App:
    def __init__(self, cfg: Config, market: Market | None = None, llm: AnthropicClient | None = None,
                 clock=lambda: datetime.now(IST), fetch_user=auth._fetch_user, quotes: Quotes | None = None, news: News | None = None):
        self.cfg, self.clock, self.fetch_user = cfg, clock, fetch_user
        cfg.data_dir.mkdir(parents=True, exist_ok=True)
        self.snapshot_file = cfg.data_dir / "nse.json"
        self.market = market or Market(data.load(self.snapshot_file))
        self.llm = llm if llm is not None else AnthropicClient.from_env()
        if cfg.store == "supabase":
            if not (cfg.supabase_url and cfg.supabase_anon_key):
                raise SystemExit("TRADEGUARD_STORE=supabase needs SUPABASE_URL and SUPABASE_ANON_KEY.")
            self.journal = SupabaseJournal(cfg.supabase_url, cfg.supabase_anon_key)
        else:
            self.journal = Journal(cfg.data_dir / "tradeguard.db")
        self.checks = TradeCheck(self.market, self.journal, self.llm, news)
        self.quotes = quotes or Quotes()
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    # --- plumbing ------------------------------------------------------------------------------------
    def refresh_market(self) -> None:
        """Pull the latest NSE files (when the cache is stale) and swap the market in place."""
        snap = data.refresh(self.snapshot_file)
        if snap.get("as_of") != self.market.as_of:
            self.market = self.checks.market = Market(snap)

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

    @property
    def login_required(self) -> bool:
        c = self.cfg
        return bool(c.jwt_secret or (c.supabase_url and c.supabase_anon_key))

    def _user(self, headers: dict) -> str:
        if not self.login_required:
            return "local"
        h = headers.get("authorization", "")
        if not h.lower().startswith("bearer "):
            raise ApiError(401, "Log in first.")
        c = self.cfg
        try:
            token = h[7:].strip()
            user = auth.identify(token, secret=c.jwt_secret, url=c.supabase_url, anon_key=c.supabase_anon_key,
                                 now=self.clock().timestamp(), fetch=self.fetch_user)
            return Caller(user, token)  # the token lets the Supabase journal act as this trader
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
        except StoreError as err:
            return 503, {**base, "Content-Type": "application/json"}, json.dumps({"error": str(err)}).encode()
        except (ValueError, UnknownInstrument) as err:
            return 400, {**base, "Content-Type": "application/json"}, json.dumps({"error": str(err)}).encode()
        except Exception as err:  # noqa: BLE001 (never show a stack trace to a caller)
            print(f"[tradeguard] {type(err).__name__}: {err}", file=sys.stderr)
            return 500, {**base, "Content-Type": "application/json"}, b'{"error":"Something went wrong on our side."}'

    def _route(self, method, path, query, headers, raw):
        if path == "/api/health" and method == "GET":
            return {"status": "ok", "data_as_of": self.market.as_of, "ai": self.llm is not None,
                    "login_required": self.login_required, "time": self.clock().isoformat(),
                    "session": self.market.session(self.clock())[0], "disclaimer": DISCLAIMER,
                    "sign_in": ({"url": self.cfg.supabase_url, "anon_key": self.cfg.supabase_anon_key}
                                if self.cfg.supabase_url and self.cfg.supabase_anon_key else None)}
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
            if query.get("symbols"):
                return {"results": self.market.quotes(query["symbols"][0].split(","))}
            return {"results": self.market.search((query.get("q") or [""])[0])}
        if path == "/api/quote" and method == "GET":
            return {"quote": self.quotes.get((query.get("symbol") or [""])[0])}
        if path == "/api/rules":
            if method == "GET":
                return {"rules": asdict(self.journal.rules(user))}
            if method == "PUT":
                return {"rules": asdict(self.journal.set_rules(user, body))}
        if path == "/api/check" and method == "POST":
            return self.checks.check(user, body.get("order"), self.checks.account(user, self.clock()),
                                     body.get("agents", True), bool(body.get("preview")))
        if path == "/api/trades":
            if method == "GET":
                since = (query.get("since") or [""])[0]
                rows = self.journal.trades(user, date.fromisoformat(since) if since else None)
                return {"trades": [_trade_view(t) for t in rows]}
            if method == "POST":
                return self.checks.note_placed(user, body.get("order"), self.checks.account(user, self.clock()))
        m = re.fullmatch(r"/api/trades/(\d+)/close", path)
        if m and method == "POST":
            pnl = number(body, "pnl")
            if not self.journal.close_trade(user, int(m[1]), pnl, self.clock()):
                raise ApiError(404, "No open trade with that number.")
            return {"closed": int(m[1]), "pnl": pnl}
        if path == "/api/review" and method == "GET":
            return team.review(self.journal.trades(user), self.journal.rules(user), self.clock(), self.llm)
        if path == "/api/audit" and method == "GET":
            return {"checks": self.journal.audit(user, int((query.get("limit") or ["20"])[0]))}
        raise ApiError(404, "No such route.")

    # --- the website ---------------------------------------------------------------------------------
    def _static(self, path: str, headers: dict, base: dict) -> tuple[int, dict, bytes]:
        root = self.cfg.site_dir
        if root is None:
            raise ApiError(404, "No website is served here; use the /api routes.")
        rel = path.lstrip("/") + ("index.html" if path.endswith("/") or not path else "")  # a folder serves its index.html
        f = (root / rel).resolve()
        if root.resolve() not in f.parents or f.suffix.lower() not in STATIC_TYPES or not f.is_file():
            raise ApiError(404, "Not found.")
        blob = f.read_bytes()
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        hdr = {**base, "Content-Type": ctype, "Accept-Ranges": "bytes",
               "Cache-Control": ("no-cache" if f.suffix == ".html" else "public, max-age=31536000, immutable"
                             if "assets" in f.parts else "public, max-age=300")}
        rng = re.fullmatch(r"bytes=(\d*)-(\d*)", headers.get("range", ""))
        if rng and (rng[1] or rng[2]):  # the scroll film needs byte ranges to seek
            size = len(blob)
            a = int(rng[1]) if rng[1] else max(0, size - int(rng[2]))
            b = min(int(rng[2]), size - 1) if rng[1] and rng[2] else size - 1
            if a > b or a >= size:
                return 416, {**hdr, "Content-Range": f"bytes */{size}"}, b""
            return 206, {**hdr, "Content-Range": f"bytes {a}-{b}/{size}"}, blob[a:b + 1]
        return 200, hdr, blob


def _trade_view(t: TradeRecord) -> dict:
    d = asdict(t)
    d["opened_at"] = t.opened_at.isoformat()
    d["closed_at"] = t.closed_at.isoformat() if t.closed_at else None
    d["flags"] = list(t.flags)
    return d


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
    app = App(cfg, news=News())

    def loop() -> None:  # first refresh runs in the background so the service answers straight away
        while True:
            app.refresh_market()
            time.sleep(6 * 3600)

    threading.Thread(target=loop, daemon=True).start()
    host, port = os.environ.get("HOST", "0.0.0.0"), int(os.environ.get("PORT", "8080"))
    mode = "login required" if app.login_required else "OPEN MODE: no login (set SUPABASE_JWT_SECRET before going public)"
    print(f"TradeGuard on http://{host}:{port}  data as of {app.market.as_of}  AI {'on' if app.llm else 'off'}  {mode}")
    ThreadingHTTPServer((host, port), make_handler(app)).serve_forever()


if __name__ == "__main__":
    main()
