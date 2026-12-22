// TradeGuard demo rules engine: typed pure functions. Every number is calculated here, never by the AI.
// Kept free of runtime imports so it can be run directly by node for parity tests.

export type Seg = "EQ" | "FUT" | "OPT";
export type Side = "BUY" | "SELL";
export type Prod = "CNC" | "MIS" | "NRML";
export type Ex = "NSE" | "BSE";
export type Level = "ok" | "warn" | "bad" | "info";
export type Group = "m" | "c" | "p";

export interface Inst {
  id: string;
  name: string;
  seg: Seg;
  lot: number;
  px: number;
  band?: number;
  both?: boolean;
  ex?: Ex;
  exp?: number | "M";
  under?: string;
  ban?: boolean;
  series?: string;
  dyn?: boolean;
  lc?: boolean;
  edt?: string;
  edl?: string;
}
export interface Order { I: Inst; side: Side; ex: Ex; prod: Prod; qty: number; px: number; sl: number | null }
export interface Trade {
  t: number; id: string; nm: string; seg: Seg; ex: Ex; prod: Prod; side: Side; qty: number;
  risk: number; chg: number; pnl: number; flags: string[]; open: boolean; ovr?: boolean; mar: number;
}
export interface Rules {
  capital: number; maxDailyLoss: number; maxRisk: number; maxPos: number; maxTrades: number; cooldown: number;
  maxCostPct: number; noExpiryOpt: boolean; needSL: boolean; noMISlate: boolean;
}
export interface Ctx { rules: Rules; trades: Trade[]; clock: number; dayI: number }
export interface Check { g: Group; lv: Level; name: string; txt: string; flag?: string | null }
export interface Charges { brk: number; stt: number; exch: number; sebi: number; stamp: number; gst: number; dp: number; total: number; be: number }
export interface Risk { risk: number; per: number; assumed: false | string }
export interface Result { o: Order; r: Risk; v: number; ch: Charges; mr: number; C: Check[]; lv: "ok" | "warn" | "bad"; safe: number }
export type Verdict = "ok" | "warn" | "bad";

export const inr = (n: number): string => (n < 0 ? "−" : "") + "₹" + Math.abs(Math.round(n)).toLocaleString("en-IN");
export const inr2 = (n: number): string => "₹" + (Math.round(n * 100) / 100).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const tstr = (m: number): string => String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");

// ---- Market model (sample prices; real 2026 rules) ----
export const IDX = [{ n: "NIFTY 50 (close 16 Dec)", v: 25666.7, c: -0.9 }, { n: "SENSEX (sample)", v: 85640, c: -0.38 }, { n: "NIFTY BANK (close 16 Dec)", v: 63250.95, c: -1.3 }];
export interface Day { d: string; dow: number; dt: number; hol?: string }
export const DAYS: Day[] = [{ d: "Mon 14 Dec", dow: 1, dt: 14 }, { d: "Tue 15 Dec", dow: 2, dt: 15 }, { d: "Wed 16 Dec", dow: 3, dt: 16 }, { d: "Thu 17 Dec", dow: 4, dt: 17 }, { d: "Fri 18 Dec", dow: 5, dt: 18 }, { d: "Sat 19 Dec", dow: 6, dt: 19 }, { d: "Fri 25 Dec", dow: 5, dt: 25, hol: "Christmas" }];
export const dayLabel = (d: Day): string => d.d + (d.hol ? " · holiday: " + d.hol : d.dow > 5 ? " · weekend" : d.dow === 2 ? " · NIFTY expiry" : d.dow === 4 ? " · SENSEX expiry" : "");

const INST_SEED: Inst[] = [
  { id: "RELIANCE", name: "RELIANCE", seg: "EQ", lot: 1, px: 1548, band: 10, both: true },
  { id: "HDFCBANK", name: "HDFCBANK", seg: "EQ", lot: 1, px: 1982, band: 10, both: true },
  { id: "TCS", name: "TCS", seg: "EQ", lot: 1, px: 3410, band: 10, both: true },
  { id: "SBIN", name: "SBIN", seg: "EQ", lot: 1, px: 868, band: 10, both: true },
  { id: "SMALLCO", name: "Sample small-cap (5% band)", seg: "EQ", lot: 1, px: 212, band: 5, both: true },
  { id: "NIFTYFUT", name: "NIFTY Dec futures", seg: "FUT", lot: 65, px: 25770, ex: "NSE", exp: "M", under: "NIFTY" },
  { id: "BNFUT", name: "BANKNIFTY Dec futures", seg: "FUT", lot: 30, px: 63500, ex: "NSE", exp: "M", under: "BANKNIFTY" },
  { id: "NIFTYCE", name: "NIFTY 25700 CE weekly (15 Dec)", seg: "OPT", lot: 65, px: 45, ex: "NSE", exp: 2, under: "NIFTY" },
  { id: "NIFTYPE", name: "NIFTY 25600 PE weekly (15 Dec)", seg: "OPT", lot: 65, px: 40, ex: "NSE", exp: 2, under: "NIFTY" },
  { id: "SENSEXCE", name: "SENSEX 85700 CE weekly (17 Dec)", seg: "OPT", lot: 20, px: 240, ex: "BSE", exp: 4, under: "SENSEX" },
  { id: "BNPE", name: "BANKNIFTY 63000 PE monthly (29 Dec)", seg: "OPT", lot: 30, px: 650, ex: "NSE", exp: "M", under: "BANKNIFTY" },
  { id: "BANNEDFUT", name: "Sample stock futures (in F&O ban)", seg: "FUT", lot: 1000, px: 148, ex: "NSE", exp: "M", ban: true },
];
/** Fresh instrument list; cash shares take NSE's last close where the data file has one. */
export const seedInsts = (px: Record<string, number[]>): Inst[] =>
  INST_SEED.map((i) => { const p = i.seg === "EQ" ? px[i.id] : undefined; return p ? { ...i, px: p[0], lc: true } : { ...i }; });

