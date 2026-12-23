/** Talks to the TradeGuard service. Same saved sign-in (`tg_session`) as the site and the live console. */
import type { Health } from "./types";

// The service serves the site too, so the same origin is right on Vercel and on localhost. Anywhere else (GitHub Pages, a preview, a
// file) there is no backend, so call the Vercel app. ?api=https://host overrides it.
const VERCEL_URL = "https://isp-repo-1-six.vercel.app";
const HOME_HOSTS = ["localhost", "127.0.0.1", new URL(VERCEL_URL).hostname];
export const ON_SERVICE = HOME_HOSTS.includes(location.hostname) || location.hostname.endsWith(".vercel.app");
const API_URL = ON_SERVICE ? location.origin : VERCEL_URL;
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

/** One call with a time limit. Only reads (GET) are retried; a write is tried once, so a trade is never recorded twice. */
export async function netFetch(url: string, init: RequestInit): Promise<Response> {
  const read = (init.method || "GET") === "GET";
  const tries = read ? 3 : 1, limit = read ? 20000 : 45000;
  for (let i = 0; ; i++) {
    const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), limit);
    try {
      const r = await fetch(url, { ...init, signal: ctl.signal });
      if (i) onWaking(false);
      return r;
    } catch {
      if (i + 1 >= tries) {
        onWaking(false);
        throw new Error(read ? "Could not reach the TradeGuard server. Check your connection and try again." : "The server did not answer in time. Check your journal before you retry, in case it went through.");
      }
      onWaking(true);
      await new Promise((r) => setTimeout(r, [1500, 3000][i]));
    } finally {
      clearTimeout(timer);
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
