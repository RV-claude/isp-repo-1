import { useEffect, useRef } from "react";
import { Infographic } from "./Infographic";
import { AgentTeam } from "./AgentTeam";
import { CONFIG } from "./config";
import { boothTxt } from "./Reel";
import { LossChart } from "./LossChart";
import { Sandbox } from "./Sandbox";
import { loadScript } from "./loadScript";

const AREAS: [string, number][] = [["Market sessions", 22], ["Suggestions", 19], ["Edge cases", 18], ["Chain", 12], ["Risk and margin", 10], ["Price fill", 10], ["Cool-down", 8], ["Options", 8], ["Price band", 7], ["Search orders", 7], ["Scenarios", 7], ["Journal", 6], ["Daily loss", 5], ["Futures", 5], ["Position size", 4], ["Chain to order", 4], ["Charges", 3], ["Agent team", 3]];
const TEAM = ["Rahul Sadrani", "Vivek Ramchandani", "Ved Patel", "Shaurya Vasani"];
const bad = { color: "var(--bad)" };
const mt = (n: number) => ({ marginTop: n });

const Live = () => (
  <section className="sec" id="s-live"><div className="wrap">
    <div className="pn">
      <div className="pn-h"><span className="pn-live"><i></i>Agent check</span><span className="pn-t">BUY 50 RELIANCE @ ₹1,240 · MIS · NSE</span><span className="pn-s">Synthetic data</span></div>
      <div className="pn-b">
        <div className="pn-l">
          <div className="pn-k">Today's net P&amp;L, after charges</div>
          <div className="pn-n">−₹7,623</div>
          <div className="pn-sub">76% of your ₹10,000 daily loss limit</div>
          <LossChart />
        </div>
        <div className="pn-r">
          <div className="pn-v"><i></i>Blocked</div>
          <p className="pn-w">Breaks one of your own limits.</p>
          <div className="pn-rows">
            <div><span>Market hours</span><b className="ok">Open</b></div>
            <div><span>Daily loss if stopped</span><b className="bad">₹10,789</b></div>
            <div><span>Cool-down</span><b className="bad">22 of 30 min</b></div>
            <div><span>Round-trip charges</span><b>₹65.89</b></div>
            <div><span>Largest size in your limits</span><b>37 shares</b></div>
          </div>
          <div className="pn-a"><a className="btn pri" href="#try">Resize to 37</a><a className="btn" href="#try">Cancel</a><a className="pn-p" href="#try">Place anyway</a></div>
        </div>
      </div>
    </div>
    <p className="cap">Sample account and made-up trade from the prototype. Synthetic data, not financial advice.</p>
  </div></section>
);

const More = () => (
  <section className="sec" id="s-more"><div className="wrap">
    <div className="home-more">
      <p className="eyebrow">Why it matters</p><h2>The problem is big, and mostly invisible.</h2>
      <div className="grid g3" style={mt(18)}>
        <div className="card"><div className="kpi" style={bad}>87.7%</div><p>of individual F&amp;O traders lost money in FY26 (SEBI study).</p></div>
        <div className="card"><div className="kpi" style={bad}>₹91,685 cr</div><p>total net losses of individual F&amp;O traders in FY26.</p></div>
        <div className="card"><div className="kpi" style={bad}>₹1.17 lakh</div><p>average loss per loss-making trader, before costs are counted.</p></div>
      </div>
      <p className="cap" style={{ textAlign: "left" }}>Sources: SEBI FY26 F&amp;O study as reported by TaxGuru, Moneylife, Business Today and Morung Express. Links not re-checked since the website was built.</p>
      <h2 style={mt(72)}>What it does</h2>
      <div className="grid g3" style={mt(18)}>
        <div className="card"><h3>Checks every order</h3><p>Market hours, price band, margin, lot size, expiry and your own limits.</p></div>
        <div className="card"><h3>Explains in rupees</h3><p>Charges, break-even move and the loss if your stop is hit.</p></div>
        <div className="card"><h3>Watches behaviour</h3><p>Flags trading inside your cool-down after a loss.</p></div>
        <div className="card"><h3>Suggests a safe size</h3><p>The largest quantity within your limits and free margin.</p></div>
        <div className="card"><h3>Reviews the week</h3><p>A weekly Review Agent reads your last five sessions.</p></div>
        <div className="card"><h3>You stay in charge</h3><p>It only warns. No tips, no orders placed for you.</p></div>
      </div>
      <p className="eyebrow" style={mt(80)}>Business</p><h2>Pricing</h2>
      <div className="grid g3" style={mt(18)}>
        <div className="card"><h3>Who pays first</h3><p>Retail F&amp;O traders. Not brokers, not institutions.</p></div>
        <div className="card"><h3>₹299 a month pilot</h3><p>Monthly only, set up by hand. <span className="chip">Reservations not open yet</span></p></div>
        <div className="card"><h3>Two tests</h3><p>10 payers in 60 days, and 60% still paying at day 60.</p></div>
      </div>
    </div>
  </div></section>
);

