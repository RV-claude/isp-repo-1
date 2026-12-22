import { exchBlocked, inr, template, type Ctx, type Level, type Result } from "./engine";

const P = { fill: "none", stroke: "currentColor", strokeWidth: 2.4, strokeLinecap: "round" as const };
const ICON: Record<Level, JSX.Element> = {
  ok: <svg width="14" height="14" viewBox="0 0 14 14"><path d="m3 7.5 2.6 2.5L11 4" {...P} strokeLinejoin="round" /></svg>,
  warn: <svg width="14" height="14" viewBox="0 0 14 14"><path d="M7 3v5M7 11v.5" {...P} /></svg>,
  bad: <svg width="14" height="14" viewBox="0 0 14 14"><path d="m4 4 6 6M10 4l-6 6" {...P} /></svg>,
  info: <svg width="14" height="14" viewBox="0 0 14 14"><path d="M7 6v5M7 3v.5" {...P} /></svg>,
};
const LABEL = { ok: ["Clear", "v-ok", "Fits the market rules and your own rules"], warn: ["Warning", "v-warn", "Breaks one of your rules: think twice"], bad: ["Blocked", "v-bad", "Breaks a hard rule"] } as const;
const GROUPS = [["m", "Exchange and market rules"], ["c", "Costs"], ["p", "Your rules and behaviour"]] as const;

export type Note = { kind: "cancelled" } | { kind: "placed"; ovr: boolean; mr: number };

export function VerdictBody({ res, note, ctx, onPlace, onCancel, onResize, onTeam }: { res: Result | null; note: Note | null; ctx: Ctx; onPlace: () => void; onCancel: () => void; onResize: () => void; onTeam: () => void }) {
  if (note?.kind === "cancelled") return <div className="empty">Order cancelled. Nothing was placed.</div>;
  if (note?.kind === "placed") return <div className="empty">Order placed and logged{note.ovr && <> as an <b>override</b></>}. {inr(note.mr)} margin blocked.<br />Close it from the journal to see how the next check reacts.</div>;
  if (!res) return <div className="empty">Enter a quantity and a price to check the order.</div>;
  const L = LABEL[res.lv], o = res.o, exch = exchBlocked(res), unit = o.I.lot > 1 ? " lot" + (o.qty > 1 ? "s" : "") : "";
  return (
    <>
      <div className="verdict"><span className={"badge " + L[1]}>{L[0]}</span><div><b>{o.side} {o.qty}{unit} {o.I.name} @ ₹{o.px} · {o.prod} · {o.I.seg === "EQ" ? o.ex : o.I.ex}</b><div className="small mute">{L[2]}</div></div></div>
      {GROUPS.map(([g, t]) => { const cs = res.C.filter((c) => c.g === g); return cs.length ? <div key={g}><div className="grp">{t}</div><ul className="checks">{cs.map((c, i) => <li key={i}><span className={"dot " + c.lv}>{ICON[c.lv]}</span><div><b>{c.name}</b><span>{c.txt}</span></div></li>)}</ul></div> : null; })}
      <div className="explain" id="vText">{template(res, exch, ctx)}</div>
      <div className="actions">
        {res.lv === "ok" ? <button className="pri" id="place" onClick={onPlace}>Place order</button> : <>
          <button className="pri" id="cancel" onClick={onCancel}>Cancel order</button>
          {res.safe > 0 && res.safe < o.qty && <button id="resize" onClick={onResize}>Resize to {res.safe}</button>}
          {!exch && <button className={res.lv === "bad" ? "bad" : ""} id="place" onClick={onPlace}>Place anyway (override)</button>}
        </>}
        <button id="aiBtn" onClick={onTeam}>Run agent team</button>
      </div>
    </>
  );
}