const MARGIN: Record<Seg, Partial<Record<Prod, number>>> = { EQ: { CNC: 1, MIS: 0.2 }, FUT: { NRML: 0.12, MIS: 0.12 }, OPT: { NRML: 1, MIS: 1 } };
interface Rate { stt: number[]; stamp: number; brk: number | "min"; tx?: Record<Ex, number> }
const RATES: { EQ: Record<"CNC" | "MIS", Rate>; FUT: Rate; OPT: Rate } = {
  EQ: { CNC: { stt: [0.001, 0.001], stamp: 0.00015, brk: 0 }, MIS: { stt: [0, 0.00025], stamp: 0.00003, brk: "min" } },
  FUT: { stt: [0, 0.0005], stamp: 0.00002, brk: "min", tx: { NSE: 0.0000183, BSE: 0 } },
  OPT: { stt: [0, 0.0015], stamp: 0.00003, brk: 20, tx: { NSE: 0.0003553, BSE: 0.000325 } },
};
const EQTX: Record<Ex, number> = { NSE: 0.0000307, BSE: 0.0000375 };

export const DEF_RULES: Rules = { capital: 500000, maxDailyLoss: 10000, maxRisk: 5000, maxPos: 20, maxTrades: 6, cooldown: 30, maxCostPct: 15, noExpiryOpt: true, needSL: true, noMISlate: true };
export type RuleKey = keyof Rules;
export const RULE_UI: [RuleKey, string, "tg"?][] = [["capital", "Trading capital (₹)"], ["maxDailyLoss", "Max loss per day (₹)"], ["maxRisk", "Max risk per trade (₹)"], ["maxPos", "Max position size (% of capital)"], ["maxTrades", "Max trades per day"], ["cooldown", "Cool-down after a loss (min)"], ["maxCostPct", "Warn if charges exceed (% of risk)"], ["noExpiryOpt", "No buying options on their expiry day", "tg"], ["needSL", "Every trade needs a stop-loss", "tg"], ["noMISlate", "No new intraday trades after 15:00", "tg"]];
export const seedToday = (): Trade[] => [
  { t: 560, id: "INFYX", nm: "INFY", seg: "EQ", ex: "NSE", prod: "MIS", side: "BUY", qty: 100, risk: 1800, chg: 42, pnl: 900, flags: [], open: false, mar: 0 },
  { t: 592, id: "NIFTYCE", nm: "NIFTY 25700 CE", seg: "OPT", ex: "NSE", prod: "NRML", side: "BUY", qty: 2, risk: 17940, chg: 68, pnl: -4100, flags: ["No stop-loss"], open: false, ovr: true, mar: 0 },
  { t: 614, id: "HDFCBANK", nm: "HDFCBANK", seg: "EQ", ex: "NSE", prod: "MIS", side: "BUY", qty: 60, risk: 1200, chg: 47, pnl: 1950, flags: [], open: false, mar: 0 },
  { t: 643, id: "BNPE", nm: "BANKNIFTY 63000 PE", seg: "OPT", ex: "NSE", prod: "NRML", side: "BUY", qty: 2, risk: 6300, chg: 66, pnl: -6150, flags: ["Risk above limit"], open: false, ovr: true, mar: 0 },
];
export interface DayStat { d: string; pnl: number; rev: number; over: number; exp: number; nosl: number; ovr: number; brk: number; chg: number }
const PAST: DayStat[] = [{ d: "Wed 9", pnl: -3200, rev: 1, over: 0, exp: 0, nosl: 1, ovr: 1, brk: 2, chg: 310 }, { d: "Thu 10", pnl: 4100, rev: 0, over: 0, exp: 0, nosl: 0, ovr: 0, brk: 0, chg: 180 }, { d: "Fri 11", pnl: -8900, rev: 2, over: 1, exp: 2, nosl: 2, ovr: 2, brk: 5, chg: 520 }];
export const START_CLOCK = 665;
export const START_DAY = 1;
export const T2T = ["BE", "BZ"];

// ---- Session / state helpers ----
export const dow = (c: Ctx): number => DAYS[c.dayI].dow;
export const netToday = (c: Ctx): number => c.trades.filter((t) => !t.open).reduce((a, t) => a + t.pnl - t.chg, 0);
export const lossToday = (c: Ctx): number => Math.max(0, -netToday(c));
export const marginUsed = (c: Ctx): number => c.trades.filter((t) => t.open).reduce((a, t) => a + t.mar, 0);
export const marginFree = (c: Ctx): number => c.rules.capital - marginUsed(c);
export const todayISO = (dayI: number): string => "2026-12-" + String(DAYS[dayI].dt).padStart(2, "0");
export const isExpiry = (I: Inst, c: Ctx): boolean => I.seg !== "EQ" && (I.edt ? I.edt === todayISO(c.dayI) : typeof I.exp === "number" && I.exp === dow(c));
export const expiringToday = (c: Ctx): string => { const d = dow(c); return d === 2 ? "NIFTY weekly options expire today (NSE)" : d === 4 ? "SENSEX weekly options expire today (BSE)" : "No index expiry today. Next: NIFTY weekly on Tue, SENSEX weekly on Thu, all NSE monthly contracts on Tue 29 Dec"; };
export type Session = [string, "ok" | "warn" | "bad", string];
export function session(m: number, dayI: number): Session {
  const D = DAYS[dayI];
  if (D.hol) return ["Closed", "bad", `Exchange holiday (${D.hol}). NSE and BSE are shut all day`];
  if (D.dow > 5) return ["Closed", "bad", "Weekend: NSE and BSE are closed"];
  if (m < 540) return ["Closed", "bad", "Pre-open starts 09:00"];
  if (m < 555) return ["Pre-open", "warn", "Pre-open session 09:00–09:15: only limit orders, matched at 09:08"];
  if (m < 930) return ["Open", "ok", "Normal market 09:15–15:30"];
  if (m < 960) return ["Post-close", "warn", "Normal market closed at 15:30. Cash market only: orders at the closing price until 16:00. Futures and options are closed"];
  return ["Closed", "bad", "Market closed for the day (cash market closed at 16:00)"];
}

