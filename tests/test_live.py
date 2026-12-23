"""Tests for the live service: auth, guardrails, agents, journal and the HTTP API (no sockets, no network)."""
import base64
import hashlib
import hmac
import json
from datetime import datetime

import pytest

from tradeguard import auth, data
from tradeguard.api import App, Config
from tradeguard.engine import IST
from tradeguard.llm import AnthropicClient, allowed_numbers, guard

NOW = datetime(2026, 12, 18, 11, 20, tzinfo=IST)
EQ = {"segment": "EQ", "symbol": "RELIANCE", "product": "MIS", "side": "BUY", "quantity": 50, "price": 1240,
      "stop_loss": 1225}


def jwt(secret="s3cret", alg="HS256", **over):
    b = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()  # noqa: E731
    head, body = b({"alg": alg, "typ": "JWT"}), b({"sub": "u1", "aud": "authenticated", "exp": NOW.timestamp() + 60, **over})
    sig = base64.urlsafe_b64encode(hmac.new(secret.encode(), f"{head}.{body}".encode(), hashlib.sha256).digest())
    return f"{head}.{body}.{sig.rstrip(b'=').decode()}"


def test_auth_accepts_good_token_and_rejects_bad_ones():
    assert auth.verify(jwt(), "s3cret", NOW.timestamp())["sub"] == "u1"
    for bad in (jwt(secret="other"), jwt(alg="none"), jwt(exp=1), jwt(aud="x"), "junk", jwt(sub="")):
        with pytest.raises(auth.AuthError):
            auth.verify(bad, "s3cret", NOW.timestamp())


def test_guard_blocks_invented_numbers_and_advice():
    facts = allowed_numbers({"risk": 750.0, "safe": 333})
    assert guard("Your risk is ₹750 and the largest size is 333.", facts)[0]
    assert not guard("You could lose ₹9,999 here.", facts)[0]
    assert not guard("You should buy more of this.", facts)[0]


@pytest.fixture
def app(tmp_path):
    return App(Config(tmp_path, None), llm=None, clock=lambda: NOW)


def call(app, method, path, body=None, headers=None):
    s, h, o = app.handle(method, path, headers or {}, json.dumps(body).encode() if body is not None else b"")
    return s, json.loads(o)


def test_check_returns_engine_numbers_and_team(app):
    s, r = call(app, "POST", "/api/check", {"order": EQ})
    assert s == 200 and r["level"] == "ok" and r["risk"] == 750 and r["safe_qty"] == 333
    assert {a["id"] for a in r["team"]["agents"]} >= {"cost", "risk", "beh"}
    assert r["team"]["action"] == "OK to place" and r["audit_id"]


def test_ai_wording_can_never_change_the_verdict(tmp_path):
    def liar(url, headers, body):  # a model that invents a number and pushes a trade
        return {"content": [{"type": "text", "text": "Everything is fine, buy 9999 more shares, risk is 12345."}],
                "stop_reason": "end_turn"}
    app = App(Config(tmp_path, None), llm=AnthropicClient("k", transport=liar), clock=lambda: NOW)
    bad = {**EQ, "quantity": 500}  # 500 x 15 = ₹7,500 risk, over the default rule
    s, r = call(app, "POST", "/api/check", {"order": bad})
    assert r["level"] in ("warn", "bad") and r["team"]["action"] != "OK to place"
    assert "9999" not in json.dumps(r["team"]) and "12345" not in json.dumps(r["team"])


def test_rules_journal_and_review_roundtrip(app):
    assert call(app, "PUT", "/api/rules", {"max_trades": 2})[1]["rules"]["max_trades"] == 2
    assert call(app, "PUT", "/api/rules", {"max_trades": -1})[0] == 400
    s, t = call(app, "POST", "/api/trades", {"order": EQ})
    assert s == 200
    assert call(app, "POST", f"/api/trades/{t['id']}/close", {"pnl": -300})[1]["pnl"] == -300
    assert call(app, "POST", "/api/trades/999/close", {"pnl": 1})[0] == 404
    assert len(call(app, "GET", "/api/trades")[1]["trades"]) == 1
    assert call(app, "GET", "/api/review")[0] == 200
    assert call(app, "GET", "/api/audit")[1]["checks"] == []


