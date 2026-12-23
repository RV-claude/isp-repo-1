export type Level = "ok" | "info" | "warn" | "bad";
export type Side = "BUY" | "SELL";
export type Product = "MIS" | "CNC";
export type Variant = "a" | "b" | "c";

/** A planned trade, as the TradeGuard API takes it (shares only in this prototype). */
export interface Order {
  segment: "EQ";
  symbol: string;
  exchange: "NSE";
  side: Side;
  product: Product;
  quantity: number;
  price: number;
  stop_loss?: number;
}

export interface Quote {
  symbol: string;
  name: string;
  last_close: number | null;
  fno: boolean;
}

export interface AgentReport {
  id: string;
  name: string;
  level: Level;
  text: string;
  source: string;
  note?: string;
}

export interface Team {
  action: string;
  agents: AgentReport[];
  supervisor: { text: string };
}

export interface CheckLine {
  name: string;
  level: Level;
  text: string;
}

export interface CheckResult {
  level: "ok" | "warn" | "bad";
  risk: number;
  margin_required: number;
  safe_qty: number;
  charges: { total: number };
  checks: CheckLine[];
  team?: Team;
  disclaimer: string;
}

export interface Health {
  status: string;
  session: string;
  data_as_of: string;
  login_required: boolean;
  sign_in: { url: string; anon_key: string } | null;
}
