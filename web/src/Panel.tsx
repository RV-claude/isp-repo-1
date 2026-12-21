import { useState } from "react";
import { inr } from "./api";
import type { CheckState } from "./useCheck";
import type { CheckResult, Level, Variant } from "./types";

const ICON: Record<Level, string> = { ok: "✓", info: "i", warn: "!", bad: "✕" };
const LINE = { ok: "This fits your own rules.", warn: "Worth a second look before you place it.", bad: "This breaks one of your own rules." };

function Bar({ action, cls, onClick }: { action: string; cls: string; onClick?: () => void }) {
  return (
    <div className="bar" onClick={onClick}>
      <b>🛡 TradeGuard</b>
      <span className={`act ${cls}`}>{action}</span>
    </div>
  );
}

function Result({ r, qty, onFit }: { r: CheckResult; qty: number; onFit: (n: number) => void }) {
  return (
    <div className="body">
      <p className={`lead ${r.level}`}>{LINE[r.level]}</p>
      <div className="nums">
        <div><small>Money at risk</small>{inr(r.risk)}</div>
        <div><small>Margin needed</small>{inr(r.margin_required)}</div>
        <div><small>Round-trip charges</small>{inr(r.charges.total)}</div>
        <div><small>Largest size within your rules</small>{r.safe_qty}</div>
      </div>
      {r.safe_qty > 0 && r.safe_qty !== qty && (
        <button type="button" id="fit" onClick={() => onFit(r.safe_qty)}>Use {r.safe_qty} (the largest within your rules)</button>
      )}
      <details>
        <summary>Why? What each agent saw</summary>
        {r.team?.agents.map((a) => (
          <div className="ag" key={a.id}><b>{a.name}</b> <span className={a.level}>{a.level}</span><br />{a.text}</div>
        ))}
        {r.team && <div className="ag"><b>Supervisor</b><br />{r.team.supervisor.text}</div>}
        {r.checks.map((c) => (
          <div className="chk" key={c.name}>
            <span className={c.level}>{ICON[c.level]}</span>
            <div><b>{c.name}</b> <span className="why">{c.text}</span></div>
          </div>
        ))}
      </details>
      <small className="disc">{r.disclaimer}</small>
    </div>
  );
}

/** TradeGuard's panel. Where it is mounted (beside the ticket, over it, or inside it) is decided by the parent. */
export function Panel({ state, qty, variant, onFit }: { state: CheckState; qty: number; variant: Variant; onFit: (n: number) => void }) {
  const [open, setOpen] = useState(false);
  const shown = state.kind === "ok" ? state.result : state.kind === "busy" ? state.last : undefined;
  const cls = [state.kind === "busy" ? "busy" : "", variant === "b" && open ? "open" : ""].join(" ").trim();
  return (
    <section id="tg" className={cls} aria-live="polite">
      {shown ? (
        <>
          <Bar action={shown.team?.action ?? shown.level.toUpperCase()} cls={shown.level} onClick={() => setOpen(!open)} />
          <Result r={shown} qty={qty} onFit={onFit} />
        </>
      ) : (
        <>
          <Bar action="…" cls="info" />
          <div className="body">
            <div className={state.kind === "error" ? "bad" : "sk"}>
              {state.kind === "error" ? state.message : state.kind === "idle" ? "Enter a quantity and a price and TradeGuard checks it as you type." : "Checking against your rules…"}
            </div>
          </div>
        </>
      )}
    </section>
  );
}