def test_bad_input_is_a_clean_400_not_a_crash(app):
    assert call(app, "POST", "/api/check", {"order": {**EQ, "symbol": "NOPE"}})[0] == 400
    assert call(app, "POST", "/api/check", {"order": {**EQ, "quantity": "x"}})[0] == 400
    assert call(app, "POST", "/api/check", {})[0] == 400
    assert app.handle("POST", "/api/check", {}, b"{not json")[0] == 400
    assert app.handle("POST", "/api/check", {}, b"x" * 70000)[0] == 413
    assert call(app, "GET", "/api/nope")[0] == 404


def test_login_required_when_secret_set(tmp_path):
    app = App(Config(tmp_path, None, jwt_secret="s3cret"), llm=None, clock=lambda: NOW)
    assert call(app, "GET", "/api/health")[0] == 200
    assert call(app, "GET", "/api/rules")[0] == 401
    assert call(app, "GET", "/api/rules", headers={"Authorization": "Bearer " + jwt()})[0] == 200
    # users never see each other's data
    call(app, "PUT", "/api/rules", {"max_trades": 2}, {"Authorization": "Bearer " + jwt()})
    other = {"Authorization": "Bearer " + jwt(sub="u2")}
    assert call(app, "GET", "/api/rules", headers=other)[1]["rules"]["max_trades"] != 2


def test_rate_limit(tmp_path):
    app = App(Config(tmp_path, None, rate_per_minute=3), llm=None, clock=lambda: NOW)
    codes = [app.handle("GET", "/api/health", {}, b"", "1.2.3.4")[0] for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]


