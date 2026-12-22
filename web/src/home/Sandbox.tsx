import { useState } from "react";

/* simplified sample-data checker */
const RULES = { capital: 500000, maxRisk: 5000, maxDay: 10000, lostToday: 7623, maxPosPct: 20 };
type Lv = "ok" | "warn" | "bad";
const inr = (n: number) => "₹" + Math.round(n).toLocaleString("en-IN");

function Verdict({ side, qtyS, pxS, slS }: { side: string; qtyS: string; pxS: string; slS: string }) {
  const qty = +qtyS, px = +pxS, sl = slS === "" ? null : +slS;
  if (!(qty > 0 && px > 0)) return <><div className="vh warn">Enter a quantity and a price</div><ul><li><span className="dot warn"></span><span>The check runs as soon as both are filled in.</span></li></ul></>;
  const C: { lv: Lv; t: string; d: string }[] = [];
  const add = (lv: Lv, t: string, d: string) => C.push({ lv, t, d });
  let unit: number, wrong = false;
  if (sl === null || sl <= 0) { unit = px * 0.05; add("warn", "Stop-loss", "No stop-loss set, so a 5% move against you is assumed."); }
  else {
    unit = side === "buy" ? px - sl : sl - px;
    if (unit <= 0) { wrong = true; unit = px * 0.05; add("warn", "Stop-loss on wrong side", "For a " + side + " the stop-loss must be " + (side === "buy" ? "below" : "above") + " the price. A 5% move is assumed instead."); }
    else add("ok", "Stop-loss", "Set at " + inr(sl) + ".");
  }
  const risk = unit * qty, val = px * qty, pos = val / RULES.capital * 100, room = RULES.maxDay - RULES.lostToday;
  add(risk > RULES.maxRisk ? "bad" : "ok", "Risk per trade", inr(risk) + " at risk against your " + inr(RULES.maxRisk) + " limit.");
  add(RULES.lostToday + risk > RULES.maxDay ? "bad" : "ok", "Daily loss limit", "You are down " + inr(RULES.lostToday) + " today. If this stop is hit, the day's loss becomes " + inr(RULES.lostToday + risk) + " against your " + inr(RULES.maxDay) + " limit.");
  add(pos > RULES.maxPosPct ? "warn" : "ok", "Position size", pos.toFixed(1) + "% of capital against your " + RULES.maxPosPct + "% limit.");
  const lv: Lv = C.some(c => c.lv === "bad") ? "bad" : C.some(c => c.lv === "warn") ? "warn" : "ok";
  const safe = Math.max(0, Math.floor(Math.min(RULES.maxRisk, room) / unit));
  const head = { ok: "Clear", warn: "Warning", bad: "Blocked" }[lv];
  const sub = lv === "ok" ? "Fits your own rules." : "Largest size within your rules: " + safe + " shares" + (sl === null || wrong ? ", with a stop-loss" : "") + ". The decision is yours.";
  return (
    <>
      <div className={"vh " + lv}>{head}<span className={"chip " + lv} style={{ marginLeft: "auto", fontFamily: "var(--body)" }}>{side.toUpperCase()} {qty} @ {inr(px)}</span></div>
      <ul>{C.map((c, i) => <li key={i}><span className={"dot " + c.lv}></span><span><b>{c.t}.</b> {c.d}</span></li>)}<li style={{ border: 0 }}><span></span><span className="mute">{sub}</span></li></ul>
    </>
  );
}

export function Sandbox() {
  const [side, setSide] = useState("buy");
  const [qty, setQty] = useState("50"), [price, setPrice] = useState("1240"), [sl, setSl] = useState("");
  return (
    <div className="grid g2" style={{ marginTop: 28, alignItems: "start" }}>
      <div className="card">
        <h3>Sandbox</h3><p>A simplified checker on a sample account: capital ₹5,00,000, you have already lost ₹7,623 today, and your limits are ₹5,000 risk per trade, ₹10,000 loss a day and 20% of capital per position.</p>
        <div className="form" style={{ marginTop: 16 }}>
          <label>Share<select id="sb-inst" defaultValue="1240" onChange={e => setPrice(e.target.value)}><option value="1240">RELIANCE · sample ₹1,240</option><option value="2562">TCS · sample ₹2,562</option><option value="500">SAMPLE CO · sample ₹500</option></select></label>
          <label>Side<div className="seg" id="sb-side">
            <button type="button" aria-pressed={side === "buy"} onClick={() => setSide("buy")}>Buy</button>
            <button type="button" aria-pressed={side === "sell"} onClick={() => setSide("sell")}>Sell</button></div></label>
          <label>Quantity<input id="sb-qty" type="number" min="1" step="1" value={qty} onChange={e => setQty(e.target.value)} /></label>
          <label>Price (₹)<input id="sb-price" type="number" min="1" step="0.05" value={price} onChange={e => setPrice(e.target.value)} /></label>
          <label style={{ gridColumn: "1/-1" }}>Stop-loss (₹), leave blank for none<input id="sb-sl" type="number" min="0" step="0.05" placeholder="e.g. 1215" value={sl} onChange={e => setSl(e.target.value)} /></label>
        </div>
      </div>
      <div><div className="verdict" id="sb-out" aria-live="polite"><Verdict side={side} qtyS={qty} pxS={price} slS={sl} /></div>
        <p className="cap" style={{ textAlign: "left" }}>Simplified: no charges and no agent wording. The full demo adds both.</p>
        <div className="cta-row"><a className="btn pri" href="#try" id="toDemo">Jump to the full demo</a></div></div>
    </div>
  );
}
