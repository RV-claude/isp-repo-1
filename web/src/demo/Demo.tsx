import { useEffect, useMemo, useRef, useState } from "react";
import {
  DAYS, DEF_RULES, IDX, SCEN, START_CLOCK, START_DAY, SYS, STEP, addDyn, allDays, buildChain, check, charges, closedTrade, dayLabel, dynEquity, expiries, expiringToday, fixSel, futuresInst,
  iso, inr, instInfoText, lab, lotFor, lossToday, marginFree, marginReq, netToday, optionInst, riskOf, seedToday, session, spotOf, inr2, tradeFromResult, tstr, value, weekTemplate,
  type Ctx, type Inst, type Order, type Prod, type Rules, type RuleKey, type Sel, type Side, type Ex, type Trade,
} from "./engine";
import { N, eqMap, foMap, initialInsts } from "./data";
import { Search } from "./Search";
import { ChainCard } from "./Chain";
import { VerdictBody, type Note } from "./Verdict";
import { TeamCard, useTeam, type Sample } from "./Team";
import { Journal, MarketRules, RulesCard, WeekCard } from "./Panels";

const loadRules = (): Rules => { try { return { ...DEF_RULES, ...(JSON.parse(localStorage.getItem("tg_rules") || "null") || {}) }; } catch { return { ...DEF_RULES }; } };
const saveRules = (r: Rules) => { try { localStorage.setItem("tg_rules", JSON.stringify(r)); } catch { /* storage unavailable */ } };
const parseTime = (v: string) => { const [h, m] = (v || "11:05").split(":").map(Number); return h * 60 + m; };
const inTop = () => { try { return window.top === window; } catch { return false; } };

function Seg({ id, label, cls, opts, value, disabled, onPick }: { id: string; label: string; cls?: string; opts: [string, string][]; value: string; disabled?: (v: string) => boolean; onPick: (v: string) => void }) {
  return <div className={"seg" + (cls ? " " + cls : "")} id={id} role="group" aria-label={label}>{opts.map(([v, t]) => <button key={v} data-v={v} aria-pressed={v === value} disabled={disabled?.(v)} onClick={() => onPick(v)}>{t}</button>)}</div>;
}