const How = () => (
  <section className="sec" id="s-how"><div className="wrap">
    <p className="eyebrow">How it works, in detail</p>
    <h2>A second pair of eyes before you click buy.</h2>
    <p className="lead">The finance task: before a trader places a share, futures or options order, check it against two things, the exchange's rules and the trader's own limits (for example "never lose more than ₹10,000 in a day"), and say in plain rupees what could go wrong.</p>
    <div className="flow" aria-label="The steps of one check">
      <div className="node"><b>1 Trader</b>Plans a trade: stock, buy or sell, quantity, price, stop-loss.</div><div className="arrow" aria-hidden="true">→</div>
      <div className="node"><b>2 Rules engine</b>Plain code, not AI, works out every number and rule check.</div><div className="arrow" aria-hidden="true">→</div>
      <div className="node"><b>3 Agents</b>Cost, Risk and Behaviour agents explain their part in words.</div><div className="arrow" aria-hidden="true">→</div>
      <div className="node"><b>4 Supervisor</b>Combines the reports. It can only make a verdict stricter.</div><div className="arrow" aria-hidden="true">→</div>
      <div className="node human"><b>5 Trader decides</b>Cancel, resize or place anyway. The trader places the order in their own broker app.</div>
    </div>
    <div className="grid g2" style={mt(36)}>
      <div className="card"><h3>Where a human has to approve</h3><ul className="clean"><li>The trader writes their own risk rules. TradeGuard enforces none that they did not set.</li><li>A verdict only warns. Nothing is blocked.</li><li>The trader chooses cancel, resize or place anyway.</li><li>TradeGuard cannot place, change or cancel an order. Account access is read-only.</li></ul></div>
      <div className="card"><h3>In plain words</h3><ul className="clean"><li><b>F&amp;O:</b> futures and options, the riskiest products retail traders use.</li><li><b>Stop-loss:</b> a price at which you exit to cap the loss.</li><li><b>Margin:</b> the money the broker holds to allow the trade.</li><li><b>Revenge trade:</b> a bigger bet made soon after a loss.</li></ul></div>
    </div>
    <h3 style={mt(40)}>The agent team</h3>
    <AgentTeam />
    <p className="cap" style={{ textAlign: "left" }}><a href="infographic-agents.png" download="tradeguard-agent-team.png">Download this infographic as an image</a></p>
    <div className="grid g3" style={mt(14)}>
      <div className="card"><h3>Cost Analyst</h3><p>Brokerage, taxes, fees and break-even.</p></div>
      <div className="card"><h3>Risk Manager</h3><p>Stop-loss, daily loss, position size.</p></div>
      <div className="card"><h3>Behaviour Coach</h3><p>Revenge trading and cool-down.</p></div>
      <div className="card"><h3>News and Events</h3><p>Headlines from trusted outlets only, cross-checked, with a heads-up for events. No advice.</p></div>
      <div className="card"><h3>Supervisor</h3><p>Combines reports. Can only make a verdict stricter.</p></div>
      <div className="card"><h3>Review Agent</h3><p>Weekly review of the last five sessions.</p></div>
      <div className="card"><h3>Rules engine (code)</h3><p>Exchange and market rules and every number. Not an AI agent.</p></div>
    </div>
    <h3 style={mt(40)}>Tools and data it uses</h3>
    <div className="tw card" style={{ marginTop: 14, padding: "8px 12px" }}><table><tbody>
      <tr><th>Part</th><th>What it does</th><th>Tools and data</th></tr>
      <tr><td>Rules engine</td><td>Market hours, product type, price band, margin, expiry, F&amp;O ban, lot size</td><td>NSE official lists of listed shares and F&amp;O lot sizes; closing prices for 16 Dec 2026; the trader's own rules</td></tr>
      <tr><td>Cost Analyst</td><td>Brokerage, STT, exchange fees, stamp duty, GST, break-even move</td><td>Charge calculator at 2026 rates</td></tr>
      <tr><td>Risk Manager</td><td>Stop-loss, risk per trade, daily loss, position size, largest safe size</td><td>The trader's rules and today's account state</td></tr>
      <tr><td>Behaviour Coach</td><td>Revenge trading, trading inside the cool-down, overtrading</td><td>Today's trades and their timing</td></tr>
      <tr><td>News and Events</td><td>Headlines on the stock from trusted outlets only (business press, wire services, official bodies), with source and date; the same story from several outlets is shown once with the others listed. A heads-up for events such as results, a probe or a merger. Headlines that give advice are dropped. It never changes the verdict</td><td>The outlets' own news feeds (headlines only), read when you check a trade in the live check</td></tr>
      <tr><td>Supervisor and Review Agent</td><td>Final verdict and a weekly review</td><td>The reports above; the last five sessions</td></tr>
    </tbody></table></div>
    <p className="cap" style={{ textAlign: "left" }}>Option chains in the demo are simulated, and prices are end-of-day closes, not live.</p>
  </div></section>
);

