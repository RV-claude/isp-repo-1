import { useState } from "react";
import { KPIS, MARKET_RULES, RULE_UI, inr, tstr, type DayStat, type RuleKey, type Rules, type Trade } from "./engine";

function NumRule({ k, label, value, onSet }: { k: RuleKey; label: string; value: number; onSet: (v: number) => void }) {
  const [txt, setTxt] = useState(String(value)); // local text so a half-typed number is not rewritten
  return <label>{label}<input type="number" id={"r_" + k} value={txt} min="0" onChange={(e) => { setTxt(e.target.value); onSet(Math.max(0, +e.target.value || 0)); }} /></label>;
}

export function RulesCard({ rules, onSet }: { rules: Rules; onSet: (k: RuleKey, v: number | boolean) => void }) {
  return (
    <section className="card" aria-labelledby="rH">
      <h2 id="rH">My risk rules</h2>
      <p className="small mute" style={{ margin: "6px 0 0" }}>Set by the trader, not by TradeGuard. Saved in this browser.</p>
      <div className="rules" id="rules">
        {RULE_UI.map(([k, l, tg]) => tg
          ? <label key={k} className="tg">{l}<input type="checkbox" id={"r_" + k} checked={!!rules[k]} onChange={(e) => onSet(k, e.target.checked)} /></label>
          : <NumRule key={k} k={k} label={l} value={rules[k] as number} onSet={(v) => onSet(k, v)} />)}
      </div>
    </section>
  );
}

export function Journal({ trades, onClose }: { trades: Trade[]; onClose: (i: number, how: "win" | "loss") => void }) {
  return (
    <section className="card" aria-labelledby="jH">
      <h2 id="jH">Trade journal: today</h2>
      <p className="small mute" style={{ margin: "6px 0 10px" }}>Every order is logged with its charges, the rules it broke and whether a warning was overridden. Close open trades to see how the next check reacts.</p>
      <div className="scroll"><table><thead><tr><th>Time</th><th>Instrument</th><th>Prod</th><th>Side</th><th className="num">Qty</th><th className="num">Risk ₹</th><th className="num">Charges ₹</th><th className="num">Net P&amp;L ₹</th><th>Flags</th><th></th></tr></thead>
        <tbody id="jBody">
          {trades.map((t, i) => [t, i] as const).reverse().map(([t, i]) => {
            const net = t.pnl - t.chg;
            return (
              <tr key={i}>
                <td>{tstr(t.t)}</td><td>{t.nm} <span className="mute small">{t.ex}</span></td><td>{t.prod}</td><td>{t.side}</td>
                <td className="num">{t.qty}{t.seg !== "EQ" ? " lot" : ""}</td><td className="num">{inr(t.risk)}</td><td className="num">{inr(t.chg)}</td>
                <td className={"num " + (t.open ? "" : net < 0 ? "neg" : "pos")}>{t.open ? "open" : inr(net)}</td>
                <td>{t.flags.length || t.ovr ? <>{t.flags.map((f, j) => <span key={j} className={"pill " + (t.ovr ? "bad" : "warn")}>{f}</span>)}{t.ovr && <span className="pill bad">Overridden</span>}</> : <span className="mute small">clean</span>}</td>
                <td>{t.open && <><button data-c={i} data-r="win" onClick={() => onClose(i, "win")}>Close +</button> <button data-c={i} data-r="loss" onClick={() => onClose(i, "loss")}>Close −</button></>}</td>
              </tr>
            );
          })}
        </tbody></table></div>
    </section>
  );
}

export function MarketRules() {
  return (
    <section className="card" aria-labelledby="mH">
      <h2 id="mH">Market rules TradeGuard knows</h2>
      <div className="mkinfo" id="mkinfo">{MARKET_RULES.map(([a, b]) => <div key={a}><b>{a}</b><span className="mute">{b}</span></div>)}</div>
    </section>
  );
}

export function WeekCard({ days, text, busy, onReview }: { days: DayStat[]; text: string; busy: boolean; onReview: () => void }) {
  const mx = Math.max(...days.map((d) => Math.abs(d.pnl)), 1), sum = (k: keyof DayStat) => days.reduce((a, d) => a + (d[k] as number), 0);
  return (
    <section className="card week" aria-labelledby="wH">
      <div style={{ display: "flex", flexWrap: "wrap", gap: 10, justifyContent: "space-between", alignItems: "center" }}>
        <h2 id="wH">Weekly behaviour report</h2>
        <button id="aiWeek" onClick={onReview} disabled={busy}>Run Review Agent</button>
      </div>
      <p className="small mute" style={{ margin: "6px 0 0" }}>Review Agent: does the job of a trading mentor who reads your week and writes your review. Last 5 sessions including today; earlier sessions are sample data.</p>
      <div className="wgrid">
        <div><h3>Net P&amp;L by session</h3><div className="bars" id="wBars" style={{ marginTop: 10 }}>
          {days.map((d) => { const w = Math.abs(d.pnl) / mx * 50; return (
            <div className="bar" key={d.d}><span>{d.d}</span>
              <div className="t"><i style={{ left: `${d.pnl < 0 ? 50 - w : 50}%`, width: `${w}%`, background: d.pnl < 0 ? "var(--bad)" : "var(--ok)" }} /><i style={{ left: "50%", width: 1, background: "var(--mute)" }} /></div>
              <b className={d.pnl < 0 ? "neg" : "pos"} style={{ textAlign: "right" }}>{inr(d.pnl)}</b></div>); })}
        </div></div>
        <div><h3>Patterns spotted</h3><div className="kpis" id="wKpi" style={{ marginTop: 10 }}>
          {KPIS.map(([l, k]) => { const v = sum(k); return <div key={k} className={"kpi " + (v >= 3 ? "hot" : "")}><span className="small mute">{l}</span><b>{v}</b></div>; })}
          <div className="kpi"><span className="small mute">Charges paid</span><b>{inr(sum("chg"))}</b></div>
        </div></div>
      </div>
      <div className="explain" id="wText">{text}</div>
    </section>
  );
}
