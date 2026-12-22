import { foMap } from "./data";
import { type Chain } from "./engine";

export interface ChainProps {
  u: string; s: string; v: string; e: string; expiries: { value: string; label: string }[]; chain: Chain; info: string;
  onU: (v: string, commit: boolean) => void; onS: (v: string) => void; onV: (v: string) => void; onE: (v: string) => void;
  onPremium: (o: "CE" | "PE", k: number, p: number) => void; onFut: () => void;
}

export function ChainCard(p: ChainProps) {
  return (
    <section className="card" id="chainCard" style={{ marginTop: 16 }} aria-labelledby="chH">
      <h2 id="chH">Option chain (simulated)</h2>
      <p className="small mute" style={{ margin: "6px 0 0" }}>Every F&amp;O underlying in NSE's lot-size file, with its real expiry dates and lot size. Premiums are worked out from the spot price you enter, so they are for practice only.</p>
      <div className="form">
        <label>Underlying<input id="chU" list="foL" autoComplete="off" placeholder="e.g. NIFTY, RELIANCE" value={p.u}
          onChange={(e) => p.onU(e.target.value, (e.nativeEvent as InputEvent).inputType === "insertReplacementText")}
          onBlur={(e) => p.onU(e.target.value, true)} onKeyDown={(e) => { if (e.key === "Enter") p.onU(e.currentTarget.value, true); }} /></label>
        <datalist id="foL">{[...foMap.values()].map((r) => <option key={r[1]} value={r[1]}>{r[0]}</option>)}</datalist>
        <label>Expiry<select id="chE" value={p.e} onChange={(e) => p.onE(e.target.value)}>{p.expiries.map((x) => <option key={x.value} value={x.value}>{x.label}</option>)}</select></label>
        <label>Spot price (₹)<input id="chS" type="number" min="0" step="0.05" inputMode="decimal" value={p.s} onChange={(e) => p.onS(e.target.value)} /></label>
        <label>Assumed volatility (%)<input id="chV" type="number" min="1" step="1" inputMode="numeric" value={p.v} onChange={(e) => p.onV(e.target.value)} /></label>
      </div>
      <div className="hint" id="chInfo">{p.info}</div>
      <div className="actions"><button id="chF" onClick={p.onFut}>Trade futures on this underlying</button></div>
      <div className="scroll" style={{ marginTop: 10 }}>
        <table>
          <thead><tr><th className="num">Call (CE) premium ₹</th><th className="num">Strike</th><th className="num">Put (PE) premium ₹</th></tr></thead>
          <tbody id="chB">
            {p.chain.rows.map((r) => (
              <tr key={r.K} style={r.atm ? { background: "color-mix(in srgb,var(--acc) 12%,transparent)" } : undefined}>
                <td className="num"><button data-o="CE" data-k={r.K} data-p={r.c} onClick={() => p.onPremium("CE", r.K, r.c)}>{r.c.toFixed(2)}</button></td>
                <td className="num"><b>{r.K}</b></td>
                <td className="num"><button data-o="PE" data-k={r.K} data-p={r.p} onClick={() => p.onPremium("PE", r.K, r.p)}>{r.p.toFixed(2)}</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