const RUN: [string, string][] = [
  ["Input", "BUY 50 RELIANCE @ ₹1,240 · MIS (intraday) · NSE · no stop-loss\nSample trader: capital ₹5,00,000 · max risk ₹5,000 · max loss ₹10,000 a day · cool-down 30 minutes · already down ₹7,623 today"],
  ["Step 1 · Rules engine (code)", "Market hours: open, normal market 09:15 to 15:30.\nProduct type: intraday, squared off around 15:20 if not closed.\nPrice band: within the 10% band. Margin: needs about ₹12,400 of ₹5,00,000 free."],
  ["Step 2 · Cost Analyst", "Round trip about ₹65.89 (STT ₹15.50, exchange ₹3.81, stamp ₹1.86, GST ₹7.40, brokerage ₹37.20). The price must move ₹1.32 just to break even."],
  ["Step 3 · Risk Manager", "No stop-loss set, so a 5% move against you is assumed.\nDaily loss limit: you are down ₹7,623. If this stop is hit, the day's loss becomes ₹10,789, past your ₹10,000 limit."],
  ["Step 4 · Behaviour Coach", "Cool-down: your last trade lost ₹6,150 only 22 minutes ago. Your cool-down is 30 minutes."],
  ["Step 5 · Supervisor", "Action: resize to 37 shares. 3 checks flag this order. Within your own limits and free margin, the most you could trade is 37 shares, with a stop-loss."],
];

const Try = () => (
  <section className="sec" id="s-try"><div className="wrap">
    <p className="eyebrow">Try it</p>
    <h2>Check a trade on sample data.</h2>
    <div className="notice"><b>Synthetic data only.</b> Every price, balance and past trade here is made up for the demo. Do not enter real account details, passwords or personal information anywhere on this page.</div>
    <p className="cap" style={{ textAlign: "left", marginTop: 14 }}>The full prototype is on the screen above. This simplified checker runs the same idea in one panel. Running the live service? <a href="app.html">Open the live check</a>: real NSE contract data, rules and a journal you keep. Or see how it would sit <a href="broker/">inside a broker app</a>.</p>
    <Sandbox />
    <h2 style={{ marginTop: 64, fontSize: "clamp(26px,3.4vw,38px)" }}>A real run, step by step</h2>
    <p className="lead">Recorded from the full demo on synthetic data. Tuesday 15 December, 11:05 IST, NIFTY expiry day, rules offline mode.</p>
    <div className="run" style={mt(22)}>
      {RUN.map(([lab, txt]) => <div key={lab}><div className="lab">{lab}</div><pre>{txt}</pre></div>)}
      <div><div className="lab">Output</div><pre><b style={bad}>Blocked: breaks one of your own limits.</b> Buttons shown: Cancel order · Resize to 37 · Place anyway. The decision is yours.</pre></div>
    </div>
  </div></section>
);