// ---- Charges (round trip estimate at entry price) ----
export function charges(o: Order): Charges {
  const v = o.px * o.qty * o.I.lot, both = v * 2, s = o.I.seg;
  let R: Rate, tx: number;
  if (s === "EQ") { R = RATES.EQ[o.prod === "CNC" ? "CNC" : "MIS"]; tx = EQTX[o.ex]; } else { R = RATES[s]; tx = R.tx![o.I.ex!]; }
  const brk = R.brk === "min" ? 2 * Math.min(20, v * 0.0003) : R.brk === 20 ? 40 : 0;
  const stt = v * (R.stt[0] + R.stt[1]), exch = both * tx, sebi = both * 1e-6, stamp = v * R.stamp, gst = 0.18 * (brk + exch + sebi), dp = s === "EQ" && o.prod === "CNC" ? 15.34 : 0;
  const total = brk + stt + exch + sebi + stamp + gst + dp;
  return { brk, stt, exch, sebi, stamp, gst, dp, total, be: total / (o.qty * o.I.lot) };
}
export function riskOf(o: Order): Risk {
  const u = o.qty * o.I.lot;
  if (o.sl != null && o.sl > 0) { const d = o.side === "BUY" ? o.px - o.sl : o.sl - o.px; if (d > 0) return { risk: d * u, per: d * o.I.lot, assumed: false }; }
  if (o.I.seg === "OPT" && o.side === "BUY") return { risk: o.px * u, per: o.px * o.I.lot, assumed: "the full premium is at risk" };
  return { risk: o.px * u * 0.05, per: o.px * o.I.lot * 0.05, assumed: "we assume a 5% move against you" };
}
export const value = (o: Order): number => o.px * o.qty * o.I.lot;
export const marginReq = (o: Order): number => { const m = MARGIN[o.I.seg][o.prod]; return m == null ? value(o) : value(o) * m; };

// ---- Rule engine ----
export function check(o: Order, c: Ctx): Result {
  const { rules, trades, clock } = c;
  const C: Check[] = [], add = (g: Group, lv: Level, name: string, txt: string, flag?: string | null) => { C.push({ g, lv, name, txt, flag }); };
  const I = o.I, r = riskOf(o), v = value(o), ch = charges(o), mr = marginReq(o), [ss, , sd] = session(clock, c.dayI);
  const optSell = I.seg === "OPT" && o.side === "SELL";
  const free = marginFree(c);
  // Exchange & market rules
  ss === "Open" ? add("m", "ok", "Market hours", `${tstr(clock)} IST: ${sd}.`) : ss === "Pre-open" ? add("m", "warn", "Pre-open", sd + ".") : (ss === "Post-close" && I.seg === "EQ") ? add("m", "warn", "Post-close session", `${tstr(clock)} IST. ${sd}.`) : add("m", "bad", "Market closed", `${tstr(clock)} IST. ${sd}. The exchange will not accept this order now.`, "Market closed");
  if (I.seg === "EQ" && o.prod === "NRML") add("m", "bad", "Product type", "NRML is only for F&O. Use CNC to hold shares or MIS for intraday.", "Wrong product");
  else if (I.seg !== "EQ" && o.prod === "CNC") add("m", "bad", "Product type", "CNC is only for shares. Use NRML to carry F&O or MIS for intraday.", "Wrong product");
  else add("m", "ok", "Product type", { CNC: "Delivery: shares settle to your demat on T+1.", MIS: "Intraday: the broker squares it off automatically around 15:20 if you have not.", NRML: "Carry forward until expiry or until you exit." }[o.prod]);
  if (I.series && T2T.includes(I.series)) o.prod === "MIS" ? add("m", "bad", "Trade-to-trade series", `Series ${I.series} is in NSE's trade-to-trade segment. Intraday is not allowed: every trade must be taken as delivery (CNC).`, "Trade-to-trade") : add("m", "info", "Trade-to-trade series", `Series ${I.series}: every trade settles as delivery, with no intraday square-off.`);
  if (I.seg === "OPT" || I.seg === "FUT") add("m", "ok", "Lot size", `${o.qty} lot${o.qty > 1 ? "s" : ""} × ${I.lot} = ${o.qty * I.lot} units (current ${I.under || "contract"} lot size).`);
  if (I.band) { const lo = I.px * (1 - I.band / 100), hi = I.px * (1 + I.band / 100); (o.px < lo || o.px > hi) ? add("m", "bad", "Price band", `₹${o.px} is outside today's ${I.band}% band (₹${lo.toFixed(2)}–₹${hi.toFixed(2)}). The exchange will reject it.`, "Outside price band") : add("m", "ok", "Price band", `Within the ${I.band}% band around ₹${I.px}.`); }
  if (I.dyn && I.seg === "EQ") add("m", "info", "Price band", "No live reference price here, so the price band is not checked. Enter the price you see on your broker app.");
  if (I.ban) add("m", o.side === "BUY" || o.side === "SELL" ? "bad" : "ok", "F&O ban", "This stock is in the F&O ban period (open interest above 95% of the market-wide limit). New positions are not allowed; you can only reduce existing ones.", "F&O ban");
  if (optSell) add("m", "bad", "Option selling", "Selling options needs ₹1 lakh+ margin per lot and has unlimited risk. This demo account is set up for option buying only.", "Option selling");
  mr > free ? add("m", "bad", "Margin", `Needs about ${inr(mr)} margin; you have ${inr(free)} free. The broker will reject it.`, "Insufficient margin") : add("m", "ok", "Margin", `Needs about ${inr(mr)} of your ${inr(free)} free margin.`);
  if (o.prod === "MIS" && clock >= 900 && clock < 930 && rules.noMISlate) add("m", "warn", "Late intraday", `It's ${tstr(clock)}. Auto square-off is around 15:20, leaving little time for this trade to work.`, "Late intraday");
  if (isExpiry(I, c) && I.seg === "OPT") { rules.noExpiryOpt && o.side === "BUY" ? add("m", "bad", "Expiry day", `${I.under} weekly options expire today. Your rule says no buying options on expiry day: time value falls fastest in the last hours.`, "Options on expiry day") : add("m", "warn", "Expiry day", `${I.under} weekly options expire today.`); }
  // Costs
  const cp = r.risk ? ch.total / r.risk * 100 : 0;
  add("c", cp > rules.maxCostPct ? "warn" : "info", "Charges", `Round trip about ${inr2(ch.total)} (STT ${inr2(ch.stt)}, exchange ${inr2(ch.exch)}, stamp ${inr2(ch.stamp)}, GST ${inr2(ch.gst)}, brokerage ${inr2(ch.brk)}${ch.dp ? ", DP " + inr2(ch.dp) : ""}). Price must move ₹${ch.be.toFixed(2)} just to break even.${cp > rules.maxCostPct ? ` That is ${cp.toFixed(0)}% of your money at risk.` : ""}`, cp > rules.maxCostPct ? "High charges" : null);
  // Personal rules
  const slOk = o.sl != null && o.sl > 0;
  if (slOk && (o.side === "BUY" ? o.sl! >= o.px : o.sl! <= o.px)) add("p", "warn", "Stop-loss", `A ${o.side} stop-loss belongs ${o.side === "BUY" ? "below" : "above"} the entry price (₹${o.px}). ₹${o.sl} is on the wrong side, so ${r.assumed}.`, "Stop-loss on wrong side");
  else if (rules.needSL) !slOk ? add("p", "warn", "Stop-loss", "No stop-loss set, so " + r.assumed + ".", "No stop-loss") : add("p", "ok", "Stop-loss", `Set at ₹${o.sl}.`);
  if (r.risk > rules.maxRisk * 2) add("p", "bad", "Risk per trade", `${inr(r.risk)} at risk, more than double your ${inr(rules.maxRisk)} limit.`, "Risk above limit");
  else if (r.risk > rules.maxRisk) add("p", "warn", "Risk per trade", `${inr(r.risk)} at risk, above your ${inr(rules.maxRisk)} limit.`, "Risk above limit");
  else add("p", "ok", "Risk per trade", `${inr(r.risk)} at risk, within your ${inr(rules.maxRisk)} limit.`);
  const loss = lossToday(c), room = rules.maxDailyLoss - loss;
  r.risk + ch.total > room ? add("p", "bad", "Daily loss limit", `You are down ${inr(loss)} today after charges. If this stop is hit, the day's loss becomes ${inr(loss + r.risk + ch.total)}, past your ${inr(rules.maxDailyLoss)} limit.`, "Breaks daily loss limit") : add("p", "ok", "Daily loss limit", `Worst case today: ${inr(loss + r.risk + ch.total)} of ${inr(rules.maxDailyLoss)}.`);
  const pct = v / rules.capital * 100;
  pct > rules.maxPos ? add("p", "warn", "Position size", `${inr(v)} exposure is ${pct.toFixed(0)}% of capital; your limit is ${rules.maxPos}%.`, "Oversized position") : add("p", "ok", "Position size", `${pct.toFixed(1)}% of capital.`);
  trades.length >= rules.maxTrades ? add("p", "warn", "Overtrading", `This would be trade ${trades.length + 1} today; your limit is ${rules.maxTrades}.`, "Overtrading") : add("p", "ok", "Trades today", `Trade ${trades.length + 1} of ${rules.maxTrades}.`);
  const closed = trades.filter((t) => !t.open), lt = closed[closed.length - 1];
  if (lt && lt.pnl < 0 && clock - lt.t < rules.cooldown && clock >= lt.t) {
    const avg = closed.reduce((a, t) => a + t.risk, 0) / closed.length, mins = clock - lt.t;
    r.risk >= avg * 1.3 ? add("p", "bad", "Revenge-trade pattern", `Your last trade lost ${inr(-lt.pnl)} ${mins} min ago, and this one risks ${inr(r.risk)}, ${(r.risk / avg).toFixed(1)}× your usual size. Bigger bets right after a loss are how a bad day becomes a very bad one.`, "Revenge trade") : add("p", "warn", "Cool-down", `Your last trade lost ${inr(-lt.pnl)} ${mins} min ago. Your cool-down is ${rules.cooldown} minutes.`, "Inside cool-down");
  }
  const lv = C.some((x) => x.lv === "bad") ? "bad" : C.some((x) => x.lv === "warn") ? "warn" : "ok";
  const cap = Math.min(rules.maxRisk, Math.max(0, room - ch.total)), safe = r.per > 0 ? Math.max(0, Math.min(Math.floor(cap / r.per), Math.floor(free / (marginReq({ ...o, qty: 1 }) || 1)))) : 0;
  return { o, r, v, ch, mr, C, lv, safe };
}

