import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { HeroShell, Line, d, type Stop } from "./HeroShell";
import "./zapline.css";

const VIDEO = "https://d2ol7oe51mr4n9.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/e859f229-8ebd-43fb-a5a0-58006ba75327.mp4";
const GLOW = "https://d2ol7oe51mr4n9.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/e0e14572-12e1-4c08-b471-a21521844945.png";
const STOPS: Stop[] = [[0, "rgba(0,0,0,0)"], [0.35, "rgba(70,10,140,.35)"], [0.62, "rgba(147,18,255,.9)"], [0.72, "rgba(220,120,255,.95)"], [0.82, "rgba(147,18,255,.45)"], [1, "rgba(0,0,0,0)"]];

function Page() {
  return (
    <HeroShell
      videoSrc={VIDEO}
      glowSrc={GLOW}
      stops={STOPS}
      logo={<><svg width="28" height="28" viewBox="0 0 24 24" fill="#9312ff"><path d="M13.5 2 4 14h6l-1.5 8L20 9.5h-6.5z" /></svg>Zapline</>}
      menu={["Home", "Features", "Zapline Advantage", "Referral", "FAQ"]}
      cta="Get Started"
      title={<><Line delay=".35s"><em>Zapline</em> Trade Smarter,</Line><Line delay=".5s">Faster, Safer.</Line></>}
      lede="The first fully integrated on-chain trading experience. No dashboards, no delays — Zapline empowers you to trade directly from your favorite DeFi apps and terminals."
      buttons={["Get Started", "Learn More"]}
      side={<>
        <b className="fade" style={d("1.5s")}>Zapline <span>⚙</span></b>
        <a className="fade" style={d("1.55s")} href="#">Search</a><a className="act fade" style={d("1.6s")} href="#">Dashboard</a><a className="fade" style={d("1.65s")} href="#">Snipes</a><a className="fade" style={d("1.7s")} href="#">Disconnect</a>
        <hr /><a className="fade" style={d("1.75s")} href="#">Wallets</a><a className="fade" style={d("1.8s")} href="#">Referral</a><a className="fade" style={d("1.85s")} href="#">Settings</a>
        <div className="promo fade" style={d("1.9s")}><b style={{ display: "block", margin: 0 }}>Zapline Pro</b><p>Faster routes and priority execution.</p><a className="pill" href="#">Upgrade</a></div>
      </>}
      user={<span className="u"><s />Alex T. <span style={{ color: "var(--mute)" }}>0x3f4…9c7e</span></span>}
      stats={<>
        <div className="card rise" style={d("1.6s")}><small>Revenue generated (since inception)</small><div className="n">214,402<span className="up">+12.5%</span></div></div>
        <div className="card rise" style={d("1.7s")}><small>Active wallets/users</small><div className="n">6412<span className="dn">−3.1%</span></div></div>
        <div className="card chart rise" style={d("1.8s")}><small>Daily dynamics of sales</small>
          <svg viewBox="0 0 600 170" preserveAspectRatio="none"><defs><linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#9312ff" stopOpacity=".55" /><stop offset="1" stopColor="#9312ff" stopOpacity="0" /></linearGradient></defs>
            <path d="M0 130 C50 120 80 90 130 100 S210 140 260 95 S350 30 400 60 S490 110 540 50 L600 35 V170 H0Z" fill="url(#ar)" />
            <path d="M0 130 C50 120 80 90 130 100 S210 140 260 95 S350 30 400 60 S490 110 540 50 L600 35" fill="none" stroke="#b25cff" strokeWidth="2.5" /></svg></div>
      </>}
      calendar={
        <div className="card cal rise" style={d("1.9s")}><h4>January 2024</h4><small>Start date–Now (monthly)</small>
          <div className="row">Total snipes<b>1,284 <span className="up">+8.4%</span></b></div>
          <div className="row">Avg. execution<b>0.42s</b></div>
          <div className="row">Win rate<b>68.2% <span className="up">+2.1%</span></b></div>
          <div className="row">Connected apps<b>Charting · Terminals</b></div></div>
      }
    />
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><Page /></StrictMode>);
