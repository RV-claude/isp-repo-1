import { useCallback, useEffect, useState } from "react";
import { api, AuthError, getSession, inr, netFetch, saveSession, setSignIn, setWakingListener } from "../api";
import { authClient, startAuth, takeOAuthError, toSession } from "./auth";
import type { CheckResult, Health, Level } from "../types";

interface ConsoleOrder {
  segment: "EQ" | "FUT" | "OPT";
  symbol: string;
  exchange: string;
  side: string;
  product: string;
  quantity: number;
  price: number;
  stop_loss?: number;
  expiry?: string;
  strike?: number;
  option_type?: string;
}
interface Quote { symbol: string; price: number; prev_close: number | null; as_of: string; source: string }
interface Instrument { symbol: string; name: string; exchange: string; last_close: number | null; fno: boolean }
interface CheckFull extends Omit<CheckResult, "level"> {
  level: Level;
  instrument: Instrument;
  data_as_of: string;
  exposure: number;
}
interface JournalTrade { id: number; opened_at: string; name: string; side: string; qty: number; risk: number; open: boolean; pnl?: number; overridden?: boolean }
type Say = (text: string, bad?: boolean) => void;

const RULES: [string, string][] = [
  ["capital", "Capital (₹)"], ["max_daily_loss", "Max daily loss (₹)"], ["max_risk", "Max risk per trade (₹)"],
  ["max_pos_pct", "Max position % of capital"], ["max_trades", "Max trades a day"], ["cooldown", "Cool-down after a loss (min)"],
];
const ICON: Record<string, string> = { ok: "✓", info: "i", warn: "!", bad: "✕" };
const REDIRECT = "https://isp-repo-1-six.vercel.app/app.html";

type Tab = "check" | "demo" | "broker";
const TABS: [Tab, string][] = [["check", "Check a trade"], ["demo", "Demo"], ["broker", "In a broker app"]];
const SRC: Record<Exclude<Tab, "check">, string> = { demo: "demo.html", broker: "broker/" };
const tabFromHash = (): Tab => (location.hash === "#demo" ? "demo" : location.hash === "#broker" ? "broker" : "check");

export function Console() {
  const [tab, setTab] = useState<Tab>(tabFromHash);
  useEffect(() => { const h = () => setTab(tabFromHash()); addEventListener("hashchange", h); return () => removeEventListener("hashchange", h); }, []);
  const go = (t: Tab) => { setTab(t); history.replaceState(null, "", t === "check" ? location.pathname + location.search : "#" + t); };
  const [health, setHealth] = useState<(Health & { ai?: boolean }) | null>(null);
  const [banner, setBanner] = useState("");
  const [gate, setGate] = useState<string | null>(null); // message while the sign-in gate shows
  const [ready, setReady] = useState(false);
  const [waking, setWaking] = useState(false);
  const [toast, setToast] = useState<{ text: string; bad: boolean } | null>(null);
  const say: Say = useCallback((text, bad = false) => setToast({ text, bad }), []);

  useEffect(() => { setWakingListener(setWaking); }, []);
  useEffect(() => { if (toast) { const t = setTimeout(() => setToast(null), 3500); return () => clearTimeout(t); } }, [toast]);

  const boot = useCallback(async () => {
    try {
      const h = await api<Health & { ai?: boolean }>("/api/health");
      setHealth(h);
      setSignIn(h.sign_in);
      await startAuth(() => void boot());
      const oauthError = takeOAuthError();
      if (h.login_required && !getSession()) {
        setReady(false);
        setGate(h.sign_in ? oauthError : "This server needs a sign-in, but sign-in is not set up on it yet (SUPABASE_URL and SUPABASE_ANON_KEY).");
        return;
      }
      setGate(null); setBanner(""); setReady(true);
    } catch (e) {
      if (e instanceof AuthError) { setReady(false); setGate(e.message === "Log in first." ? "" : e.message); return; }
      setBanner((e as Error).message);
    }
  }, []);
  useEffect(() => { void boot(); }, [boot]);

  const signOut = async () => {
    const c = authClient();
    if (c) { const { error } = await c.auth.signOut(); if (error) return say(error.message, true); }
    saveSession(null); location.reload();
  };

  return (
    <div className={"con" + (tab === "check" ? "" : " framed")}>
      {(waking || banner) && (
        <div id="banner">{waking ? "Waking up the TradeGuard server… (the free server sleeps when idle, this takes up to a minute)" : <Connect message={banner} say={say} />}</div>
      )}
      {toast && <div id="toast" className={toast.bad ? "bad" : ""}>{toast.text}</div>}
      <header>
        <b>TradeGuard</b>
        <span className="mu">Live check · explains, never advises, never places orders</span>
        <span className="hr">
          {health && <span className="chip"><i />Market {health.session.toLowerCase()} · data as of {health.data_as_of}{health.ai ? " · AI wording on" : ""}</span>}
          {ready && getSession() && <><span className="mu">{getSession()?.email}</span><a href="#" onClick={(e) => { e.preventDefault(); void signOut(); }}>Sign out</a></>}
          <a href="about.html">About</a>
        </span>
        <nav className="tabs" aria-label="Sections">
          {TABS.map(([k, l]) => <button key={k} className={k === tab ? "on" : ""} onClick={() => go(k)}>{l}</button>)}
        </nav>
      </header>
      {tab !== "check" && <iframe className="pane" key={tab} src={SRC[tab]} title={tab === "demo" ? "TradeGuard demo" : "TradeGuard inside a broker app"} />}
      {tab === "check" && gate !== null && <Gate message={gate} canSignIn={!!health?.sign_in} onDone={boot} />}
      {tab === "check" && ready && <Main say={say} />}
    </div>
  );
}