export function template(res: Result, exchBlock: boolean, c: Ctx): string {
  const bad = res.C.filter((x) => x.lv === "bad" || x.lv === "warn");
  if (!bad.length) return `This trade fits every rule. ${inr(res.r.risk)} is at risk and the round trip costs about ${inr2(res.ch.total)}. You still have ${inr(c.rules.maxDailyLoss - lossToday(c))} of today's loss limit left.`;
  const unit = res.o.I.lot > 1 ? "lot" : "share";
  const first = bad.find((x) => x.lv === "bad" && x.g === "m") || bad.find((x) => x.name === "Revenge-trade pattern") || bad.find((x) => x.lv === "bad") || bad[0];
  return `${bad.length} check${bad.length > 1 ? "s flag" : " flags"} this order. Most important: ${first.txt}\n${exchBlock ? "The exchange or broker would refuse this order, so it cannot be placed." : res.safe > 0 ? `Within your own limits and free margin, the most you could trade is ${res.safe} ${unit}${res.safe === 1 ? "" : "s"}${res.o.sl == null ? ", with a stop-loss" : ""}. The decision is yours.` : "Your own rules leave no room for this trade today. The decision is yours."}`;
}
export const exchBlocked = (res: Result): boolean => res.C.some((x) => x.g === "m" && x.lv === "bad");

/** The journal row a placed order becomes. */
export function tradeFromResult(res: Result, clock: number): Trade {
  const o = res.o, flags = res.C.filter((x) => (x.lv === "warn" || x.lv === "bad") && x.flag).map((x) => x.flag as string);
  return { t: clock, id: o.I.id, nm: o.I.name.replace(/ \(.*\)/, ""), seg: o.I.seg, ex: o.I.seg === "EQ" ? o.ex : o.I.ex!, prod: o.prod, side: o.side, qty: o.qty, risk: Math.round(res.r.risk), chg: Math.round(res.ch.total), pnl: 0, flags, open: true, ovr: res.lv !== "ok", mar: Math.round(res.mr) };
}
export const closedTrade = (t: Trade, how: "win" | "loss"): Trade => ({ ...t, open: false, pnl: Math.round(how === "win" ? t.risk * 1.5 : -t.risk) });

