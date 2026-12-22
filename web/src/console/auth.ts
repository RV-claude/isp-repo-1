/** Supabase sign-in for the live console. Writes the same `tg_session` the site and broker prototype read. */
import { createClient, type Session as SbSession, type SupabaseClient } from "@supabase/supabase-js";
import { getSignIn, saveSession, type Session } from "../api";

let client: SupabaseClient | null = null;

export const toSession = (s: SbSession): Session => ({
  access: s.access_token,
  refresh: s.refresh_token,
  exp: s.expires_at || Date.now() / 1000 + 3600,
  email: s.user?.email || "",
});

/** Call after setSignIn. Keeps `tg_session` in step with the Supabase client. */
export async function startAuth(onChange: (event: string) => void): Promise<SupabaseClient | null> {
  const si = getSignIn();
  if (!si) return null;
  if (!client) {
    client = createClient(si.url, si.anon_key, { auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true } });
    client.auth.onAuthStateChange((event, s) => {
      if (s) saveSession(toSession(s));
      else if (event === "SIGNED_OUT") saveSession(null);
      if (event === "SIGNED_IN" || event === "SIGNED_OUT") onChange(event);
    });
  }
  const { data, error } = await client.auth.getSession();
  if (error) throw error;
  if (data.session) saveSession(toSession(data.session));
  return client;
}

export const authClient = () => client;

/** Google sends errors back in the URL; show them once and clean the address bar. */
export function takeOAuthError(): string {
  const p = new URLSearchParams(location.search), h = new URLSearchParams(location.hash.slice(1));
  const raw = p.get("error_description") || h.get("error_description") || p.get("error") || h.get("error");
  if (!raw) return "";
  history.replaceState(null, "", location.pathname);
  return raw.replace(/\+/g, " ").replace(/_/g, " ");
}
