"""The Supabase journal, against a small in-memory stand-in for Supabase's REST service (no network)."""
import json
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qsl, urlsplit

from test_live import EQ, NOW, call

from tradeguard.api import App, Config
from tradeguard.supabase_store import Caller, StoreError, SupabaseJournal


class FakeSupabase:
    """Row-level security by token ('tok-ann' is user ann), filters and ordering as the journal uses them."""

    def __init__(self):
        self.t, self.n, self.fail = {"tg_rules": [], "tg_trades": [], "tg_audit": []}, 0, None

    def __call__(self, method, url, headers, body):
        if self.fail:
            return self.fail, b'{"message":"relation does not exist"}'
        user = headers["Authorization"][len("Bearer tok-"):]
        u = urlsplit(url)
        table, q, body = u.path.rsplit("/", 1)[1], parse_qsl(u.query), json.loads(body) if body else None
        mine = [r for r in self.t[table] if r["user_id"] == user]
        if method == "GET":
            return 200, json.dumps(self._read(table, mine, q)).encode()
        if method == "POST":
            if table == "tg_rules":
                self.t[table] = [r for r in self.t[table] if r["user_id"] != body["user_id"]] + [body]
                return 201, b""
            self.n += 1
            row = {"id": self.n, "user_id": user, "pnl": 0, "open": True, "closed_at": None, **body}
            if "opened_at" in row:  # Supabase answers in UTC
                row["opened_at"] = datetime.fromisoformat(row["opened_at"]).astimezone(UTC).isoformat()
            self.t[table].append(row)
            return 201, json.dumps([row]).encode()
        hit = [r for r in mine if all(str(r[k]).lower() == v[3:] for k, v in q if v.startswith("eq."))]
        for r in hit:
            r.update(body)
        return 200, json.dumps(hit).encode()

    @staticmethod
    def _read(table, rows, q):
        q = dict(q)
        if "opened_at" in q:
            since = datetime.fromisoformat(q["opened_at"][4:])
            rows = [r for r in rows if datetime.fromisoformat(r["opened_at"]) >= since]
        if "order" in q:
            rows = sorted(rows, key=lambda r: [r[k.split(".")[0]] for k in q["order"].split(",")],
                          reverse=q["order"].endswith(".desc"))
        return rows[: int(q["limit"])] if "limit" in q else rows


def journal():
    fake = FakeSupabase()
    return SupabaseJournal("https://x.supabase.co", "pub", http=fake), fake


def test_rules_trades_and_audit_roundtrip_and_stay_per_trader():
    j, _ = journal()
    ann, bob = Caller("ann", "tok-ann"), Caller("bob", "tok-bob")
    assert j.set_rules(ann, {"max_trades": 2}).max_trades == 2
    assert j.rules(ann).max_trades == 2 and j.rules(bob).max_trades != 2
    from tradeguard.precheck import TradeRecord
    rec = TradeRecord(NOW, "RELIANCE", "EQ", "MIS", "BUY", 50, 750.0, 12.5, 6000.0, flags=("risk",), overridden=True)
    tid = j.add_trade(ann, rec)
    [got] = j.trades(ann)
    assert (got.id, got.name, got.qty, got.flags, got.overridden, got.opened_at) == (tid, "RELIANCE", 50, ("risk",), True, NOW)
    assert got.opened_at.utcoffset() == timedelta(hours=5, minutes=30)  # back in IST although stored in UTC
    assert j.trades(bob) == [] and j.trades(ann, since=NOW.date() + timedelta(days=1)) == []
    assert j.close_trade(bob, tid, -5, NOW) is False  # someone else's trade
    assert j.close_trade(ann, tid, -300, NOW) is True and j.close_trade(ann, tid, 1, NOW) is False
    assert j.trades(ann)[0].pnl == -300 and not j.trades(ann)[0].open
    j.log_check(ann, NOW, "ok", {"a": 1}, {"b": 2})
    j.log_check(ann, NOW, "bad", {"a": 3}, {"b": 4})
    assert [c["level"] for c in j.audit(ann, 1)] == ["bad"] and len(j.audit(ann)) == 2 and j.audit(bob) == []


def test_a_missing_token_or_missing_tables_is_a_clear_error_not_a_crash():
    j, fake = journal()
    try:
        j.rules("ann")
        raise AssertionError("expected StoreError")
    except StoreError as err:
        assert "Log in" in str(err)
    fake.fail = 404
    try:
        j.rules(Caller("ann", "tok-ann"))
        raise AssertionError("expected StoreError")
    except StoreError as err:
        assert "supabase.sql" in str(err) and "404" in str(err)


def test_the_whole_api_keeps_its_data_in_supabase(tmp_path):
    cfg = Config(tmp_path, None, supabase_url="https://x.supabase.co", supabase_anon_key="pub", store="supabase")
    app = App(cfg, llm=None, clock=lambda: NOW, fetch_user=lambda url, key, tok: {"id": tok[4:]})
    fake = app.journal.http = FakeSupabase()
    ann = {"Authorization": "Bearer tok-ann"}
    assert call(app, "PUT", "/api/rules", {"max_trades": 2}, ann)[1]["rules"]["max_trades"] == 2
    s, t = call(app, "POST", "/api/trades", {"order": EQ}, ann)
    assert s == 200 and call(app, "POST", f"/api/trades/{t['id']}/close", {"pnl": -300}, ann)[1]["pnl"] == -300
    assert call(app, "POST", "/api/check", {"order": EQ}, ann)[0] == 200
    assert len(call(app, "GET", "/api/audit", headers=ann)[1]["checks"]) == 1
    assert len(call(app, "GET", "/api/trades", headers=ann)[1]["trades"]) == 1
    assert call(app, "GET", "/api/trades", headers={"Authorization": "Bearer tok-bob"})[1]["trades"] == []
    assert not (tmp_path / "tradeguard.db").exists()  # nothing was written to the local file
    fake.fail = 500
    assert call(app, "GET", "/api/rules", headers=ann)[0] == 503  # a clean error, not a crash
