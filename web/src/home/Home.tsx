import { useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { PAGES, CONFIGURED, CONFIG } from "./config";
import { loadSession, saveSession, syncSessionFromHash, type Sess } from "./auth";
import { useReel, type ReelCtl } from "./useReel";
import { useParallax, useReveal, useTilt } from "./useEffects";
import { Reel } from "./Reel";
import { After } from "./Sections";
import { Login } from "./Login";

const hashPage = () => { const h = location.hash.slice(1); return PAGES.includes(h) ? h : "home"; };

export function Home() {
  const [session, setSessionState] = useState<Sess | null>(() => { syncSessionFromHash(); return loadSession(); });
  const [h, setH] = useState(hashPage);
  const sess = useRef(session); sess.current = session;
  const ctl = useRef<ReelCtl | null>(null);
  const first = useRef(true);
  const setSession = (s: Sess | null) => { saveSession(s); setSessionState(s); };

  useReel(ctl); useReveal(); useTilt(); useParallax();

  const gated = () => CONFIGURED && CONFIG.REQUIRE_LOGIN && !sess.current;
  /* router and auth gate */
  function route() {
    let p = hashPage(); if (gated() && p !== "login") p = "login";
    const wasHome = !document.getElementById("p-home")!.hidden, pg = p === "login" ? "login" : "home";
    flushSync(() => setH(p));
    document.body.dataset.p = p;
    if (pg === "home") { const f = document.getElementById("demoFrame") as HTMLIFrameElement; if (!f.src) f.src = f.dataset.src!; }
    document.querySelectorAll<HTMLElement>("#nav a").forEach(a => {
      const on = a.dataset.p === (pg === "login" ? "login" : p); if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
      a.hidden = gated() && a.dataset.p !== "login";
    });
    if (p === "dashboard") { const d = document.getElementById("accountDashboard") as HTMLIFrameElement; if (!d.src) d.src = d.dataset.src!; scrollTo(0, 0); }
    else if (pg === "home" && ctl.current && !first.current) ctl.current.go(p, wasHome); else scrollTo(0, 0);
    first.current = false;
  }
  const routeRef = useRef(route); routeRef.current = route;

  useEffect(() => {
    const onHash = () => routeRef.current();
    const onClick = (e: MouseEvent) => {
      const a = (e.target as Element).closest?.<HTMLAnchorElement>('a[href^="#"]'); if (!a) return;
      if (a.dataset.sec) { e.preventDefault(); document.getElementById(a.dataset.sec)!.scrollIntoView({ behavior: "smooth" }); return; }
      const k = a.getAttribute("href")!.slice(1);
      if (k && "#" + k === location.hash && PAGES.includes(k) && k !== "login") { e.preventDefault(); ctl.current?.go(k, true); }
    };
    addEventListener("hashchange", onHash); document.addEventListener("click", onClick);
    routeRef.current();
    return () => { removeEventListener("hashchange", onHash); document.removeEventListener("click", onClick); };
  }, []);

  const signOut = () => { setSession(null); sess.current = null; route(); };
  const nav: [string, string, string?][] = [["home", "Home"], ["how", "How it works"], ["trust", "Trust"], ["about", "About"], ["try", "Try it", "cta"]];
  const pg = h === "login" ? "login" : "home";

  return (
    <>
      <header className="top"><div className="wrap bar">
        <a className="brand" href="#home" aria-label="TradeGuard home"><svg width="30" height="30" viewBox="0 0 40 40" aria-hidden="true"><path d="M20 3 35 9v10c0 9-6.5 15.5-15 18C11.5 34.5 5 28 5 19V9z" fill="none" stroke="currentColor" strokeWidth="3.5" /><path d="m12 22 6 5 10-12" fill="none" stroke="currentColor" strokeWidth="3.6" strokeLinecap="round" strokeLinejoin="round" /></svg>TradeGuard</a>
        <nav id="nav" aria-label="Main">
          {nav.map(([p, t, c]) => <a key={p} href={"#" + p} data-p={p} className={c}>{t}</a>)}
          <a href="#login" data-p="login" id="loginLink" onClick={e => { if (session) { e.preventDefault(); signOut(); } }}>{session ? "Sign out" : "Sign in"}</a>
        </nav>
      </div></header>

      <main>
        <section className="page" id="p-home" hidden={pg !== "home" || h === "dashboard"}>
          <Reel />
          <After />
        </section>
        <Login session={session} setSession={setSession} onSignOut={signOut} hidden={pg !== "login"} />
        <section className="page" id="p-dashboard" hidden={h !== "dashboard"}><div className="wrap"><p className="eyebrow">Your workspace</p><h2 style={{ fontSize: "clamp(30px,4vw,48px)" }}>TradeGuard live dashboard</h2><p className="lead">Your original TradeGuard website stays here. Use the dashboard below to check trades, manage risk rules and review your journal.</p><div className="card" style={{ padding: 0, overflow: "hidden", marginTop: 28 }}><iframe id="accountDashboard" data-src="app.html" title="TradeGuard live dashboard" style={{ display: "block", width: "100%", height: 1100, border: 0, background: "#000" }} ></iframe></div><p className="cap" style={{ marginTop: 14 }}><a href="#home">← Back to the full website</a></p></div></section>
      </main>

      <footer><div className="wrap">TradeGuard is a student project by team BigBulls. Not financial advice. It does not recommend securities or place trades. All figures in the demo are sample data or NSE end-of-day files.</div></footer>
    </>
  );
}
