import { QR, QR_URL } from "./qr";

/** The expo poster, A1 portrait (594 x 841 mm). A0 to A3 share this shape, so the PDF scales to any of them.
 *  Facts come from the website and docs/agent-team.md. The trade is made up. ?theme=light for a lighter print. */
const AGENTS: [string, string, string][] = [
  ["Market Rules", "exchange_checks", "Hours, product, lot size, price band, F&O ban, margin, expiry day"],
  ["Cost Analyst", "charges", "Round-trip charges and the break-even move"],
  ["Risk Manager", "risk_checks", "Money at risk, stop-loss, the day's worst case, largest size your rules allow"],
  ["Behaviour Coach", "behaviour_checks", "Revenge trading, cool-down, overtrading"],
  ["News and Events", "trusted_news", "Headlines from trusted outlets only, with a heads-up for events. Never advice"],
];
const STEPS: [string, string][] = [
  ["You plan a trade", "Share or F&O, side, quantity, price, stop-loss"],
  ["Five agents check it", "In parallel. Plain code does every sum"],
  ["A supervisor sets the verdict", "Clear, Warning or Blocked, and one action"],
  ["You decide", "Cancel, resize or place it yourself, in your own broker app"],
];
const TEAM = ["Rahul Sadrani", "Vivek Ramchandani", "Ved Patel", "Shaurya Vasani"];

const Shield = () => (
  <svg viewBox="0 0 40 40" aria-hidden="true"><path d="M20 3 35 9v10c0 9-6.5 15.5-15 18C11.5 34.5 5 28 5 19V9z" fill="none" stroke="currentColor" strokeWidth="3.5" /><path d="m13 20 5 5 9-10" fill="none" stroke="currentColor" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" /></svg>
);

export function Poster() {
  const light = new URLSearchParams(location.search).get("theme") === "light";
  return (
    <div className={"sheet" + (light ? " light" : "")}>
      <div className="poster">
        <header className="p-top">
          <div className="p-brand"><Shield /><b>TradeGuard</b></div>
          <div className="p-course"><b>Team BigBulls</b><br />Reimagining Finance with Agentic AI<br />Ahmedabad University · ISP December 2026</div>
        </header>

        <section className="p-hero">
          <h1>Stops the <em>bad trade</em> before you place it.</h1>
          <p className="p-lead">TradeGuard is a team of AI agents that checks an Indian retail trader's planned share or F&amp;O order against the exchange rules and the trader's own risk limits, and explains the risk in rupees before the order is placed.</p>
          <div className="p-chips"><span>No stock tips</span><span>No auto-trading</span><span>You make the final call</span></div>
        </section>

        <section className="p-why">
          <div className="p-kpi"><b>87.7%</b><span>of individual F&amp;O traders lost money in FY26</span></div>
          <div className="p-kpi"><b>₹91,685 crore</b><span>lost by them in total that year</span></div>
          <p className="p-src">Source: SEBI study of FY26, as reported by Business Today and Moneylife.</p>
        </section>

        <section className="p-sec">
          <h2>A second pair of eyes before you click buy</h2>
          <ol className="p-steps">
            {STEPS.map(([t, s], i) => <li key={t}><i>{i + 1}</i><b>{t}</b><span>{s}</span></li>)}
          </ol>
        </section>

        <section className="p-sec">
          <h2>Five specialists report. A supervisor sets how strict. You decide.</h2>
          <div className="p-agents">
            {AGENTS.map(([n, tool, t]) => <div key={n}><b>{n}</b><code>{tool}</code><p>{t}</p></div>)}
          </div>
        </section>

        <section className="p-sec p-ex">
          <h2>What it looks like</h2>
          <div className="p-exgrid">
            <div className="p-order">
              <small>Planned trade (made up)</small>
              <b>BUY 50 RELIANCE</b>
              <span>₹1,240 · MIS · NSE · no stop-loss</span>
              <div className="p-verdict"><i />Blocked <em>3 of 5 checks flag this order</em></div>
              <div className="p-size"><small>Largest size within your limits</small><b>37 shares</b></div>
            </div>
            <ul className="p-checks">
              <li><b>Risk Manager</b>You are down ₹7,623 today. If this stop is hit, the day's loss becomes ₹10,789, past your ₹10,000 limit.</li>
              <li><b>Behaviour Coach</b>Your last trade lost ₹6,150 only 22 minutes ago. Your cool-down is 30 minutes.</li>
              <li><b>Supervisor</b>Resize to 37 shares and set a stop-loss. The final decision is yours.</li>
            </ul>
          </div>
        </section>

        <footer className="p-foot">
          <div className="p-qr">
            <svg viewBox={`-2 -2 ${QR.size + 4} ${QR.size + 4}`} shapeRendering="crispEdges" role="img" aria-label="QR code for the TradeGuard website">
              <rect x="-2" y="-2" width={QR.size + 4} height={QR.size + 4} fill="#fff" /><path d={QR.d} fill="#000" />
            </svg>
          </div>
          <div className="p-cta">
            <p className="p-eb">Try it live</p>
            <b className="p-url">{QR_URL}</b>
            <p>Scan to check a trade against your own rules. The demo uses made-up trades only.</p>
            <div className="p-team">{TEAM.map((n) => <span key={n}>{n}</span>)}</div>
          </div>
          <p className="p-fine">The AI explains, the code decides, the trader decides. A verdict only warns; it never blocks. TradeGuard never recommends what to buy or sell and never places an order; account access is read-only. Not investment advice. Demo figures are sample data or NSE end-of-day files.</p>
        </footer>
      </div>
    </div>
  );
}