// ---- Weekly report ----
export function todayStats(c: Ctx): DayStat {
  const f = (x: string) => c.trades.filter((t) => t.flags.includes(x)).length;
  return { d: "Today", pnl: netToday(c), rev: f("Revenge trade"), over: c.trades.length > c.rules.maxTrades ? 1 : 0, exp: f("Options on expiry day"), nosl: f("No stop-loss"), ovr: c.trades.filter((t) => t.ovr).length, brk: c.trades.reduce((a, t) => a + t.flags.length, 0), chg: c.trades.reduce((a, t) => a + t.chg, 0) };
}
export const allDays = (c: Ctx): DayStat[] => [...PAST, { d: "Mon 14", pnl: -2600, rev: 1, over: 0, exp: 0, nosl: 1, ovr: 1, brk: 2, chg: 240 }, todayStats(c)];
export function weekTemplate(all: DayStat[], rules: Rules): string {
  const tot = all.reduce((a, d) => a + d.pnl, 0), chg = all.reduce((a, d) => a + d.chg, 0), worst = all.reduce((a, d) => (d.pnl < a.pnl ? d : a)), ovr = all.reduce((a, d) => a + d.ovr, 0), rev = all.reduce((a, d) => a + d.rev, 0);
  return `Last 5 sessions: ${inr(tot)} net, after paying ${inr(chg)} in charges and taxes. Worst session: ${worst.d} (${inr(worst.pnl)}).\nYou overrode ${ovr} warnings and placed ${rev} revenge trades (a bigger trade soon after a loss).\nFocus for next week: respect the ${rules.cooldown}-minute cool-down after a loss, and size every trade to your ${inr(rules.maxRisk)} risk limit.`;
}
export const KPIS: [string, keyof DayStat][] = [["Revenge trades", "rev"], ["Expiry-day options", "exp"], ["No stop-loss", "nosl"], ["Warnings overridden", "ovr"], ["Rule breaks", "brk"]];
export const MARKET_RULES: [string, string][] = [
  ["Trading hours", "Pre-open 09:00–09:15, normal market 09:15–15:30 IST, Monday to Friday. Cash market also has a closing-price session until 16:00; futures and options close at 15:30. Closed on weekends and exchange holidays (the demo marks Fri 25 Dec, Christmas; check the full list on nseindia.com)."],
  ["Expiry days", "NIFTY weekly options expire every Tuesday (NSE); SENSEX weekly every Thursday (BSE). BANKNIFTY and stock F&O are monthly only, last Tuesday. Holiday expiries move to the previous trading day."],
  ["Lot sizes", "NIFTY 65, BANKNIFTY 30, FINNIFTY 60, SENSEX 20 (25 for contracts from Jan 2027)."],
  ["Products", "CNC: delivery shares. MIS: intraday, auto square-off around 15:20. NRML: carry F&O positions."],
  ["Margin", "Intraday shares capped at 5× leverage (20% margin). Futures roughly 12% of contract value here. Option buyers pay the full premium."],
  ["Price bands and ban list", "Cash stocks have 2/5/10/20% bands. Stocks above 95% of the market-wide open-interest limit enter the F&O ban: no new positions."],
  ["STT from 1 Apr 2026", "Futures 0.05% on sell. Options 0.15% on sell premium (and on exercise). Delivery 0.1% both sides. Intraday shares 0.025% on sell."],
  ["Other charges", "Exchange transaction fees, SEBI ₹10 per crore, stamp duty on buy (0.015% delivery, 0.003% intraday and options, 0.002% futures), 18% GST on fees and brokerage."],
];

// ---- Instrument info line ----
export function instInfoText(I: Inst, c: Ctx, pxDate: string): string {
  return I.seg === "EQ"
    ? `Cash market · ${I.dyn ? "NSE" : "trades on NSE and BSE"}${I.series ? " · series " + I.series + (T2T.includes(I.series) ? " (trade-to-trade: delivery only)" : "") : ""}${I.band ? " · price band " + I.band + "%" : ""} · ${I.lc ? `last close ₹${I.px} (NSE, ${pxDate}, not live)` : I.px ? "sample price ₹" + I.px : "no price on file: enter the price from your broker app"}`
    : `${I.seg === "FUT" ? "Futures" : "Options"} on ${I.ex} · lot size ${I.lot} · ${I.edl ? "expiry " + I.edl : typeof I.exp === "number" ? "weekly expiry " + (I.exp === 2 ? "Tuesday" : "Thursday") : "monthly expiry Tue 29 Dec"}${isExpiry(I, c) ? " · EXPIRES TODAY" : ""}${I.ban ? " · in F&O ban (sample)" : ""} · ${I.dyn ? "simulated price" : "sample price"} ₹${I.px}`;
}
export interface Sel { ex: Ex; prod: Prod; side: Side }
/** Selecting an instrument forces exchange and product to ones it allows. */
export function fixSel(I: Inst, s: Sel): Sel {
  let { ex, prod } = s;
  if (I.seg !== "EQ" || I.dyn) ex = I.ex || "NSE";
  if (I.seg === "EQ" && prod === "NRML") prod = "MIS";
  if (I.seg !== "EQ" && prod === "CNC") prod = "NRML";
  return { ...s, ex, prod };
}

// ---- Scenarios ----
export interface Scen { l: string; set: { inst: string; ex?: Ex; prod: Prod; side: Side; qty: number; price: number; sl: number | "" }; day: number; time: string }
export const SCEN: Scen[] = [
  { l: "Clean intraday trade", set: { inst: "RELIANCE", ex: "NSE", prod: "MIS", side: "BUY", qty: 50, price: 1240, sl: 1225 }, day: 1, time: "11:20" },
  { l: "Revenge trade after a loss", set: { inst: "BNPE", prod: "NRML", side: "BUY", qty: 5, price: 650, sl: 575 }, day: 1, time: "11:05" },
  { l: "NIFTY options on expiry Tuesday", set: { inst: "NIFTYCE", prod: "MIS", side: "BUY", qty: 4, price: 45, sl: "" }, day: 1, time: "13:40" },
  { l: "Oversized futures, no stop", set: { inst: "NIFTYFUT", prod: "NRML", side: "BUY", qty: 2, price: 25770, sl: "" }, day: 2, time: "11:30" },
  { l: "Order after market close", set: { inst: "TCS", ex: "BSE", prod: "CNC", side: "BUY", qty: 20, price: 2562, sl: 2510 }, day: 2, time: "16:10" },
  { l: "Stock in F&O ban", set: { inst: "BANNEDFUT", prod: "NRML", side: "BUY", qty: 1, price: 148, sl: 142 }, day: 2, time: "11:30" },
  { l: "Price outside circuit band", set: { inst: "SMALLCO", ex: "NSE", prod: "CNC", side: "BUY", qty: 200, price: 230, sl: 220 }, day: 2, time: "11:30" },
];