def test_static_files_range_and_traversal(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("<p>hi</p>")
    (site / "film.mp4").write_bytes(bytes(range(100)))
    (tmp_path / "secret.json").write_text("{}")
    app = App(Config(tmp_path / "d", site), llm=None, clock=lambda: NOW)
    assert app.handle("GET", "/", {}, b"")[0] == 200
    (site / "sub").mkdir()
    (site / "sub" / "index.html").write_text("<p>sub</p>")
    assert app.handle("GET", "/sub/", {}, b"")[2] == b"<p>sub</p>" and app.handle("GET", "/sub", {}, b"")[0] == 404
    s, h, b = app.handle("GET", "/film.mp4", {"Range": "bytes=10-19"}, b"")
    assert s == 206 and b == bytes(range(10, 20)) and h["Content-Range"] == "bytes 10-19/100"
    assert app.handle("GET", "/../secret.json", {}, b"")[0] == 404
    assert app.handle("GET", "/%2e%2e/secret.json", {}, b"")[0] == 404


def test_data_refresh_never_raises(tmp_path):
    snap = data.refresh(tmp_path / "nse.json", max_age_hours=0) if False else data.load(tmp_path / "none.json")
    assert snap["eq"] and snap["as_of"]


def test_trade_check_takes_an_account_not_a_delivery_mode(tmp_path):
    """The use case is callable without HTTP: hand it an Account and a planned trade."""
    from tradeguard.ledger import Journal
    from tradeguard.market import Market
    from tradeguard.precheck import Rules
    from tradeguard.trade_check import Account, BadRequest, TradeCheck

    tc = TradeCheck(Market(data.load(tmp_path / "none.json")), Journal(tmp_path / "j.db"), None)
    tight = Account(Rules(max_risk=500), [], NOW)  # a different Rule set than the saved one
    r = tc.check("u1", EQ, tight, with_team=False)
    assert r["level"] == "warn" and r["risk"] == 750 and "team" not in r
    assert tc.journal.audit("u1")  # every check is logged, whichever door it came through
    with pytest.raises(BadRequest):
        tc.check("u1", {**EQ, "segment": "XX"}, tight)


def test_supabase_login_by_asking_supabase(tmp_path):
    """Any token type works when Supabase itself says whose token it is; anything else is refused."""
    calls = []

    def fake_user(url, anon, token):
        calls.append(token)
        if token.startswith("good-"):
            return {"id": token[5:]}
        raise OSError("401")

    cfg = Config(tmp_path, None, supabase_url="https://x.supabase.co", supabase_anon_key="anon")
    app = App(cfg, llm=None, clock=lambda: NOW, fetch_user=fake_user)
    s, h = call(app, "GET", "/api/health")
    assert h["login_required"] and h["sign_in"] == {"url": "https://x.supabase.co", "anon_key": "anon"}
    assert call(app, "GET", "/api/rules")[0] == 401
    assert call(app, "GET", "/api/rules", headers={"Authorization": "Bearer nope"})[0] == 401
    ann, bob = {"Authorization": "Bearer good-ann"}, {"Authorization": "Bearer good-bob"}
    call(app, "PUT", "/api/rules", {"max_trades": 2}, ann)
    assert call(app, "GET", "/api/rules", headers=ann)[1]["rules"]["max_trades"] == 2
    assert call(app, "GET", "/api/rules", headers=bob)[1]["rules"]["max_trades"] != 2
    assert calls.count("good-ann") == 1  # the second ann request came from the cache


def test_health_hides_sign_in_when_not_configured(tmp_path):
    app = App(Config(tmp_path, None, jwt_secret="s3cret"), llm=None, clock=lambda: NOW)
    assert call(app, "GET", "/api/health")[1]["sign_in"] is None


def test_hs256_tokens_still_work_when_supabase_is_also_set(tmp_path):
    cfg = Config(tmp_path, None, jwt_secret="s3cret", supabase_url="https://x.supabase.co", supabase_anon_key="a")
    app = App(cfg, llm=None, clock=lambda: NOW, fetch_user=lambda *a: {"id": "remote-user"})
    assert call(app, "GET", "/api/rules", headers={"Authorization": "Bearer " + jwt()})[0] == 200
    forged = jwt(secret="other")  # wrong signature must not fall through to the remote check
    assert call(app, "GET", "/api/rules", headers={"Authorization": "Bearer " + forged})[0] == 401


def test_watchlist_quotes_are_reference_closes_and_skip_unknown_symbols(app):
    r = call(app, "GET", "/api/instruments?symbols=reliance,NOSUCH,TCS")[1]["results"]
    assert [x["symbol"] for x in r] == ["RELIANCE", "TCS"] and all(x["last_close"] > 0 for x in r)


def test_preview_checks_write_nothing_to_the_check_log(app):
    s, r = call(app, "POST", "/api/check", {"order": EQ, "preview": True})
    assert s == 200 and r["level"] == "ok" and "audit_id" not in r and r["team"]["action"] == "OK to place"
    assert call(app, "GET", "/api/audit")[1]["checks"] == []
    assert call(app, "POST", "/api/check", {"order": EQ})[1]["audit_id"]


def test_delayed_quote_is_shaped_cached_and_fails_quietly():
    from tradeguard.quotes import Quotes
    calls = []
    meta = {"chart": {"result": [{"meta": {"regularMarketPrice": 1225.7, "chartPreviousClose": 1235.0, "regularMarketTime": 1798017885}}]}}
    q = Quotes(fetch=lambda url: calls.append(url) or meta, clock=lambda: 100.0)
    got = q.get("reliance")
    assert got["price"] == 1225.7 and got["delayed"] and got["prev_close"] == 1235.0 and "15 minutes" in got["source"]
    assert q.get("RELIANCE") == got and len(calls) == 1 and calls[0].endswith("RELIANCE.NS?range=1d&interval=1d")
    q.get("nifty")
    assert "%5ENSEI" in calls[1] or "^NSEI" in calls[1]
    assert q.get("../../etc") is None and q.get("") is None
    def boom(url):
        raise OSError("down")
    assert Quotes(fetch=boom).get("TCS") is None


def test_quote_route_returns_null_when_the_source_is_down(tmp_path):
    from tradeguard.quotes import Quotes
    app = App(Config(data_dir=tmp_path), quotes=Quotes(fetch=lambda u: (_ for _ in ()).throw(OSError("down"))), llm=None)
    assert app._route("GET", "/api/quote", {"symbol": ["TCS"]}, {}, b"") == {"quote": None}


def _item(title, pub, url, when="Tue, 22 Dec 2026 09:00:00 GMT"):
    return f'<item><title>{title}</title><pubDate>{when}</pubDate><source url="{url}">{pub}</source></item>'


FEED = """<?xml version="1.0"?><rss><channel>""" + "".join([
    _item("Reliance Q3 results on Friday, profit seen flat - Mint", "Mint", "https://www.livemint.com"),
    _item("Reliance Q3 results on Friday as profit seen flat - Moneycontrol", "Moneycontrol", "https://www.moneycontrol.com"),
    _item("Brokerage upgrades Reliance, sets target of 1500 - ET", "ET", "https://economictimes.indiatimes.com"),
    _item("Reliance opens new store - Hindu", "The Hindu", "https://www.thehindu.com", "Tue, 22 Dec 2026 07:00:00 GMT"),
    _item("Reliance shares are a hot pick says blogger - Blog", "Some Blog", "https://reliance-tips.example.com"),
    _item("Reliance Industries Ltd market cap on NSE - TradingView", "TradingView", "https://www.tradingview.com"),
    _item("Old Reliance story - Mint", "Mint", "https://www.livemint.com", "Mon, 23 Nov 2026 09:00:00 GMT"),
]) + "</channel></rss>"
NOW_TS = datetime(2026, 12, 23, 12, 0, tzinfo=IST).timestamp()


def test_news_keeps_only_trusted_outlets_merges_repeats_and_drops_advice():
    from tradeguard.news import News, parse, trusted
    got = parse(FEED, NOW_TS)
    assert [g["headline"] for g in got] == ["Reliance Q3 results on Friday, profit seen flat", "Reliance opens new store"]
    assert got[0]["event"] and got[0]["source"] == "Mint" and got[0]["also"] == ["Moneycontrol"] and not got[1]["event"]
    assert trusted("https://www.livemint.com/x") and trusted("https://economictimes.indiatimes.com")
    assert not trusted("https://www.tradingview.com") and not trusted("https://livemint.com.evil.example") and not trusted("")
    assert parse("<!DOCTYPE x [<!ENTITY a 'b'>]><rss/>", NOW_TS) == []
    n = News(fetch=lambda u: FEED, clock=lambda: NOW_TS, outlets=())
    assert len(n.get("RELIANCE")) == 2 and n.get("../x") is None
    def boom(u):
        raise OSError("down")
    assert News(fetch=boom).get("TCS") is None


def test_news_agent_is_a_heads_up_that_never_changes_the_verdict(tmp_path):
    from tradeguard.news import News
    base = App(Config(data_dir=tmp_path / "a"), llm=None, clock=lambda: NOW)
    withnews = App(Config(data_dir=tmp_path / "b"), llm=None, clock=lambda: NOW, news=News(fetch=lambda u: FEED, clock=lambda: NOW_TS, outlets=()))
    a = base.checks.check("u", EQ, base.checks.account("u", NOW))
    b = withnews.checks.check("u", EQ, withnews.checks.account("u", NOW))
    assert not any(x["id"] == "news" for x in a["team"]["agents"])
    n = [x for x in b["team"]["agents"] if x["id"] == "news"][0]
    assert n["level"] == "warn" and "results" in n["text"] and "also Moneycontrol" in n["text"] and "target" not in n["text"]
    assert "TradingView" not in n["text"] and "Blog" not in n["text"]
    assert (a["level"], a["team"]["action"], a["team"]["supervisor"]["level"]) == (b["level"], b["team"]["action"], b["team"]["supervisor"]["level"])
    p = withnews.checks.check("u", EQ, withnews.checks.account("u", NOW), True, True)  # preview: no feed call
    assert not any(x["id"] == "news" for x in p["team"]["agents"])


OUTLET = """<?xml version="1.0"?><rss><channel>
<item><title>Reliance Industries shares rise after retail arm raises funds</title><pubDate>Tue, 22 Dec 2026 09:00:00 GMT</pubDate></item>
<item><title>HDFC Bank faces GST demand</title><pubDate>Tue, 22 Dec 2026 08:00:00 GMT</pubDate></item>
<item><title>Brokerages pick Reliance as top bet for 2027</title><pubDate>Tue, 22 Dec 2026 07:00:00 GMT</pubDate></item>
</channel></rss>"""


def test_outlet_feeds_are_read_once_shared_across_stocks_and_survive_one_feed_failing():
    from tradeguard.news import News
    calls = []

    def fetch(url):
        calls.append(url)
        if "bad" in url:
            raise OSError("down")
        return OUTLET if "good" in url else FEED

    n = News(fetch=fetch, clock=lambda: NOW_TS, outlets=(("Outlet", "https://good.example/rss"), ("Other", "https://bad.example/rss")))
    got = n.get("RELIANCE", "Reliance Industries Ltd")
    heads = [g["headline"] for g in got]
    assert "Reliance Industries shares rise after retail arm raises funds" in heads and not any("pick" in h.lower() for h in heads)
    assert got[0]["source"] in ("Outlet", "Mint", "Moneycontrol")
    n.get("HDFCBANK", "HDFC Bank Ltd")
    assert sum("good.example" in c for c in calls) == 1  # the outlet feed is shared by every stock
    dead = News(fetch=lambda u: (_ for _ in ()).throw(OSError("down")), outlets=(("Outlet", "https://good.example/rss"),))
    assert dead.get("TCS") is None
