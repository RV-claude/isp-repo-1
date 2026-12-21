import type { ReactNode } from "react";
import { inr } from "./api";
import type { Product, Quote, Side } from "./types";

export interface Form {
  side: Side;
  qty: string;
  price: string;
  product: Product;
  stop: string;
}

/** The broker's own order ticket. `children` is the slot where variant C mounts TradeGuard. */
export function Ticket(props: {
  quote: Quote;
  form: Form;
  onChange: (f: Form) => void;
  label: string;
  tone: string;
  busy: boolean;
  onPlace: () => void;
  children?: ReactNode;
}) {
  const { quote, form, onChange } = props;
  const set = <K extends keyof Form>(k: K, v: Form[K]) => onChange({ ...form, [k]: v });
  return (
    <form id="ticket" autoComplete="off" onSubmit={(e) => { e.preventDefault(); props.onPlace(); }}>
      <div className="hd"><b>{quote.symbol}</b><small>{quote.last_close ? "last close " + inr(quote.last_close) : ""}</small></div>
      <div className="seg">
        <button type="button" className={form.side === "BUY" ? "on b" : ""} onClick={() => set("side", "BUY")}>Buy</button>
        <button type="button" className={form.side === "SELL" ? "on s" : ""} onClick={() => set("side", "SELL")}>Sell</button>
      </div>
      <div className="g2">
        <div><label htmlFor="qty">Quantity</label><input id="qty" type="number" min={1} step={1} inputMode="numeric" value={form.qty} onChange={(e) => set("qty", e.target.value)} /></div>
        <div><label htmlFor="px">Price (₹)</label><input id="px" type="number" step={0.05} inputMode="decimal" value={form.price} onChange={(e) => set("price", e.target.value)} /></div>
      </div>
      <div className="g2">
        <div><label htmlFor="prod">Product</label>
          <select id="prod" value={form.product} onChange={(e) => set("product", e.target.value as Product)}><option>MIS</option><option>CNC</option></select></div>
        <div><label htmlFor="sl">Stop-loss (₹)</label><input id="sl" type="number" step={0.05} inputMode="decimal" placeholder="optional" value={form.stop} onChange={(e) => set("stop", e.target.value)} /></div>
      </div>
      <div id="slot">{props.children}</div>
      <button id="place" type="submit" className={`${form.side === "SELL" ? "s " : ""}${props.tone}`} disabled={props.busy}>{props.label}</button>
      <div className="fine">Demo: placing only notes the trade in your TradeGuard journal. A real broker would place the order; TradeGuard never does.</div>
    </form>
  );
}