export function Demo() {
  const [rules, setRules] = useState<Rules>(loadRules), [rulesKey, setRulesKey] = useState(0);
  const [trades, setTrades] = useState<Trade[]>(seedToday), [clock, setClock] = useState(START_CLOCK), [timeText, setTimeText] = useState(tstr(START_CLOCK)), [dayI, setDayI] = useState(START_DAY);
  const [insts, setInsts] = useState<Inst[]>(initialInsts), [instId, setInstId] = useState("RELIANCE");
  const [sel, setSel] = useState<Sel>({ side: "BUY", ex: "NSE", prod: "MIS" });
  const [qty, setQty] = useState("50"), [price, setPrice] = useState(String(initialInsts()[0].px)), [sl, setSl] = useState("");
  const [note, setNote] = useState<Note | null>(null), [infoNote, setInfoNote] = useState<string | null>(null), [weekNote, setWeekNote] = useState<string | null>(null), [weekBusy, setWeekBusy] = useState(false);
  const [chU, setChU] = useState(""), [chS, setChS] = useState(""), [chV, setChV] = useState(""), [chE, setChE] = useState("");
  const [sample, setSample] = useState<Sample | null>(null);
  const instRef = useRef<HTMLSelectElement>(null);

  const ctx: Ctx = useMemo(() => ({ rules, trades, clock, dayI }), [rules, trades, clock, dayI]);
  const ctxRef = useRef(ctx); ctxRef.current = ctx;
  const I = insts.find((i) => i.id === instId) || insts[0];
  const order: Order = { I, side: sel.side, ex: sel.ex, prod: sel.prod, qty: Math.max(0, Math.floor(+qty || 0)), px: +price || 0, sl: sl === "" ? null : +sl };
  const res = order.qty && order.px ? check(order, ctx) : null;
  const team = useTeam(() => ctxRef.current, sample, note ? null : res);

  useEffect(() => { (async () => { try { const c = (window as unknown as { claude?: { use?: (n: string) => Promise<Sample> } }).claude; if (c && c.use) setSample(await c.use("sample")); } catch { setSample(null); } })(); }, []);

  const live = () => setNote(null);
  const syncTime = (c: number) => { setClock(c); setTimeText(tstr(c)); };
  const pickInst = (X: Inst, prod?: Prod) => { setInstId(X.id); setPrice(X.px ? String(X.px) : ""); setQty(String(X.lot > 1 ? 1 : 50)); setSl(""); setInfoNote(null); setSel((s) => { const f = fixSel(X, s); return prod ? { ...f, prod } : f; }); live(); };
  const [ss, sl2] = session(clock, dayI);

  const onRule = (k: RuleKey, v: number | boolean) => { const n = { ...rules, [k]: v }; setRules(n); saveRules(n); live(); };
  const onDay = (i: number) => { setDayI(i); setInfoNote(null); setSel((s) => fixSel(I, s)); live(); };
  const onScen = (i: number) => {
    const S = SCEN[i], s = S.set, X = insts.find((x) => x.id === s.inst)!;
    setDayI(S.day); syncTime(parseTime(S.time)); setInstId(X.id);
    let n = fixSel(X, sel); if (s.ex) n = { ...n, ex: s.ex }; n = { ...n, prod: s.prod, side: s.side }; setSel(fixSel(X, n));
    setQty(String(s.qty)); setPrice(String(s.price)); setSl(String(s.sl)); setInfoNote(null); live();
  };
  const onPlace = () => {
    if (!res) return;
    setTrades([...trades, tradeFromResult(res, clock)]); syncTime(clock + 3); setWeekNote(null);
    setNote({ kind: "placed", ovr: res.lv !== "ok", mr: res.mr });
  };
  const onClose = (i: number, how: "win" | "loss") => { setTrades(trades.map((t, j) => (j === i ? closedTrade(t, how) : t))); syncTime(clock + 6); setWeekNote(null); live(); };
  const onReset = () => {
    try { localStorage.removeItem("tg_rules"); } catch { /* ignore */ }
    setRules(loadRules()); setRulesKey((k) => k + 1); setTrades(seedToday()); setDayI(START_DAY); syncTime(START_CLOCK); setWeekNote(null);
    setSel({ side: "BUY", ex: "NSE", prod: "MIS" });
    const R = insts.find((x) => x.id === "RELIANCE")!; setInstId(R.id); setPrice(R.px ? String(R.px) : ""); setQty("50"); setSl(""); setInfoNote(null); live();
  };
  const onUse = (raw: string) => {
    const s = raw.trim().toUpperCase(); if (!s) return;
    const cur = insts.find((i) => i.id === s && i.seg === "EQ"), r = eqMap.get(s), fo = foMap.has(s);
    let target: Inst | undefined = cur;
    if (!cur && r) { target = dynEquity(s, r, N.px); setInsts(addDyn(insts, target)); }
    else if (!cur && !fo) { setInfoNote(`No NSE-listed share or F&O underlying matches "${raw.trim()}". BSE-only companies are not in this list.`); return; }
    if (target) pickInst(target);
    if (fo) { setChU(s); commitChain(s); setInfoNote((target ? instInfoText(target, ctx, N.pxDate) + " · " : "") + "This is an F&O underlying: see the option chain below."); }
  };

  // ---- Option chain ----
  const chainSym = (t: string) => { const s = t.trim().toUpperCase(); return foMap.has(s) ? s : null; };
  const commitChain = (t: string) => { const s = chainSym(t); setChS(s ? String(spotOf(s, N)) : ""); setChV(s ? (STEP[s] ? "15" : "30") : ""); };
  const sym = chainSym(chU);
  const exps = sym ? expiries(sym, ctx).map((e) => ({ value: iso(e), label: `${lab(e)} · lot ${lotFor(sym, e, N)}` })) : [];
  const ev = exps.some((x) => x.value === chE) ? chE : exps[0]?.value || "";
  const chain = sym ? buildChain(sym, +chS, +chV, ev, ctx, N) : { rows: [], info: "" };
  const chainInfo = sym ? chain.info : chU ? "That is not an F&O underlying in NSE's lot-size file." : "Pick an underlying to see its simulated chain.";
  const loadDyn = (X: Inst) => { setInsts(addDyn(insts, X)); pickInst(X, "NRML"); instRef.current?.scrollIntoView({ behavior: "smooth", block: "center" }); };

  const aiWeek = async () => {
    const days = allDays(ctx);
    if (!sample) { setWeekNote("Review Agent (rule engine, Claude not available here):\n" + weekTemplate(days, rules)); return; }
    setWeekBusy(true); setWeekNote("Review Agent is reading your week…");
    const data = { rules, sessions: days, todayTrades: trades.map((t) => ({ time: tstr(t.t), instrument: t.nm, product: t.prod, risk: t.risk, charges: t.chg, pnl: t.open ? null : t.pnl, flags: t.flags, overridden: !!t.ovr })) };
    try { const out = await sample(SYS.replace("At most 4 short sentences", "At most 6 short sentences") + "\n\nWrite a weekly behaviour review: the biggest pattern, what it cost in rupees including charges, and one specific habit to try next week. Data:\n" + JSON.stringify(data), { modelTier: "quick", cache: false, onText: ({ text }) => setWeekNote(text) }); setWeekNote(out.text); }
    catch { setWeekNote(null); }
    setWeekBusy(false);
  };

  const p = netToday(ctx), u = rules.maxDailyLoss ? Math.min(100, lossToday(ctx) / rules.maxDailyLoss * 100) : 0;
  const shown = note ? null : res;
  return (
    <>
      {inTop() && <a href="./" style={{ display: "block", padding: "10px 16px", background: "#000", color: "#8fe39a", textDecoration: "none", fontWeight: 600, borderBottom: "1px solid #222" }}>← Back to the TradeGuard site</a>}
      <header>
        <div className="wrap">
          <div className="top">
            <div>
              <div className="logo"><svg width="36" height="36" viewBox="0 0 40 40" aria-hidden="true" style={{ color: "var(--acc)" }}><path d="M20 3 35 9v10c0 9-6.5 15.5-15 18C11.5 34.5 5 28 5 19V9z" fill="none" stroke="currentColor" strokeWidth="3" /><path d="m12 22 6 5 10-12" fill="none" stroke="currentColor" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" /></svg><h1>TradeGuard</h1></div>
              <div className="tag">A team of AI agents that checks every NSE and BSE order before you place it. You always make the final call.</div>
            </div>
            <div className="sess">
              <label className="small mute" htmlFor="day">Session</label>
              <select id="day" aria-label="Trading day" value={dayI} onChange={(e) => onDay(+e.target.value)}>{DAYS.map((d, i) => <option key={i} value={i}>{dayLabel(d)}</option>)}</select>
              <input id="time" type="time" step="60" aria-label="Session time" value={timeText} onChange={(e) => { setTimeText(e.target.value); setClock(parseTime(e.target.value)); live(); }} />
              <button id="reset" onClick={onReset}>Reset demo</button>
            </div>
          </div>
          <div className="ticker" id="ticker">
            <span className={"mkt v-" + sl2}>NSE/BSE {ss}</span>
            {IDX.map((x) => <span key={x.n}>{x.n} <b>{x.v.toLocaleString("en-IN")}</b> <span className={x.c < 0 ? "neg" : "pos"}>{x.c > 0 ? "+" : ""}{x.c}%</span></span>)}
            <span className="mute">{expiringToday(ctx)}</span>
          </div>
          <div className="stats">
            <div className="card stat"><span className="mute small">Capital</span><b id="sCap">{inr(rules.capital)}</b></div>
            <div className="card stat"><span className="mute small">Margin available</span><b id="sMar">{inr(marginFree(ctx))}</b></div>
            <div className="card stat"><span className="mute small">Today's net P&amp;L (after charges)</span><b id="sPnl" className={p < 0 ? "neg" : "pos"}>{inr(p)}</b></div>
            <div className="card stat"><span className="mute small">Daily loss limit used</span><b id="sLim">{Math.round(u)}%</b><div className="meter"><i id="sBar" style={{ width: u + "%", background: u >= 80 ? "var(--bad)" : "var(--warn)" }} /></div></div>
            <div className="card stat"><span className="mute small">Trades today</span><b id="sTr">{trades.length + " / " + rules.maxTrades}</b></div>
          </div>
          <div className="small mute" style={{ marginTop: 8 }}>Demo account. Trades and the ban list are sample data. Share and index prices are NSE's official closing prices for 16 Dec 2026 (the last session), not live. Option prices are simulated. Share list (2,656 NSE-listed companies) and F&amp;O lot sizes (224 underlyings) are NSE's official files as of 17 Dec 2026; BSE-only companies are not included. Option chains are simulated, not live. Charges use 2026 rates for a typical discount broker. Not investment advice.</div>
        </div>
      </header>

      <main className="wrap">
        <div className="grid">
          <section className="card" aria-labelledby="tkH">
            <div style={{ display: "flex", justifyContent: "space-between", gap: 10, alignItems: "baseline", flexWrap: "wrap" }}><h2 id="tkH">New order</h2><span className="small mute">Checks update as you type</span></div>
            <div className="form">
              <Search onUse={onUse} />
              <label className="full">Instrument
                <select id="inst" ref={instRef} value={I.id} onChange={(e) => pickInst(insts.find((x) => x.id === e.target.value)!)}>
                  {(["EQ", "FUT", "OPT"] as const).map((s) => <optgroup key={s} label={{ EQ: "Shares (cash market)", FUT: "Futures", OPT: "Options" }[s]}>{insts.filter((i) => i.seg === s).map((i) => <option key={i.id} value={i.id}>{i.name}{i.lot > 1 ? " · lot " + i.lot : ""}</option>)}</optgroup>)}
                </select></label>
              <div className="f">Exchange<Seg id="exSeg" label="Exchange" opts={[["NSE", "NSE"], ["BSE", "BSE"]]} value={sel.ex} disabled={() => I.seg !== "EQ" || !!I.dyn} onPick={(v) => { setSel({ ...sel, ex: v as Ex }); live(); }} /></div>
              <div className="f">Side<Seg id="sideSeg" cls="side" label="Side" opts={[["BUY", "Buy"], ["SELL", "Sell"]]} value={sel.side} onPick={(v) => { setSel({ ...sel, side: v as Side }); live(); }} /></div>
              <div className="f full">Product<Seg id="prodSeg" label="Product" opts={[["CNC", "CNC · delivery"], ["MIS", "MIS · intraday"], ["NRML", "NRML · F&O carry"]]} value={sel.prod} disabled={(v) => (I.seg === "EQ" && v === "NRML") || (I.seg !== "EQ" && v === "CNC")} onPick={(v) => { setSel({ ...sel, prod: v as Prod }); live(); }} /></div>
              <label><span id="qtyL">{I.lot > 1 ? "Lots" : "Quantity"}</span><input id="qty" type="number" min="1" step="1" inputMode="numeric" value={qty} onChange={(e) => { setQty(e.target.value); live(); }} /></label>
              <label>Price (₹)<input id="price" type="number" min="0" step="0.05" inputMode="decimal" value={price} onChange={(e) => { setPrice(e.target.value); live(); }} /></label>
              <label className="full">Stop-loss (₹), blank for none<input id="sl" type="number" min="0" step="0.05" inputMode="decimal" value={sl} onChange={(e) => { setSl(e.target.value); live(); }} /></label>
            </div>
            <div className="hint" id="instInfo">{infoNote ?? instInfoText(I, ctx, N.pxDate)}</div>
            <div className="calc" id="calc">{order.qty && order.px ? (() => { const r = riskOf(order), ch = charges(order); return <><div>Exposure<b>{inr(value(order))}</b></div><div>Margin needed<b>{inr(marginReq(order))}</b></div><div>Money at risk<b>{inr(r.risk)}</b></div><div>Charges (round trip)<b>{inr2(ch.total)}</b></div></>; })() : null}</div>
            <h3 style={{ marginTop: 18 }}>Demo scenarios</h3>
            <div className="scen" id="scen">{SCEN.map((s, i) => <button key={i} data-s={i} onClick={() => onScen(i)}>{s.l}</button>)}</div>
          </section>

          <section className="card" aria-labelledby="vH" aria-live="polite">
            <h2 id="vH">Agent check</h2>
            <div id="vBody">
              <VerdictBody res={shown} note={note} ctx={ctx} onPlace={onPlace} onCancel={() => setNote({ kind: "cancelled" })} onResize={() => { setQty(String(res!.safe)); live(); }}
                onTeam={() => { void team.run(res); document.getElementById("tH")?.scrollIntoView({ behavior: "smooth", block: "start" }); }} />
            </div>
          </section>
        </div>

        <ChainCard u={chU} s={chS} v={chV} e={ev} expiries={exps} chain={chain} info={chainInfo}
          onU={(v, commit) => { setChU(v); if (commit) commitChain(v); }} onS={setChS} onV={setChV} onE={setChE}
          onPremium={(o, k, px) => loadDyn(optionInst(sym!, ev, k, o, px, N))}
          onFut={() => { const S = +chS; if (sym && S && ev) loadDyn(futuresInst(sym, S, ev, ctx, N)); }} />

        <TeamCard team={team} runId="runTeam" onRun={() => void team.run(note ? null : res)} />

        <div className="row3">
          <RulesCard key={rulesKey} rules={rules} onSet={onRule} />
          <div style={{ display: "grid", gap: 16 }}>
            <Journal trades={trades} onClose={onClose} />
            <MarketRules />
          </div>
        </div>

        <WeekCard days={allDays(ctx)} text={weekNote ?? weekTemplate(allDays(ctx), rules)} busy={weekBusy} onReview={() => void aiWeek()} />
      </main>
    </>
  );
}
