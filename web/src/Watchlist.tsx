import { inr } from "./api";
import type { Quote } from "./types";

export function Watchlist({ quotes, selected, onPick }: { quotes: Quote[] | null; selected: string | null; onPick: (q: Quote) => void }) {
  return (
    <aside id="wl" className="card">
      <h3>Watchlist <small>· last close</small></h3>
      <div id="rows">
        {quotes === null && <div className="row"><small>Loading…</small></div>}
        {quotes?.map((q) => (
          <div key={q.symbol} className={"row" + (q.symbol === selected ? " on" : "")} onClick={() => onPick(q)}>
            <span><b>{q.symbol}</b><small>{q.name.replace(/ Limited| Ltd\.?/, "")}</small></span>
            <span className="px">{q.last_close ? inr(q.last_close) : "–"}</span>
          </div>
        ))}
      </div>
    </aside>
  );
}