function Connect({ message, say }: { message: string; say: Say }) {
  const [url, setUrl] = useState("");
  const go = async (e: React.FormEvent) => {
    e.preventDefault();
    const u = url.trim().replace(/\/$/, "");
    if (!/^https:\/\/|^http:\/\/localhost(:\d+)?$/.test(u)) return say("Use an https:// address.", true);
    try {
      const r = await netFetch(u + "/api/health", {});
      if (!(await r.json()).status) throw 0;
      localStorage.setItem("tg_api", u); location.reload();
    } catch { say("That address did not answer as a TradeGuard server.", true); }
  };
  return (
    <>
      {message}
      <form onSubmit={go} style={{ display: "flex", gap: 8, marginTop: 8 }}>
        <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://your-tradeguard-server" style={{ flex: 1 }} />
        <button style={{ width: "auto", margin: 0, padding: "0 16px" }}>Connect</button>
      </form>
    </>
  );
}

function Gate({ message, canSignIn, onDone }: { message: string; canSignIn: boolean; onDone: () => void }) {
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [msg, setMsg] = useState<{ text: string; bad: boolean }>({ text: message, bad: !!message });
  const [busy, setBusy] = useState(false);
  useEffect(() => setMsg({ text: message, bad: !!message }), [message]);
  const c = authClient();

  const enter = async (kind: "in" | "up") => {
    if (!c) return setMsg({ text: "The sign-in service is unavailable. Refresh and try again.", bad: true });
    setMsg({ text: "One moment…", bad: false }); setBusy(true);
    try {
      const { data, error } = kind === "up" ? await c.auth.signUp({ email, password: pw }) : await c.auth.signInWithPassword({ email, password: pw });
      if (error) throw error;
      if (!data.session) return setMsg({ text: "Account created. Check your email to confirm it, then sign in.", bad: false });
      saveSession(toSession(data.session)); setPw(""); onDone();
    } catch (e) { setMsg({ text: (e as Error).message, bad: true }); }
    finally { setBusy(false); }
  };
  const google = async () => {
    if (!c) return setMsg({ text: "The sign-in service is unavailable. Refresh and try again.", bad: true });
    setBusy(true); setMsg({ text: "Connecting to Google…", bad: false });
    try {
      const { error } = await c.auth.signInWithOAuth({ provider: "google", options: { redirectTo: REDIRECT } });
      if (error) throw error;
    } catch (e) { setMsg({ text: (e as Error).message || "Could not start Google sign-in.", bad: true }); setBusy(false); }
  };

  return (
    <div id="gate">
      <div className="card">
        <h2>Sign in</h2>
        <p className="mu" style={{ marginTop: 0 }}>Your rules and journal are saved to your own account.</p>
        {canSignIn && (
          <form onSubmit={(e) => { e.preventDefault(); void enter("in"); }}>
            <label>Email</label>
            <input type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} />
            <label>Password</label>
            <input type="password" autoComplete="current-password" minLength={6} required value={pw} onChange={(e) => setPw(e.target.value)} />
            <div className="row">
              <button type="submit" disabled={busy}>Sign in</button>
              <button type="button" className="s" disabled={busy} onClick={(e) => { if (e.currentTarget.form?.reportValidity()) void enter("up"); }}>Create account</button>
            </div>
            <div className="row"><button type="button" className="s" disabled={busy} onClick={() => void google()}>Continue with Google</button></div>
          </form>
        )}
        <div className={"m" + (msg.bad ? " bad" : "")}>{canSignIn ? msg.text : message}</div>
      </div>
    </div>
  );
}

