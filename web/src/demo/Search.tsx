import { useEffect, useRef, useState } from "react";
import { IDXN, T2T, sugSearch, type Sug } from "./engine";
import { N, SUGI } from "./data";

const fmt = (n: number) => n.toLocaleString("en-IN");
const sign = (n: number) => (n > 0 ? "+" : "");

function Tag({ x }: { x: Sug }) {
  const p = N.px[x.s], i = N.idx[IDXN[x.s]];
  if (p) { const c = p[1] > 0 ? (p[0] / p[1] - 1) * 100 : 0; return <i className="px">₹{fmt(p[0])} <span className={c < 0 ? "neg" : "pos"}>{sign(c)}{c.toFixed(1)}%</span></i>; }
  if (i) return <i className="px">{fmt(i[0])} <span className={i[1] < 0 ? "neg" : "pos"}>{sign(i[1])}{i[1]}%</span></i>;
  return null;
}

/** Type-ahead over every NSE-listed share and F&O underlying. */
export function Search({ onUse }: { onUse: (symbol: string) => void }) {
  const [q, setQ] = useState(""), [open, setOpen] = useState(false), [act, setAct] = useState(0), [cur, setCur] = useState<Sug[]>([]);
  const ul = useRef<HTMLUListElement>(null);
  const show = (v: string) => { const t = v.trim().toLowerCase(); if (!t) { setOpen(false); return; } setCur(sugSearch(t, SUGI)); setAct(0); setOpen(true); };
  const pick = (s: string) => { setQ(s); setOpen(false); onUse(s); };
  useEffect(() => { (ul.current?.children[act] as HTMLElement | undefined)?.scrollIntoView?.({ block: "nearest" }); }, [act]);
  const key = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { if (!cur.length) return; e.preventDefault(); setAct((act + (e.key === "ArrowDown" ? 1 : cur.length - 1)) % cur.length); }
    else if (e.key === "Enter") { e.preventDefault(); const x = cur[act]; if (open && x) pick(x.s); else onUse(q); }
    else if (e.key === "Escape") setOpen(false);
  };
  return (
    <div className="full" style={{ position: "relative" }}>
      <label className="f" style={{ display: "grid", gap: 4, fontSize: 13, color: "var(--mute)" }}>
        Search all NSE-listed shares and F&amp;O underlyings
        <input id="srch" role="combobox" aria-expanded={open} aria-controls="sugg" aria-autocomplete="list" autoComplete="off" placeholder="Start typing a symbol or company, e.g. REL or tata mo" value={q}
          onChange={(e) => { setQ(e.target.value); show(e.target.value); }} onFocus={() => show(q)} onBlur={() => setOpen(false)} onKeyDown={key} />
      </label>
      <ul id="sugg" role="listbox" hidden={!open} ref={ul} onMouseDown={(e) => { const li = (e.target as HTMLElement).closest<HTMLElement>("li[data-s]"); if (li) { e.preventDefault(); pick(li.dataset.s!); } }}>
        {cur.length ? cur.map((x, i) => (
          <li key={x.s + i} role="option" data-s={x.s} aria-selected={i === act}>
            <b>{x.s}</b><span className="nm">{x.n}</span><Tag x={x} />{x.fo && <em>F&amp;O</em>}{x.ser && T2T.includes(x.ser) && <em>delivery only</em>}
          </li>
        )) : <li className="none">No NSE-listed match. BSE-only companies are not in this list.</li>}
      </ul>
    </div>
  );
}
