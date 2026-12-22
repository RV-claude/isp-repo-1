// Typed wrapper over NSE's official lists (static JSON, bundled). Share and index prices are last closes, not live.
import raw from "./nse-data.json";
import { buildSugi, seedInsts, type EqRow, type FoRow, type NseLists } from "./engine";

export const eq = raw.eq as EqRow[];
export const eqMap = new Map<string, EqRow>(eq.map((r) => [r[0], r]));
export const foMap = new Map<string, FoRow>((raw.fo as FoRow[]).map((r) => [r[1], r]));
foMap.set("SENSEX", ["SENSEX (BSE)", "SENSEX", [20, 25, 25, 25]]);

export const N: NseLists = { months: raw.months, px: raw.px as Record<string, number[]>, idx: raw.idx as Record<string, number[]>, pxDate: raw.pxDate, foMap };
export const SUGI = buildSugi(eq, foMap);
export const initialInsts = () => seedInsts(N.px);
