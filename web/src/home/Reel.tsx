import { CONFIG } from "./config";

export const boothTxt = CONFIG.BOOTH ? "Booth " + CONFIG.BOOTH : "Booth number to be added";

/** The pinned 880vh stage. All inline styles are driven by useReel. */
export function Reel() {
  return (
    <div id="reel"><div id="rs">
      <div id="cam"><video id="film" src="film.mp4" poster="hero-poster.jpg" muted playsInline preload="auto"></video><img id="lastimg" src="tv-last.jpg" alt="" width={1280} height={720} /></div>
      <div id="scr"></div><div id="fin"></div>
      <a id="demoFull" href="demo.html">Open the demo full screen</a>
      <iframe id="demoFrame" data-src="demo.html" title="TradeGuard full demo"></iframe>
      <div id="cam2"><div className="tvglass"></div><img className="occ" src="tv-occ.png" alt="" width={300} height={90} /></div>
      <div id="hero"><div className="wrap">
        <div className="chero">
          <div className="orbit" id="stage" aria-label="An order, its Blocked verdict and the suggested smaller size, shown as three glass cards">
            <div className="oc o1"><small>Your order</small><b>BUY 50 RELIANCE</b><span>₹1,240 · MIS · NSE</span></div>
            <div className="oc o3"><small>Largest size in your limits</small><b>37 shares</b><span><i className="gd"></i>Within your limits</span></div>
            <div className="oc o2"><small>Agent check</small><b className="bl"><i></i>Blocked</b><span>3 of 5 checks flag this order</span><em></em></div>
          </div>
          <p className="eyebrow">Team BigBulls · <span id="booth">{boothTxt}</span></p>
          <h1>Stops the <em>bad trade</em><br />before you place it.</h1>
          <p className="pitch">TradeGuard is a team of AI agents that checks an Indian retail trader's planned share or F&amp;O order against the exchange rules and the trader's own risk limits, and explains the risk in rupees before the order is placed. It only warns. You make the final call.</p>
          <div className="cta-row"><a className="btn pri" href="#try">Try it</a><a className="btn" href="#how">How it works</a></div>
          <div className="meta"><span className="chip ok">No stock tips</span><span className="chip ok">No auto-trading</span><span className="chip ok">You make the final call</span></div>
        </div>
      </div></div>
      <div className="ch r" id="ch-how" data-a=".09" data-b=".27">
        <p className="eyebrow">How it works</p><h2>A second pair of eyes before you click buy.</h2>
        <ol className="steps">
          <li><span><b>You plan a trade</b>Share, side, quantity, price, stop-loss.</span></li>
          <li><span><b>Plain code does the sums</b>Rules, charges and every rupee figure. Not AI.</span></li>
          <li><span><b>Three agents explain</b>Cost, Risk and Behaviour, in words.</span></li>
          <li><span><b>A supervisor can only tighten</b>It may make a verdict stricter, never looser.</span></li>
          <li><span><b>You decide</b>Cancel, resize or place anyway, in your own broker app.</span></li>
        </ol>
        <a className="chl" href="#s-how" data-sec="s-how">Full details ↓</a>
      </div>
      <div className="ch l" id="ch-trust" data-a=".29" data-b=".46">
        <p className="eyebrow">Trust</p><h2>Tested, and honest about the limits.</h2>
        <div className="kp"><div><b>158/158</b><span>test scenarios pass</span></div><div><b>3</b><span>bugs found and fixed</span></div><div><b>₹0</b><span>to run the rules engine</span></div></div>
        <p className="lead" style={{ fontSize: 15, marginTop: 16 }}>Prices are NSE closing prices for 16 Dec 2026 and option chains are simulated. It never recommends what to buy or sell and cannot place an order.</p>
        <a className="chl" href="#s-trust" data-sec="s-trust">What we tested ↓</a>
      </div>
      <div className="ch r" id="ch-about" data-a=".48" data-b=".66">
        <p className="eyebrow">About</p><h2>Team BigBulls.</h2>
        <p className="lead" style={{ fontSize: 16, marginTop: 10 }}>Built for the Reimagining Finance with Agentic AI course, Ahmedabad University, December 2026.</p>
        <div className="tm"><div><i className="av2">RS</i>Rahul Sadrani</div><div><i className="av2">VR</i>Vivek Ramchandani</div><div><i className="av2">VP</i>Ved Patel</div><div><i className="av2">SV</i>Shaurya Vasani</div></div>
        <a className="chl" href="#s-about" data-sec="s-about">Find us ↓</a>
      </div>
      <div id="cue" aria-hidden="true"><span>Scroll</span><i></i></div>
      <p id="dcap">Synthetic data only · sample account · <a href="demo.html" target="_blank" rel="noopener">Open in a new tab</a> · <a href="#dashboard">Try it live with your own rules</a></p>
    </div></div>
  );
}