// ---- Agent team ----
export const BEH = ["Revenge-trade pattern", "Cool-down", "Overtrading", "Trades today"];
export const SEV: Record<Level, number> = { ok: 0, info: 0, warn: 1, bad: 2 };
export const LV: Verdict[] = ["ok", "warn", "bad"];
export const WORD: Record<Verdict, string> = { ok: "CLEAR", warn: "WARNING", bad: "BLOCK" };
export interface Agent { id: string; name: string; job: string; pick: (c: Check) => boolean; role: string; tools: string[] }
export const AGENTS: Agent[] = [
  { id: "cost", name: "Cost Analyst Agent", job: "Does the job of: an accountant working out brokerage, STT, stamp duty, exchange fees and GST.", pick: (c) => c.g === "c",
    role: "You are the Cost Analyst Agent. You do the job of an accountant. Work out what this trade really costs: brokerage, STT, exchange fees, SEBI fee, stamp duty, GST, DP charge, and the price move needed just to break even. Compare the charges with the money at risk.",
    tools: ["get_order", "get_charge_breakdown", "run_cost_check"] },
  { id: "risk", name: "Risk Manager Agent", job: "Does the job of: a personal risk manager enforcing the trader's loss limits, stop-loss and position size.", pick: (c) => c.g === "p" && !BEH.includes(c.name),
    role: "You are the Risk Manager Agent. You do the job of a personal risk manager. Enforce the trader's own rules: stop-loss, max risk per trade, daily loss limit and position size. Say the largest size their rules allow.",
    tools: ["get_order", "get_rules", "get_account", "run_risk_checks"] },
  { id: "beh", name: "Behaviour Coach Agent", job: "Does the job of: a trading coach who spots revenge trading, overtrading and tilt.", pick: (c) => BEH.includes(c.name),
    role: "You are the Behaviour Coach Agent. You do the job of a trading coach. Look at today's trades and timing to spot revenge trading (bigger bets soon after a loss), trading inside the cool-down, and overtrading. Be kind but direct.",
    tools: ["get_order", "get_today_trades", "get_rules", "run_behaviour_checks"] },
];
export const SUP = { id: "sup", name: "Supervisor Agent", job: "Does the job of: a senior risk officer who reads every report and signs off on the decision." };
export const AGENT_FMT = "\n\nCall your tools first and use their exact numbers. Never recommend buying or selling a security and never predict prices. Reply in exactly this format:\nVERDICT: CLEAR or WARNING or BLOCK\n- finding (max 3 bullets, each under 25 words, with rupee figures)";
export const AGENT_INTRO = " You are one agent in TradeGuard, a pre-trade risk team for an Indian retail trader.";
export const SYS = `You are TradeGuard's Review Agent, doing the job of a trading mentor, and a pre-trade risk coach for an Indian retail trader on NSE/BSE. You never recommend buying or selling any security and never predict prices. You explain risk against exchange rules (hours, expiry, lot size, margin, price bands, F&O ban), costs (STT, stamp duty, GST, fees) and the trader's OWN rules and recent behaviour, in plain calm language using the exact rupee numbers from the tools. At most 4 short sentences. End by reminding them the decision is theirs.`;
export const okey = (o: Order, c: Ctx): string => [o.I.id, o.side, o.ex, o.prod, o.qty, o.px, o.sl, c.clock, c.dayI].join("|");

