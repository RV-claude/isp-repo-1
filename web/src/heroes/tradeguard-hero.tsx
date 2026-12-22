import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { HeroShell, Line, d, type Stop } from "./HeroShell";
import "./tradeguard-hero.css";

const VIDEO = "https://d2ol7oe51mr4n9.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/e859f229-8ebd-43fb-a5a0-58006ba75327.mp4";
const GLOW = "https://d2ol7oe51mr4n9.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/e0e14572-12e1-4c08-b471-a21521844945.png";
const STOPS: Stop[] = [[0, "rgba(0,0,0,0)"], [0.35, "rgba(10,70,30,.35)"], [0.62, "rgba(89,205,95,.9)"], [0.72, "rgba(150,235,160,.95)"], [0.82, "rgba(89,205,95,.45)"], [1, "rgba(0,0,0,0)"]];
const m0 = { margin: 0 };

function Page() {
  return (
    <HeroShell
      videoSrc={VIDEO}
      glowSrc={GLOW}
      stops={STOPS}
      logo={<><svg width="28" height="28" viewBox="0 0 40 40" fill="none" stroke="#59cd5f" strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round"><path d="M20 3 35 9v10c0 9-6.5 15.5-15 18C11.5 34.5 5 28 5 19V9z" /><path d="m12 22 6 5 10-12" /></svg>TradeGuard</>}
      menu={["Home", "How it works", "Try it", "Trust", "About"]}
      cta="Try it"
      title={<><Line delay=".35s">Stops the <em>bad trade</em></Line><Line delay=".5s">before you place it.</Line></>}
      lede="A team of AI agents checks your planned F&O order against the exchange rules and your own risk limits, and explains the risk in rupees. It only warns. You make the final call."
      buttons={["Try it", "How it works"]}
      side={<>
        <b className="fade" style={d("1.5s")}>TradeGuard <span>⚙</span></b>
        <a className="fade" style={d("1.55s")} href="#">Search shares</a><a className="act fade" style={d("1.6s")} href="#">Agent check</a><a className="fade" style={d("1.65s")} href="#">Journal</a><a className="fade" style={d("1.7s")} href="#">Today's trades</a>
        <hr /><a className="fade" style={d("1.75s")} href="#">My rules</a><a className="fade" style={d("1.8s")} href="#">Weekly review</a><a className="fade" style={d("1.85s")} href="#">Settings</a>
        <div className="promo fade" style={d("1.9s")}><b style={{ display: "block", margin: 0 }}>Review Agent</b><p>A weekly look at your last five sessions.</p><a className="pill" href="#">Open</a></div>
      </>}
      user={<span className="u"><s />Sample trader <span style={{ color: "var(--mute)" }}>synthetic data</span></span>}
      stats={<>
        <div className="card rise" style={d("1.6s")}><small>Today's net P&amp;L (after charges)</small><div className="n">−₹7,623<span className="dn">76% of limit</span></div></div>
        <div className="card rise" style={d("1.7s")}><small>Trades today</small><div className="n">4 / 6<span className="up">2 left</span></div></div>
        <div className="card chart rise" style={d("1.8s")}><small>Loss today against your ₹10,000 daily limit</small>
          <svg viewBox="0 0 600 170" preserveAspectRatio="none"><defs><linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#f03b2a" stopOpacity=".45" /><stop offset="1" stopColor="#f03b2a" stopOpacity="0" /></linearGradient></defs>
            <path d="M0 150 C80 148 120 130 180 118 S300 100 360 80 S500 52 600 44 V170 H0Z" fill="url(#ar)" />
            <path d="M0 150 C80 148 120 130 180 118 S300 100 360 80 S500 52 600 44" fill="none" stroke="#f03b2a" strokeWidth="2.5" />
            <line x1="0" y1="22" x2="600" y2="22" stroke="#59cd5f" strokeWidth="1.5" strokeDasharray="6 6" /></svg></div>
      </>}
      calendar={
        <div className="card cal rise" style={d("1.9s")}><h4>BUY 50 RELIANCE @ ₹1,240</h4><small>Agent check · <span className="dn" style={m0}>Blocked</span></small>
          <div className="row">Market hours<b><span className="up" style={m0}>Open</span></b></div>
          <div className="row">Round-trip charges<b>≈ ₹65.89</b></div>
          <div className="row">Daily loss if stopped<b><span className="dn" style={m0}>₹10,789 &gt; ₹10,000</span></b></div>
          <div className="row">Cool-down<b><span className="dn" style={m0}>22 of 30 min</span></b></div>
          <div className="row">Largest size in your limits<b>37 shares</b></div></div>
      }
    />
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><Page /></StrictMode>);
