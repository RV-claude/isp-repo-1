import { useEffect, useRef, useState } from "react";
import { api, AuthError } from "./api";
import type { CheckResult, Order } from "./types";

export type CheckState =
  | { kind: "idle" }
  | { kind: "busy"; last?: CheckResult }
  | { kind: "ok"; result: CheckResult }
  | { kind: "error"; message: string }
  | { kind: "auth" };

/** Re-checks the planned trade shortly after every change. Preview mode: engine wording, nothing is logged. */
export function useCheck(order: Order | null): CheckState {
  const [state, setState] = useState<CheckState>({ kind: "idle" });
  const latest = useRef(0);
  const key = JSON.stringify(order);

  useEffect(() => {
    if (!order || !(order.quantity > 0 && order.price > 0)) {
      latest.current++;
      setState({ kind: "idle" });
      return;
    }
    const mine = ++latest.current;
    setState((s) => ({ kind: "busy", last: s.kind === "ok" ? s.result : s.kind === "busy" ? s.last : undefined }));
    const t = setTimeout(async () => {
      try {
        const result = await api<CheckResult>("/api/check", { order, preview: true });
        if (mine === latest.current) setState({ kind: "ok", result });
      } catch (e) {
        if (mine !== latest.current) return;
        setState(e instanceof AuthError ? { kind: "auth" } : { kind: "error", message: e instanceof Error ? e.message : String(e) });
      }
    }, 350);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return state;
}