type ToolRow = [string, () => unknown];
export function agentToolTable(a: Agent, res: Result, c: Ctx): Record<string, ToolRow> {
  const o = res.o, mine = res.C.filter(a.pick).map((x) => ({ rule: x.name, level: x.lv, detail: x.txt }));
  const { rules, trades, clock, dayI } = c;
  return {
    get_order: ["The order being checked.", () => ({ instrument: o.I.name, segment: o.I.seg, exchange: o.I.seg === "EQ" ? o.ex : o.I.ex, product: o.prod, side: o.side, qty: o.qty, lotSize: o.I.lot, units: o.qty * o.I.lot, price: o.px, stopLoss: o.sl, exposure: Math.round(res.v), moneyAtRisk: Math.round(res.r.risk) })],
    get_market_session: ["Trading day, time, market status and which contracts expire today.", () => ({ day: DAYS[dayI].d + " 2026", time: tstr(clock), status: session(clock, dayI)[0], hours: "pre-open 09:00-09:15, normal 09:15-15:30 IST", expiries: expiringToday(c) })],
    get_instrument: ["Contract rules for the instrument.", () => ({ segment: o.I.seg, lotSize: o.I.lot, priceBandPct: o.I.band || null, inFnoBan: !!o.I.ban, expiry: typeof o.I.exp === "number" ? (o.I.exp === 2 ? "weekly Tuesday" : "weekly Thursday") : (o.I.seg === "EQ" ? null : "monthly, last Tuesday"), expiresToday: isExpiry(o.I, c), samplePrice: o.I.px })],
    get_margin: ["Margin needed for this order and free margin in the account.", () => ({ marginNeeded: Math.round(res.mr), marginFree: Math.round(marginFree(c)), misLeverageCap: "5x for intraday shares" })],
    get_charge_breakdown: ["Round-trip charges for this order at 2026 rates.", () => { const ch = res.ch, r2 = (x: number) => Math.round(x * 100) / 100; return { brokerage: r2(ch.brk), stt: r2(ch.stt), exchangeFees: r2(ch.exch), sebiFee: r2(ch.sebi), stampDuty: r2(ch.stamp), gst: r2(ch.gst), dpCharge: r2(ch.dp), total: r2(ch.total), breakevenMovePerUnit: r2(ch.be), chargesAsPctOfRisk: res.r.risk ? r2(ch.total / res.r.risk * 100) : null, warnAbovePct: rules.maxCostPct }; }],
    get_rules: ["The trader's own risk rules.", () => ({ ...rules })],
    get_account: ["Account state today.", () => ({ capital: rules.capital, netPnlToday: Math.round(netToday(c)), lossToday: Math.round(lossToday(c)), dailyLossRoomLeft: Math.round(rules.maxDailyLoss - lossToday(c)), maxSizeWithinRules: res.safe })],
    get_today_trades: ["Today's trades in time order.", () => (trades.map((t) => ({ time: tstr(t.t), instrument: t.nm, side: t.side, qty: t.qty, risk: t.risk, netPnl: t.open ? null : t.pnl - t.chg, open: t.open, overridden: !!t.ovr })) as unknown[]).concat([{ now: tstr(clock) }])],
    run_exchange_checks: ["Run the exchange rule calculator and return its results.", () => mine],
    run_cost_check: ["Run the cost calculator and return its result.", () => mine],
    run_risk_checks: ["Run the risk-limit calculator and return its results.", () => mine],
    run_behaviour_checks: ["Run the behaviour-pattern detector and return its results.", () => mine],
  };
}
export interface AgentOut { st: Verdict | "idle" | "run"; text?: string; off?: boolean }
export function offline(a: Agent, res: Result): { v: Verdict; text: string } {
  const mine = res.C.filter(a.pick), w = mine.reduce((m, x) => Math.max(m, SEV[x.lv]), 0);
  const top = mine.filter((x) => SEV[x.lv] > 0); const show = (top.length ? top : mine).slice(0, 3);
  return { v: LV[w], text: show.map((x) => "- " + x.name + ": " + x.txt).join("\n") || "- Nothing to flag." };
}
export const parseV = (t: string, k: string): Verdict | null => { const m = t.match(new RegExp(k + ":\\s*(CLEAR|WARNING|BLOCK)", "i")); return m ? ({ CLEAR: "ok", WARNING: "warn", BLOCK: "bad" } as const)[m[1].toUpperCase() as "CLEAR" | "WARNING" | "BLOCK"] : null; };
export const stripLine = (t: string, k: string): string => t.replace(new RegExp("^\\s*" + k + ":.*\\n?", "i"), "").trim();
export function supervisorReports(res: Result, team: Record<string, AgentOut>): { reports: string; mw: number; hard: boolean } {
  const hard = exchBlocked(res);
  const mr = res.C.filter((x) => x.g === "m"), mw = mr.reduce((m, x) => Math.max(m, SEV[x.lv]), 0);
  const reports = ["Exchange and market rules (checked by the rules engine) — " + WORD[LV[mw]] + "\n" + (mr.map((x) => "- " + x.name + ": " + x.txt).join("\n") || "- Nothing to flag."), ...AGENTS.map((a) => `${a.name} — ${WORD[team[a.id].st as Verdict]}\n${team[a.id].text}`)].join("\n\n");
  return { reports, mw, hard };
}
export const supPrompt = (res: Result, reports: string, hard: boolean): string => `You are the Supervisor Agent in TradeGuard. You do the job of a senior risk officer who reads every specialist report and signs off. Order: ${res.o.side} ${res.o.qty} ${res.o.I.name} @ ₹${res.o.px}, product ${res.o.prod}. Largest size within the trader's rules: ${res.safe}. ${hard ? "An exchange rule blocks this order, so your decision must be BLOCK." : ""}\n\nSpecialist reports:\n${reports}\n\nNever recommend buying or selling a security. Reply in exactly this format:\nDECISION: CLEAR or WARNING or BLOCK\nACTION: one short line (for example: Cancel, Resize to N, or OK to place)\nREASON: two or three plain sentences with the key rupee numbers. End by saying the final decision is the trader's.`;
export function supOffline(res: Result, team: Record<string, AgentOut>, mw: number, hard: boolean, c: Ctx): AgentOut {
  const w = AGENTS.reduce((m, a) => Math.max(m, SEV[team[a.id].st as Level]), mw);
  return { st: LV[w], text: "ACTION: " + (LV[w] === "ok" ? "OK to place" : res.safe > 0 && res.safe < res.o.qty && !hard ? "Resize to " + res.safe : "Cancel") + "\nREASON: " + template(res, hard, c), off: true };
}
/** The Supervisor can make a decision stricter, never looser than the hard rules. Returns null if unchanged. */
export function guardrail(sup: AgentOut, res: Result, hard: boolean): AgentOut | null {
  const floor = hard ? 2 : SEV[res.lv] === 2 ? 2 : 0;
  if (SEV[sup.st as Level] < floor) return { ...sup, st: LV[floor], text: sup.text + "\n(Guardrail: raised to BLOCK. A hard rule cannot be overridden by an agent, so the action is Cancel.)" };
  return null;
}

