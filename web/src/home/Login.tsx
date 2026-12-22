import { useState } from "react";
import { CONFIGURED } from "./config";
import { googleSignIn, keep, sbCall, type Sess } from "./auth";

export function Login({ session, setSession, onSignOut, hidden }: { session: Sess | null; setSession: (s: Sess | null) => void; onSignOut: () => void; hidden: boolean }) {
  const [email, setEmail] = useState(""), [pass, setPass] = useState("");
  const [msg, setMsg] = useState<{ t: string; kind: string }>({ t: "", kind: "" });
  const [gBusy, setGBusy] = useState(false);
  const say = (t: string, kind = "") => setMsg({ t, kind });
  function creds() {
    const e = email.trim();
    if (!e || pass.length < 6) { say("Enter your email and a password of at least 6 characters.", "err"); return null; }
    return { email: e, password: pass };
  }
  const fail = (x: unknown) => say(x instanceof Error ? x.message : String(x), "err");
  async function submit(ev: React.FormEvent) {
    ev.preventDefault();
    const c = creds(); if (!c) return;
    say("Signing in…");
    try { const s = keep(await sbCall("/token?grant_type=password", c), c.email); setSession(s); setPass(""); say("Signed in.", "good"); } catch (x) { fail(x); }
  }
  async function signUp() {
    const c = creds(); if (!c) return;
    say("Creating account…");
    try {
      const j = await sbCall("/signup", c);
      if (j.access_token) { setSession(keep(j, c.email)); setPass(""); say("Account created. You are signed in.", "good"); }
      else say("Account created. Check your email to confirm, then sign in.", "good");
    } catch (x) { fail(x); }
  }
  async function google() {
    setGBusy(true); say("Connecting to Google…");
    try { await googleSignIn(); } catch (e) { say((e as Error).message || "Could not start Google sign-in.", "err"); setGBusy(false); }
  }
  return (
    <section className="page" id="p-login" hidden={hidden}><div className="wrap"><div className="login card">
      <p className="eyebrow">Log in</p>
      <h2 style={{ fontSize: 34 }}>Welcome to TradeGuard</h2>
      <p className="mute" id="authState" style={{ marginTop: 10 }}>{session ? "" : CONFIGURED ? "Sign in to use the live console. The rest of the site is open." : "Sign-in is not connected yet."}</p>
      <button className="btn pri" type="button" id="gSign" style={{ marginTop: 22, width: "100%" }} disabled={gBusy} onClick={google}>Continue with Google</button>
      <p className="mute" style={{ textAlign: "center", margin: "14px 0 0" }}>or use email</p>
      <form id="authForm" noValidate hidden={!!session} onSubmit={submit}>
        <label>Email<input className="field" id="au-email" type="email" autoComplete="email" required value={email} onChange={e => setEmail(e.target.value)} /></label>
        <label>Password<input className="field" id="au-pass" type="password" autoComplete="current-password" minLength={6} required value={pass} onChange={e => setPass(e.target.value)} /></label>
        <div className="cta-row" style={{ margin: 0 }}><button className="btn pri" type="submit" id="signIn">Log in</button><button className="btn" type="button" id="signUp" onClick={signUp}>Create account</button></div>
        <p className={"msg " + msg.kind} id="authMsg" role="status">{msg.t}</p>
      </form>
      <div id="signedIn" hidden={!session}><p>Signed in as <b id="who">{session?.email || ""}</b>.</p><div className="cta-row"><a className="btn pri" href="#dashboard">Open your dashboard</a><a className="btn" href="#home">Explore the website</a><button className="btn" type="button" id="signOut" onClick={onSignOut}>Log out</button></div></div>
      <p className="cap" style={{ textAlign: "left", marginTop: 18 }}>Sign-in uses Supabase Auth. Use a throwaway email and password for the expo. Never reuse a real bank or broker password.</p>
    </div></div></section>
  );
}