const Trust = () => (
  <section className="sec" id="s-trust"><div className="wrap">
    <p className="eyebrow">Trust, in detail</p>
    <h2>What we tested, and what it still gets wrong.</h2>
    <p className="lead">Not financial advice. TradeGuard never recommends what to buy or sell, never predicts prices and never places orders.</p>
    <div className="grid g3" style={mt(28)}>
      <div className="card"><div className="kpi">158 / 158</div><h3 style={mt(10)}>test scenarios pass</h3><p>Driven through a real browser: market timings, every rule, options and futures, search, prices, option chain, journal and agent team.</p></div>
      <div className="card"><div className="kpi">3</div><h3 style={mt(10)}>bugs found and fixed</h3><p>A stale verdict on empty inputs, a wrong-side stop-loss that was accepted, and a reset that missed some controls.</p></div>
      <div className="card"><div className="kpi">Instant</div><h3 style={mt(10)}>checks as you type</h3><p>The rules run in your browser and update while you type. Cost: ₹0 for the rules engine. The cost of the AI-written explanations is not measured yet.</p></div>
    </div>
    <div className="grid g2" style={mt(18)}>
      <div className="card"><h3>How we tested</h3><p>158 scripted cases in a headless browser. The expected answers come from the demo's own written rules, so this proves the code does what we specified. It does not prove the rules match every broker or exchange detail.</p>
        <div className="bars" id="bars" aria-label="Test cases by area">
          {AREAS.map(([n, v]) => <div className="brow" key={n}><span>{n}</span><span className="t"><i style={{ width: v / 22 * 100 + "%" }}></i></span><b>{v}</b></div>)}
        </div></div>
      <div className="card"><h3>What it gets wrong</h3><ul className="clean"><li>Prices are NSE closing prices for 16 Dec 2026, not live.</li><li>Option prices and chains are simulated.</li><li>SENSEX levels are samples, and BSE-only companies are not included.</li><li>Charges use typical discount-broker rates, so your broker's may differ.</li><li>The AI agents were tested only in rule mode, so the AI-written wording was not tested.</li><li>Accuracy against real broker output has not been measured.</li></ul></div>
    </div>
    <div className="card" style={mt(18)}><h3>Controls and limits</h3>
      <ul className="clean"><li>Read-only account access. It cannot place, change or cancel an order.</li><li>All numbers come from code, never from the AI.</li><li>The Supervisor can make a verdict stricter, never looser. A coded guardrail enforces it.</li><li>A verdict warns. The trader always decides.</li><li>No stock tips, no price predictions, no buy or sell recommendations.</li><li>Sample data only in this demo. Do not enter real account details.</li></ul></div>
    <div className="notice"><b>Not financial advice.</b> TradeGuard is a student project. It does not give investment advice, recommend securities or place trades.</div>
  </div></section>
);

function About() {
  const qr = useRef<HTMLDivElement>(null);
  const url = CONFIG.SITE_URL || location.href;
  useEffect(() => {
    let dead = false;
    loadScript("https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js").then(() => {
      if (dead || !qr.current || qr.current.childElementCount) return;
      try { new window.QRCode(qr.current, { text: url, width: 176, height: 176, colorDark: "#070b0a", colorLight: "#ffffff" }); }
      catch { qr.current.textContent = "QR code library did not load."; }
    }, () => { if (qr.current) qr.current.textContent = "QR code library did not load."; });
    return () => { dead = true; };
  }, [url]);
  return (
    <section className="sec" id="s-about"><div className="wrap">
      <p className="eyebrow">About</p>
      <h2>Team BigBulls</h2>
      <p className="lead">Built for the Reimagining Finance with Agentic AI course, Ahmedabad University, December 2026.</p>
      <div className="grid g4" style={mt(28)} id="team">
        {TEAM.map(n => <div className="card tilt" key={n}><div className="av">{n.split(" ").map(w => w[0]).join("")}</div><h3>{n}</h3></div>)}
      </div>
      <div className="grid g2" style={{ marginTop: 24, alignItems: "start" }}>
        <div className="card links"><h3>Find us</h3>
          <ul className="clean" style={{ listStyle: "none", padding: 0 }}>
            <li>Booth: <span id="booth2">{boothTxt}</span></li>
            <li>Repo: <a id="repoL" href={CONFIG.REPO} rel="noopener">{CONFIG.REPO.replace("https://", "")}</a></li>
            <li>Slides: <a id="slidesL" href={CONFIG.SLIDES} rel="noopener">Wireframe presentation</a></li>
            <li>Contact: <span id="mail">{CONFIG.TEAM_EMAIL || "team email to be added"}</span></li>
          </ul></div>
        <div className="card"><h3>Scan for this site</h3><p>Point a phone camera at the code.</p><div id="qr" ref={qr} style={mt(14)} aria-label="QR code for this website"></div><p className="cap" style={{ textAlign: "left" }} id="qrNote">{CONFIG.SITE_URL ? url : "Set SITE_URL in the config so the code points to the public address."}</p></div>
      </div>
    </div></section>
  );
}

export const After = () => <div id="after"><Live /><More /><Infographic /><How /><Try /><Trust /><About /></div>;