const blank = { segment: "EQ", exchange: "NSE", side: "BUY", product: "MIS", symbol: "", quantity: "1", price: "", stop: "", expiry: "", strike: "", option_type: "CE" };

function Main({ say }: { say: Say }) {
  const [f, setF] = useState(blank);
  const set = (k: keyof typeof blank, v: string) => setF((p) => ({ ...p, [k]: v }));
  const [rules, setRules] = useState<Record<string, string>>({});
  const [saved, setSaved] = useState(false);
  const [sug, setSug] = useState<Instrument[]>([]);
  const [quote, setQuote] = useState<Quote | null>(null);
  const [res, setRes] = useState<{ r?: CheckFull; error?: string; busy?: boolean } | null>(null);
  const [last, setLast] = useState<ConsoleOrder | null>(null);
  const [noted, setNoted] = useState(false);
  const [trades, setTrades] = useState<JournalTrade[]>([]);
  const [closing, setClosing] = useState<{ id: number; pl: string } | null>(null);
  const [review, setReview] = useState<{ text: string; bad: boolean } | null>(null);

  const loadJournal = useCallback(async () => {
    try { setTrades((await api<{ trades: JournalTrade[] }>("/api/trades")).trades); } catch { /* the rules call reports problems */ }
  }, []);
  useEffect(() => {
    void (async () => {
      try {
        const r = (await api<{ rules: Record<string, number> }>("/api/rules")).rules;
        setRules(Object.fromEntries(RULES.map(([k]) => [k, String(r[k])])));
      } catch (e) { say((e as Error).message, true); }
      void loadJournal();
    })();
  }, [loadJournal, say]);

  useEffect(() => {
    const v = f.symbol.trim();
    if (v.length < 2) { setSug([]); return; }
    const t = setTimeout(async () => {
      try { setSug((await api<{ results: Instrument[] }>("/api/instruments?q=" + encodeURIComponent(v))).results.slice(0, 6)); } catch { /* ignore */ }
    }, 200);
    return () => clearTimeout(t);
  }, [f.symbol]);

  // Delayed price for the symbol, shown beside the price box. It is only shown; checks use the price the trader types.
  useEffect(() => {
    const v = f.symbol.trim().toUpperCase();
    setQuote(null);
    if (v.length < 2) return;
    let live = true;
    const load = async () => { try { const q = (await api<{ quote: Quote | null }>("/api/quote?symbol=" + encodeURIComponent(v))).quote; if (live) setQuote(q); } catch { /* no price: say nothing */ } };
    const t = setTimeout(() => void load(), 400), iv = setInterval(() => void load(), 60000);
    return () => { live = false; clearTimeout(t); clearInterval(iv); };
  }, [f.symbol]);

  const eq = f.segment === "EQ";
  const changeSegment = (s: string) => setF((p) => ({ ...p, segment: s, product: s === "EQ" ? "MIS" : "NRML" }));

  const check = async (form = f) => {
    const o: ConsoleOrder = { segment: form.segment as ConsoleOrder["segment"], symbol: form.symbol, exchange: form.exchange, side: form.side, product: form.product, quantity: Number(form.quantity), price: Number(form.price) };
    if (form.stop) o.stop_loss = Number(form.stop);
    if (o.segment !== "EQ") { o.expiry = form.expiry; if (o.segment === "OPT") { o.strike = Number(form.strike); o.option_type = form.option_type; } }
    setSug([]); setRes({ busy: true }); setNoted(false);
    try { const r = await api<CheckFull>("/api/check", { order: o }); setLast(o); setRes({ r }); }
    catch (e) { setRes({ error: (e as Error).message }); }
  };
  const example = () => {
    const ex = { ...blank, symbol: "RELIANCE", quantity: "50", price: "1240", stop: "1225" }; // a made-up trade
    setF(ex); void check(ex);
  };
  const saveRules = async () => {
    try {
      await api("/api/rules", Object.fromEntries(RULES.map(([k]) => [k, Number(rules[k])])), "PUT");
      setSaved(true); say("Your rules are saved."); setTimeout(() => setSaved(false), 1500);
    } catch (e) { say((e as Error).message, true); }
  };
  const place = async () => {
    try { await api("/api/trades", { order: last }); setNoted(true); say("Noted in your journal."); void loadJournal(); }
    catch (e) { say((e as Error).message, true); }
  };
  const closeTrade = async () => {
    if (!closing) return;
    if (closing.pl === "" || isNaN(Number(closing.pl))) return say("Type the profit or loss in rupees.", true);
    try { await api(`/api/trades/${closing.id}/close`, { pnl: Number(closing.pl) }); setClosing(null); say("Trade closed."); void loadJournal(); }
    catch (e) { say((e as Error).message, true); }
  };
  const weekly = async () => {
    try { const r = await api<{ text?: string; summary?: string }>("/api/review"); setReview({ text: r.text || r.summary || JSON.stringify(r), bad: false }); }
    catch (e) { setReview({ text: (e as Error).message, bad: true }); }
  };

  const r = res?.r;
  return (
    <main>
      <section>
        <div className="card" onKeyDown={(e) => { if (e.key === "Enter" && e.target instanceof HTMLInputElement) { e.preventDefault(); void check(); } }}>
          <h2>Planned trade</h2>
          <div className="row">
            <div><label>Segment</label><select value={f.segment} onChange={(e) => changeSegment(e.target.value)}><option value="EQ">Shares</option><option value="FUT">Futures</option><option value="OPT">Options</option></select></div>
            <div><label>Exchange</label><select value={f.exchange} onChange={(e) => set("exchange", e.target.value)}><option>NSE</option><option>BSE</option></select></div>
          </div>
          <label>Symbol</label>
          <div className="sw">
            <input autoComplete="off" placeholder="RELIANCE, NIFTY…" value={f.symbol} onChange={(e) => set("symbol", e.target.value)} />
            {sug.length > 0 && <div id="sug">{sug.map((x) => <div key={x.symbol} onClick={() => { set("symbol", x.symbol); setSug([]); }}>{x.symbol} <span className="mu">{x.name}{x.fno ? " · F&O" : ""}</span></div>)}</div>}
          </div>
          <div className="row">
            <div><label>Side</label><select value={f.side} onChange={(e) => set("side", e.target.value)}><option>BUY</option><option>SELL</option></select></div>
            <div><label>Product</label><select value={f.product} onChange={(e) => set("product", e.target.value)}><option>MIS</option><option>CNC</option><option>NRML</option></select></div>
          </div>
          <div className="row">
            <div><label>{eq ? "Quantity (shares)" : "Quantity (lots)"}</label><input type="number" min={1} value={f.quantity} onChange={(e) => set("quantity", e.target.value)} /></div>
            <div><label>Price (₹)</label><input type="number" step="0.05" value={f.price} onChange={(e) => set("price", e.target.value)} />
              {quote && <small className="mu" style={{ display: "block", marginTop: 4 }}>Market price {inr(quote.price)}, delayed (as of {quote.as_of.slice(11, 16)} IST) <a href="#" onClick={(e) => { e.preventDefault(); set("price", String(quote.price)); }}>use it</a></small>}</div>
          </div>
          <label>Stop-loss (₹)</label>
          <input type="number" step="0.05" value={f.stop} onChange={(e) => set("stop", e.target.value)} />
          {!eq && (
            <div>
              <div className="row">
                <div><label>Expiry</label><input type="date" value={f.expiry} onChange={(e) => set("expiry", e.target.value)} /></div>
                {f.segment === "OPT" && <div><label>Strike (options)</label><input type="number" value={f.strike} onChange={(e) => set("strike", e.target.value)} /></div>}
              </div>
              {f.segment === "OPT" && <div><label>Option type</label><select value={f.option_type} onChange={(e) => set("option_type", e.target.value)}><option>CE</option><option>PE</option></select></div>}
            </div>
          )}
          <button disabled={!!res?.busy} onClick={() => void check()}>Check this trade</button>
          <small className="mu">The price you enter is the one checked. The market price shown comes from a free source, about 15 minutes late, and is for reference only. Reference closes come from NSE end-of-day files.</small>
        </div>
        <div className="card">
          <h2>Your risk rules</h2>
          {RULES.map(([k, l]) => <div key={k}><label>{l}</label><input type="number" value={rules[k] ?? ""} onChange={(e) => setRules((p) => ({ ...p, [k]: e.target.value }))} /></div>)}
          <button className="s" onClick={() => void saveRules()}>{saved ? "Saved ✓" : "Save rules"}</button>
        </div>
      </section>
      <section>
        <div className="card">
          <h2>Result</h2>
          {!res && <><p className="mu">Fill in the trade and press Check.</p><div className="ex"><button className="s" onClick={example}>Try an example (made-up trade)</button></div></>}
          {res?.busy && <p className="mu">Checking…</p>}
          {res?.error && <p className="bad">{res.error}</p>}
          {r && <Result r={r} noted={noted} onPlace={() => void place()} />}
        </div>
        <div className="card">
          <h2>Journal</h2>
          {trades.length === 0 ? <div className="mu">Nothing yet.</div> : trades.map((t) => (
            <div className="chk" key={t.id}><span>•</span>
              <div>
                {t.opened_at.slice(0, 16).replace("T", " ")} · <b>{t.name}</b> {t.side} {t.qty} · risk {inr(t.risk)} ·{" "}
                {!t.open ? "P&L " + inr(t.pnl ?? 0) : closing?.id === t.id ? (
                  <span className="cl">
                    <input type="number" step="0.01" autoFocus placeholder="P&L ₹ (− for a loss)" value={closing.pl} onChange={(e) => setClosing({ id: t.id, pl: e.target.value })} />
                    <button onClick={() => void closeTrade()}>Save</button>
                  </span>
                ) : <a href="#" className="warn" onClick={(e) => { e.preventDefault(); setClosing({ id: t.id, pl: "" }); }}>close with P&amp;L…</a>}
                {t.overridden && <span className="warn"> · placed despite a warning</span>}
              </div>
            </div>
          ))}
          <button className="s" onClick={() => void weekly()}>Weekly review</button>
          {review && (review.bad ? <p className="bad">{review.text}</p> : <div className="ag" style={{ whiteSpace: "pre-wrap" }}>{review.text}</div>)}
        </div>
      </section>
    </main>
  );
}