// ---- NSE lists and simulated option chain ----
export type EqRow = [string, string, string, number];
export type FoRow = [string, string, number[]];
export const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DOWN = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
export const IDXN: Record<string, string> = { NIFTY: "Nifty 50", BANKNIFTY: "Nifty Bank", FINNIFTY: "Nifty Financial Services", MIDCPNIFTY: "Nifty Midcap Select", NIFTYNXT50: "Nifty Next 50" };
export const STEP: Record<string, number> = { NIFTY: 50, BANKNIFTY: 100, SENSEX: 100, FINNIFTY: 50, MIDCPNIFTY: 25, NIFTYNXT50: 100 };
export interface NseLists { months: string[]; px: Record<string, number[]>; idx: Record<string, number[]>; pxDate: string; foMap: Map<string, FoRow> }
export const spotOf = (sym: string, N: NseLists): number | "" => { const i = N.idx[IDXN[sym]], p = N.px[sym]; return i ? i[0] : p ? p[0] : sym === "SENSEX" ? 85640 : ""; };
export const stepFor = (sym: string, s: number): number => STEP[sym] || (s < 250 ? 5 : s < 500 ? 10 : s < 1000 ? 20 : s < 2000 ? 50 : s < 5000 ? 100 : 200);
export const iso = (d: Date): string => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
export const lab = (d: Date): string => DOWN[d.getDay()] + " " + d.getDate() + " " + MON[d.getMonth()] + " " + d.getFullYear();
export const nowD = (c: Ctx): Date => new Date(2026, 11, DAYS[c.dayI].dt, Math.floor(c.clock / 60), c.clock % 60);
export function expiries(sym: string, c: Ctx): Date[] {
  const n = nowD(c), out: Date[] = [], wk = sym === "NIFTY" ? 2 : sym === "SENSEX" ? 4 : null;
  if (wk != null) { const d = new Date(n.getFullYear(), n.getMonth(), n.getDate()); while (d.getDay() !== wk) d.setDate(d.getDate() + 1); for (let i = 0; i < 6; i++) { const e = new Date(d); e.setDate(d.getDate() + 7 * i); out.push(e); } }
  else for (let m = 0; m < 4; m++) { const e = new Date(n.getFullYear(), n.getMonth() + m + 1, 0); while (e.getDay() !== 2) e.setDate(e.getDate() - 1); out.push(e); }
  return out.filter((e) => e.getTime() + (15 * 60 + 30) * 60000 > n.getTime());
}
export function lotFor(sym: string, e: Date, N: NseLists): number { const r = N.foMap.get(sym); if (!r) return 1; const i = N.months.indexOf(MON[e.getMonth()].toUpperCase() + "-" + String(e.getFullYear()).slice(2)); return (i >= 0 && r[2][i]) || r[2].find((x) => x) || 1; }
const Nn = (x: number): number => { const t = 1 / (1 + 0.2316419 * Math.abs(x)), d = 0.3989423 * Math.exp(-x * x / 2), p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return x > 0 ? 1 - p : p; };
const bs = (S: number, K: number, T: number, v: number, call: boolean): number => { const r = 0.065, sq = v * Math.sqrt(T), d1 = (Math.log(S / K) + (r + v * v / 2) * T) / sq, d2 = d1 - sq; return call ? S * Nn(d1) - K * Math.exp(-r * T) * Nn(d2) : K * Math.exp(-r * T) * Nn(-d2) - S * Nn(-d1); };
export interface ChainRow { K: number; c: number; p: number; atm: boolean }
export interface Chain { rows: ChainRow[]; info: string }
/** ev = chosen expiry as yyyy-mm-dd. Returns rows plus the info line shown under the inputs. */
export function buildChain(sym: string, S: number, vPct: number, ev: string, c: Ctx, N: NseLists): Chain {
  const v = (vPct || 30) / 100;
  if (!ev) return { rows: [], info: "No expiry left for this underlying at this time." };
  if (!S) return { rows: [], info: "Enter the spot price you see on your broker app to build the chain. There is no live price here." };
  const e = new Date(ev + "T15:30:00"), T = Math.max((e.getTime() - nowD(c).getTime()) / (365 * 864e5), 1 / (365 * 24)), st = stepFor(sym, S), atm = Math.round(S / st) * st, lot = lotFor(sym, e, N), px = (x: number) => Math.max(0.05, Math.round(x * 20) / 20);
  const rows: ChainRow[] = [];
  for (let i = -10; i <= 10; i++) { const K = atm + i * st; if (K <= 0) continue; rows.push({ K, c: px(bs(S, K, T, v, true)), p: px(bs(S, K, T, v, false)), atm: i === 0 }); }
  return { rows, info: `SIMULATED prices, not live. Worked out from spot ₹${S}${S === spotOf(sym, N) ? ` (NSE close, ${N.pxDate})` : ""}, ${Math.round(v * 100)}% volatility and ${(T * 365).toFixed(1)} days to expiry. Lot size ${lot} (NSE file). Strike gap ${st} is an approximation of NSE's. Real prices and open interest need a live data feed. Click a premium to load it into the order.` };
}
export function futuresInst(sym: string, S: number, ev: string, c: Ctx, N: NseLists): Inst {
  const m = new Date(+ev.slice(0, 4), +ev.slice(5, 7), 0); while (m.getDay() !== 2) m.setDate(m.getDate() - 1);
  const T = Math.max((new Date(iso(m) + "T15:30:00").getTime() - nowD(c).getTime()) / (365 * 864e5), 0);
  return { id: `FUT|${sym}|${iso(m)}`, name: `${sym} futures ${lab(m)}`, seg: "FUT", lot: lotFor(sym, m, N), px: Math.round(S * Math.exp(0.065 * T) * 20) / 20, ex: sym === "SENSEX" ? "BSE" : "NSE", exp: "M", edt: iso(m), edl: lab(m), under: sym, dyn: true };
}
export function optionInst(sym: string, ev: string, K: number, o: string, p: number, N: NseLists): Inst {
  const d = new Date(ev + "T15:30:00"), wk = sym === "NIFTY" || sym === "SENSEX";
  return { id: `OPT|${sym}|${ev}|${K}|${o}`, name: `${sym} ${K} ${o} ${lab(d)}`, seg: "OPT", lot: lotFor(sym, d, N), px: p, ex: sym === "SENSEX" ? "BSE" : "NSE", exp: wk ? (sym === "NIFTY" ? 2 : 4) : "M", edt: ev, edl: lab(d), under: sym, dyn: true };
}
/** A searched cash share the demo has no sample instrument for. */
export const dynEquity = (s: string, r: EqRow, px: Record<string, number[]>): Inst => ({ id: s, name: s + " · " + r[1], seg: "EQ", lot: r[3] || 1, px: px[s] ? px[s][0] : 0, lc: !!px[s], series: r[2], ex: "NSE", dyn: true });
/** Replace any other dynamic instrument of the same segment, then upsert. */
export function addDyn(list: Inst[], I: Inst): Inst[] {
  const kept = list.filter((i) => !(i.dyn && i.seg === I.seg && i.id !== I.id));
  return kept.some((i) => i.id === I.id) ? kept.map((i) => (i.id === I.id ? Object.assign({}, i, I) : i)) : [...kept, I];
}

// ---- Share search ----
export interface Sug { s: string; n: string; ser?: string; fo: boolean; sl: string; nl: string; w: string[] }
export function buildSugi(eq: EqRow[], foMap: Map<string, FoRow>): Sug[] {
  const eqSet = new Set(eq.map((r) => r[0])), out: Sug[] = [];
  const mk = (s: string, n: string, fo: boolean, ser?: string): Sug => { const sl = s.toLowerCase(), nl = n.toLowerCase(); return { s, n, ser, fo, sl, nl, w: (sl + " " + nl).split(/[^a-z0-9&]+/).filter(Boolean) }; };
  eq.forEach((r) => out.push(mk(r[0], r[1], foMap.has(r[0]), r[2])));
  foMap.forEach((r) => { if (!eqSet.has(r[1])) out.push(mk(r[1], r[0], true)); });
  return out;
}
/** Every typed word must start a word of the symbol or company name; symbol-prefix matches rank first. */
export function sugSearch(q: string, SUGI: Sug[]): Sug[] {
  const t = q.split(/\s+/).filter(Boolean), out: [number, Sug][] = [];
  for (const x of SUGI) { if (t.every((k) => x.w.some((w) => w.startsWith(k)))) out.push([x.sl.startsWith(q) ? 0 : x.nl.startsWith(q) ? 1 : 2, x]); }
  if (!out.length) for (const x of SUGI) if (x.nl.includes(q) || x.sl.includes(q)) out.push([3, x]);
  return out.sort((a, b) => a[0] - b[0] || a[1].s.length - b[1].s.length || (a[1].s < b[1].s ? -1 : 1)).slice(0, 10).map((r) => r[1]);
}
