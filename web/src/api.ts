/** Talks to the TradeGuard service. Same saved sign-in (`tg_session`) as the site and the live console. */
import type { Health } from "./types";

// The service serves the site too, so same origin is right on Vercel and localhost. GitHub Pages has no backend: it calls the Vercel app.
const VERCEL_URL = "https://isp-repo-1-six.vercel.app";
const API_URL = location.hostname.endsWith("github.io") || location.protocol === "file:" ? VERCEL_URL : location.origin; // ?api=https://host overrides it
export const params = new URLSearchParams(location.search);
export const API = (params.get("api") || localStorage.getItem("tg_api") || API_URL).replace(/\/$/, "");

export interface Session {
  access: string;
  refresh: string;
  exp: number;
  email: string;
}

export class AuthError extends Error {}

let session: Session | null = JSON.parse(localStorage.getItem("tg_session") || "null");
let signIn: Health["sign_in"] = null;
let onWaking: (waking: boolean) => void = () => {};

export const setWakingListener = (fn: (waking: boolean) => void) => {
  onWaking = fn;
};
export const setSignIn = (s: Health["sign_in"]) => {
  signIn = s;
};

export const getSession = () => session;
export const getSignIn = () => signIn;
export const saveSession = (s: Session | null) => {
  session = s;
  if (s) localStorage.setItem("tg_session", JSON.stringify(s));
  else localStorage.removeItem("tg_session");
};

async function refresh(): Promise<void> {
  if (!session || !signIn) return;
  const r = await fetch(`${signIn.url}/auth/v1/token?grant_type=refresh_token`, {
    method: "POST",
    headers: { "content-type": "application/json", apikey: signIn.anon_key },
    body: JSON.stringify({ refresh_token: session.refresh }),
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) return saveSession(null);
  saveSession({ access: j.access_token, refresh: j.refresh_token, exp: Date.now() / 1000 + (j.expires_in || 3600), email: j.user?.email || session.email });
}

/** The free server sleeps when idle: wait for it to wake instead of failing at once. */
export async function netFetch(url: string, init: RequestInit): Promise<Response> {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(url, init);
      if (i) onWaking(false);
      return r;
    } catch {
      if (i >= 4) {
        onWaking(false);
        throw new Error("Could not reach the TradeGuard server. Check your connection and try again in a minute.");
      }
      onWaking(true);
      await new Promise((r) => setTimeout(r, [3000, 6000, 10000, 15000][i]));
    }
  }
}

export async function api<T>(path: string, body?: unknown, method?: string): Promise<T> {
  if (session && signIn && session.exp - 30 < Date.now() / 1000) await refresh();
  const headers: Record<string, string> = { "content-type": "application/json" };
  if (session) headers.authorization = "Bearer " + session.access;
  const r = await netFetch(API + path, { method: method || (body === undefined ? "GET" : "POST"), headers, body: body === undefined ? undefined : JSON.stringify(body) });
  const j = await r.json().catch(() => ({ error: "Bad reply from server" }));
  if (r.status === 401) {
    saveSession(null);
    throw new AuthError(j.error || "Log in first.");
  }
  if (!r.ok) throw new Error(j.error || `Error ${r.status}`);
  return j as T;
}

export const inr = (n: number) => "₹" + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