function Result({ r, noted, onPlace }: { r: CheckFull; noted: boolean; onPlace: () => void }) {
  const t = r.team, i = r.instrument;
  return (
    <>
      <div>
        <span className={"pill " + r.level} style={{ border: "1px solid currentColor" }}>{t ? t.action : r.level.toUpperCase()}</span>
        <b> {i.name}</b> <span className="mu">{i.exchange} · last close {i.last_close ? inr(i.last_close) : "n/a"} · data as of {r.data_as_of}</span>
      </div>
      <div className="nums">
        <div><small>Money at risk</small>{inr(r.risk)}</div>
        <div><small>Exposure</small>{inr(r.exposure)}</div>
        <div><small>Margin needed</small>{inr(r.margin_required)}</div>
        <div><small>Round-trip charges</small>{inr(r.charges.total)}</div>
        <div><small>Largest size within your rules</small>{r.safe_qty}</div>
      </div>
      {t?.agents.map((a) => (
        <div className="ag" key={a.id}><b>{a.name}</b> <span className={a.level}>{a.level}</span> <small className="mu">{a.id === "news" ? "news feed" : a.source === "ai" ? "AI wording" : "rules wording"}</small><br /><span style={{ whiteSpace: "pre-line" }}>{a.text}</span>{a.note && a.id === "news" && <small className="mu" style={{ display: "block" }}>{a.note}</small>}</div>
      ))}
      {t && <div className="ag" style={{ borderColor: "var(--ac)" }}><b>Supervisor</b><br />{t.supervisor.text}</div>}
      <h2 style={{ marginTop: 14 }}>Every check</h2>
      {r.checks.map((c) => <div className="chk" key={c.name}><span className={c.level}>{ICON[c.level]}</span><div><b>{c.name}</b> <span className="mu">{c.text}</span></div></div>)}
      <button className="s" disabled={noted} onClick={onPlace}>{noted ? "Noted in your journal ✓" : "I placed this order in my broker app → note it in my journal"}</button>
      <small className="mu">{r.disclaimer}</small>
    </>
  );
}
