import { CONFIG, LIVE } from "./config";

export interface Sess { access: string; refresh: string; exp: number; email: string }

export const loadSession = (): Sess | null => JSON.parse(localStorage.getItem("tg_session") || "null");
export const saveSession = (s: Sess | null) => (s ? localStorage.setItem("tg_session", JSON.stringify(s)) : localStorage.removeItem("tg_session"));

/** The password goes to Supabase's own sign-in service, never to TradeGuard's server. */
export async function sbCall(path: string, body: unknown): Promise<any> {
  let r: Response;
  try {
    r = await fetch(CONFIG.SUPABASE_URL + "/auth/v1" + path, { method: "POST", headers: { "content-type": "application/json", apikey: CONFIG.SUPABASE_ANON_KEY }, body: JSON.stringify(body) });
  } catch {
    throw new Error(LIVE ? "Could not reach the sign-in service. Check your connection and try again." : "Sign-in does not work in this preview. Open https://rv-claude.github.io/isp-repo-1/ in your browser.");
  }
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error_description || j.msg || j.message || "Sign-in failed.");
  return j;
}

export function keep(j: any, email: string): Sess {
  const s: Sess = { access: j.access_token, refresh: j.refresh_token, exp: Date.now() / 1000 + (j.expires_in || 3600), email: (j.user && j.user.email) || email };
  saveSession(s);
  return s;
}

/** Returns true when a Google sign-in redirect left tokens in the address bar; they are saved and the hash becomes #login. */
export function syncSessionFromHash(): boolean {
  const p = new URLSearchParams(location.hash.slice(1)), t = p.get("access_token");
  if (!t) return false;
  let email = "";
  try { email = JSON.parse(atob(t.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))).email || ""; } catch { /* keep blank */ }
  keep({ access_token: t, refresh_token: p.get("refresh_token"), expires_in: +(p.get("expires_in") || 0) || 3600 }, email);
  history.replaceState(null, "", location.pathname + location.search + "#login");
  return true;
}

export async function googleSignIn(): Promise<void> {
  const { createClient } = await import("@supabase/supabase-js");
  const { error } = await createClient(CONFIG.SUPABASE_URL, CONFIG.SUPABASE_ANON_KEY).auth.signInWithOAuth({ provider: "google", options: { redirectTo: "https://isp-repo-1-six.vercel.app/" } });
  if (error) throw error;
}
