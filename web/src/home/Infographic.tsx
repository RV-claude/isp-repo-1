/** One check, start to finish. Sample trade only (made-up numbers, same as the demo). */
const AGENTS: [string, string][] = [
  ["Cost Analyst", "Round trip ₹65.89. The price must move ₹1.32 to break even."],
  ["Risk Manager", "No stop-loss. If hit, the day's loss passes your ₹10,000 limit."],
  ["Behaviour Coach", "Last trade lost 22 min ago. Your cool-down is 30 min."],
];

export const Infographic = () => (
  <section className="sec" id="s-info"><div className="wrap">
    <p className="eyebrow">One check, start to finish</p>
    <h2>Code counts. AI explains. You decide.</h2>
    <p className="lead">Follow one made-up trade through TradeGuard, from the moment you plan it to the moment you choose.</p>
    <figure className="ig" aria-label="Infographic: a planned trade goes through the rules engine, three agents and a supervisor, and the trader decides">
      <div className="ig-row">
        <div className="ig-col">
          <span className="ig-step">1 · You plan</span>
          <div className="ig-card"><b>BUY 50 RELIANCE</b><span>@ ₹1,240 · intraday · NSE</span><span>No stop-loss set</span></div>
        </div>
        <i className="ig-arrow" aria-hidden="true">→</i>
        <div className="ig-col">
          <span className="ig-step code">2 · Plain code, not AI</span>
          <div className="ig-card code">
            <b>Rules engine</b>
            <dl><div><dt>Exposure</dt><dd>₹62,000</dd></div><div><dt>Money at risk</dt><dd>₹3,100</dd></div><div><dt>Margin needed</dt><dd>₹12,400</dd></div><div><dt>Charges</dt><dd>₹65.89</dd></div></dl>
          </div>
        </div>
        <i className="ig-arrow" aria-hidden="true">→</i>
        <div className="ig-col wide">
          <span className="ig-step">3 · Agents explain</span>
          <div className="ig-agents">{AGENTS.map(([n, t]) => <div className="ig-card small" key={n}><b>{n}</b><span>{t}</span></div>)}</div>
        </div>
      </div>
      <i className="ig-down" aria-hidden="true">↓</i>
      <div className="ig-row end">
        <div className="ig-col">
          <span className="ig-step">4 · Supervisor</span>
          <div className="ig-card"><b>Combines the reports</b><span>It can only make a verdict stricter, never looser.</span></div>
        </div>
        <i className="ig-arrow" aria-hidden="true">→</i>
        <div className="ig-col">
          <span className="ig-step warn">The verdict</span>
          <div className="ig-card warn"><b>Resize to 37 shares</b><span>3 checks flag this order. 37 is the most your own rules allow, with a stop-loss.</span></div>
        </div>
        <i className="ig-arrow" aria-hidden="true">→</i>
        <div className="ig-col wide">
          <span className="ig-step human">5 · You decide</span>
          <div className="ig-choices"><span>Cancel</span><span>Resize</span><span>Place anyway</span></div>
          <small>You place the order in your own broker app. A verdict only warns, it never blocks.</small>
        </div>
      </div>
      <ul className="ig-never" aria-label="What TradeGuard never does">
        <li>Never tells you what to buy or sell</li><li>Never places, changes or cancels an order</li><li>Never lets AI do the maths</li><li>Sample trade, made-up data</li>
      </ul>
    </figure>
    <p className="cap" style={{ textAlign: "left" }}><a href="infographic.png" download="tradeguard-infographic.png">Download this infographic as an image</a></p>
  </div></section>
);
