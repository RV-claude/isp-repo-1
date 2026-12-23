/** The agent team, as an infographic. Facts: docs/agent-team.md. The PNG on the page is a screenshot of this component. */
const SPECIALISTS: [string, string, string][] = [
  ["Market Rules", "exchange_checks", "Market hours, product type, lot size, price band, F&O ban, margin, expiry day."],
  ["Cost Analyst", "charges", "Round-trip charges, break-even move, and charges compared with the risk taken."],
  ["Risk Manager", "risk_checks", "Money at risk, stop-loss, the day's worst case, position size and the largest size your rules allow."],
  ["Behaviour Coach", "behaviour_checks", "Revenge trading, trading inside your cool-down, and overtrading."],
  ["News and Events", "trusted_news", "Headlines from trusted outlets only, cross-checked across outlets, with a heads-up for results, probes or mergers. Never advice."],
];
const GUARDRAIL = [
  "Verdicts only get stricter, never looser",
  "A resize never exceeds your own limit",
  "Advice, targets and predictions are replaced by plain text",
  "Rupee amounts the calculators did not produce are replaced",
];

export const AgentTeam = () => (
  <figure className="at" id="agentTeam" aria-label="Infographic: the agent team">
    <p className="at-eb">TradeGuard · the agent team</p>
    <h3 className="at-h">Five specialists report. A supervisor sets <em>how strict</em>. <em>You</em> decide.</h3>
    <p className="at-sub">Every number comes from a calculator in plain code. The agents only explain it in words.</p>
    <p className="at-lab">Five specialists, reporting in parallel</p>
    <div className="at-row">
      {SPECIALISTS.map(([n, tool, t]) => <div className="at-c" key={n}><b>{n}</b><span className="at-t">{tool}</span><p>{t}</p></div>)}
    </div>
    <p className="at-flow"><span aria-hidden="true">↓</span> All five reports go to the Supervisor <i>· then the verdict goes to you</i></p>
    <div className="at-mid">
      <div className="at-sup"><b>Supervisor</b><p>Reads the five reports and picks one verdict and one action, with the reason in rupees. It can only make things stricter.</p>
        <div className="at-v"><span className="k">Clear</span><span className="w">Warning</span><span className="b">Blocked</span><span>→ Cancel · Resize · OK</span></div></div>
      <div className="at-you"><b>You decide</b><p>A verdict only warns. You place the order yourself in your own broker app. TradeGuard places nothing.</p></div>
      <div className="at-rev"><b>Review Agent</b><p>Once a week: reads your last five sessions and names the biggest pattern and what it cost.</p></div>
    </div>
    <div className="at-g"><p className="at-lab">The guardrail checks every word an agent says before you see it</p><ul>{GUARDRAIL.map(g => <li key={g}>{g}</li>)}</ul></div>
  </figure>
);
