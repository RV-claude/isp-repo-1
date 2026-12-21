import { useEffect, useMemo, useState } from "react";
import { api, AuthError, params, setSignIn, setWakingListener } from "./api";
import { Panel } from "./Panel";
import { Ticket, type Form } from "./Ticket";
import { Watchlist } from "./Watchlist";
import { useCheck } from "./useCheck";
import type { Health, Order, Quote, Variant } from "./types";

const WATCHLIST = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "ITC", "LT"];
const VARIANTS: { id: Variant; label: string }[] = [
  { id: "a", label: "A · Side dock" },
  { id: "b", label: "B · Bottom sheet" },
  { id: "c", label: "C · Inline strip" },
];

function initialVariant(): Variant {
  const v = (params.get("variant") || (innerWidth <= 860 ? "b" : "a")).toLowerCase();
  return v === "b" || v === "c" ? v : "a";
}

export function App() {
  const [variant] = useState<Variant>(initialVariant);
  const [health, setHealth] = useState<Health | null>(null);
  const [quotes, setQuotes] = useState<Quote[] | null>(null);
  const [loadError, setLoadError] = useState("");
  const [needLogin, setNeedLogin] = useState(false);
  const [waking, setWaking] = useState(false);
  const [toast, setToast] = useState<{ text: string; bad: boolean } | null>(null);
  const [quote, setQuote] = useState<Quote | null>(null);
  const [form, setForm] = useState<Form>({ side: "BUY", qty: "10", price: "", product: "MIS", stop: "" });
  const [placing, setPlacing] = useState(false);

  useEffect(() => { document.body.className = "v-" + variant; }, [variant]);
  useEffect(() => { setWakingListener(setWaking); }, []);
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 3500);
    return () => clearTimeout(t);
  }, [toast]);

  const pick = (q: Quote) => {
    setQuote(q);
    setForm((f) => ({ ...f, qty: "10", price: q.last_close ? String(q.last_close) : "", stop: "" }));
    if (innerWidth <= 860) setTimeout(() => document.getElementById("ticket")?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
  };

  useEffect(() => {
    (async () => {
      try {
        const h = await api<Health>("/api/health");
        setSignIn(h.sign_in);
        setHealth(h);
        const rs = (await api<{ results: Quote[] }>("/api/instruments?symbols=" + WATCHLIST.join(","))).results;
        setQuotes(rs);
        const want = params.get("stock")?.toUpperCase();
        const hit = rs.find((x) => x.symbol === want);
        if (hit) pick(hit);
      } catch (e) {
        if (e instanceof AuthError) setNeedLogin(true);
        else setLoadError(e instanceof Error ? e.message : String(e));
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const order: Order | null = useMemo(() => {
    if (!quote) return null;
    const o: Order = { segment: "EQ", symbol: quote.symbol, exchange: "NSE", side: form.side, product: form.product, quantity: Number(form.qty), price: Number(form.price) };
    if (form.stop) o.stop_loss = Number(form.stop);
    return o;
  }, [quote, form]);
  const check = useCheck(needLogin ? null : order);
  useEffect(() => { if (check.kind === "auth") setNeedLogin(true); }, [check.kind]);

  const level = check.kind === "ok" ? check.result.level : check.kind === "busy" && check.last ? check.last.level : "ok";
  const label = `${level === "ok" ? "" : "Place anyway · "}${form.side === "BUY" ? "Buy" : "Sell"} ${form.qty || ""} · ${quote?.symbol ?? ""}`;
  const fit = (n: number) => setForm((f) => ({ ...f, qty: String(n) }));
  const panel = <Panel state={check} qty={Number(form.qty)} variant={variant} onFit={fit} />;

  async function place() {
    if (!order) return;
    setPlacing(true);
    try {
      await api("/api/check", { order }); // the full check, with the agent team, goes in the check log
      await api("/api/trades", { order });
      setToast({ text: "Noted in your TradeGuard journal. A real broker would place the order now.", bad: false });
    } catch (e) {
      if (e instanceof AuthError) setNeedLogin(true);
      else setToast({ text: e instanceof Error ? e.message : String(e), bad: true });
    }
    setPlacing(false);
  }

  const withQ = params.get("api") ? "&api=" + encodeURIComponent(params.get("api")!) : "";
  return (
    <>
      {waking && <div id="banner">Waking up the TradeGuard server… the free plan sleeps when idle, so the first load can take up to a minute.</div>}
      {toast && <div id="toast" className={toast.bad ? "bad" : ""}>{toast.text}</div>}
      <header className="top">
        <b>Demo Broker</b>
        <span className="proto">PROTOTYPE · a mock broker app · nothing is sent to any exchange</span>
        <span className="hr">
          {health && <span className="chip">Market {health.session.toLowerCase()} · data as of {health.data_as_of}</span>}
          <a href="../app.html">Live console</a>
          <a href="../">← TradeGuard site</a>
        </span>
      </header>
      <div id="app">
        <Watchlist quotes={quotes} selected={quote?.symbol ?? null} onPick={pick} />
        <main id="tk" className="card">
          {needLogin ? (
            <div id="gate">
              <p><b>TradeGuard needs you signed in</b><br /><span className="fine">Your rules and journal are saved to your own account.</span></p>
              <a href="../#login">Sign in</a>
            </div>
          ) : quote ? (
            <Ticket quote={quote} form={form} onChange={setForm} label={label} tone={level === "ok" ? "" : level} busy={placing} onPlace={place}>
              {variant === "c" && panel}
            </Ticket>
          ) : (
            <div id="empty">{loadError || "Pick a stock from the watchlist to open its order ticket."}</div>
          )}
        </main>
        {quote && !needLogin && variant !== "c" && panel}
      </div>
      <nav id="vbar">
        <span className="lab">Where should TradeGuard sit?</span>
        {VARIANTS.map((v) => (
          <a key={v.id} href={`?variant=${v.id}${withQ}`} className={v.id === variant ? "on" : ""}>{v.label}</a>
        ))}
      </nav>
    </>
  );
}
