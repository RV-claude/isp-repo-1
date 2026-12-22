import { useEffect, useRef } from "react";

/* Loss chart: synthetic day from the prototype's sample trader. 09:15 to 11:05, a ₹6,150 loss at 10:43 takes the day to ₹7,623. */
const T0 = 9 * 60 + 15, T1 = 11 * 60 + 25, YMAX = 12000, LIMIT = 10000, NOW = 11 * 60 + 5;
const pts: [number, number][] = [[9 * 60 + 15, 0], [9 * 60 + 40, 260], [10 * 60, 820], [10 * 60 + 20, 1473], [10 * 60 + 43, 7623], [NOW, 7623]];
const WHAT = [NOW, 10789];
const fmt = (n: number) => "₹" + Math.round(n).toLocaleString("en-IN");
const hm = (t: number) => String(Math.floor(t / 60)).padStart(2, "0") + ":" + String(Math.round(t % 60)).padStart(2, "0");

function mono(P: [number, number][]) {
  const n = P.length, d: number[] = [], m: number[] = [], h: number[] = [];
  for (let i = 0; i < n - 1; i++) { h[i] = P[i + 1][0] - P[i][0]; d[i] = (P[i + 1][1] - P[i][1]) / h[i]; }
  m[0] = d[0]; m[n - 1] = d[n - 2];
  for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
  for (let i = 0; i < n - 1; i++) {
    if (d[i] === 0) { m[i] = m[i + 1] = 0; }
    else { const a = m[i] / d[i], b = m[i + 1] / d[i], s = a * a + b * b; if (s > 9) { const t = 3 / Math.sqrt(s); m[i] = t * a * d[i]; m[i + 1] = t * b * d[i]; } }
  }
  return { m, h };
}

export function LossChart() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current!;
    let timer = 0;
    function draw() {
      const W = el.clientWidth, H = el.clientHeight;
      if (!W) return;
      const L = 34, R = 14, Tp = 14, B = 24, iw = W - L - R, ih = H - Tp - B;
      const X = (t: number) => L + (t - T0) / (T1 - T0) * iw, Y = (v: number) => Tp + ih - (v / YMAX) * ih;
      const { m, h: hh } = mono(pts);
      let d = "M" + X(pts[0][0]) + " " + Y(pts[0][1]);
      for (let i = 0; i < pts.length - 1; i++) {
        const [x0, y0] = pts[i], [x1, y1] = pts[i + 1], k = hh[i] / 3;
        d += `C${X(x0 + k)} ${Y(y0 + m[i] * k)} ${X(x1 - k)} ${Y(y1 - m[i + 1] * k)} ${X(x1)} ${Y(y1)}`;
      }
      const last = pts[pts.length - 1], area = d + `L${X(last[0])} ${Y(0)}L${X(pts[0][0])} ${Y(0)}Z`;
      let g = "";
      [0, 10000].forEach(v => { g += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#ffffff" stroke-opacity="${v ? 0.05 : 0.09}"/><text class="ax" x="${L - 8}" y="${Y(v) + 4}" text-anchor="end">${v ? (v / 1000) + "k" : "0"}</text>`; });
      [9 * 60 + 15, 10 * 60, 10 * 60 + 45].forEach(t => g += `<text class="ax" x="${X(t)}" y="${H - 6}" text-anchor="${t === T0 ? "start" : "middle"}">${hm(t)}</text>`);
      const lx = X(NOW), ly = Y(last[1]), wy = Y(WHAT[1]);
      el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img"><defs>
 <linearGradient id="lcA" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f24949" stop-opacity=".16"/><stop offset="1" stop-color="#f24949" stop-opacity="0"/></linearGradient>
 <linearGradient id="lcS" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ff9a92" stop-opacity=".5"/><stop offset="1" stop-color="#ff5a50"/></linearGradient></defs>${g}
 <line x1="${L}" x2="${W - R}" y1="${Y(LIMIT)}" y2="${Y(LIMIT)}" stroke="#59cd5f" stroke-opacity=".55" stroke-dasharray="2 5" stroke-linecap="round"/>
 <text class="ax" x="${L + 2}" y="${Y(LIMIT) - 7}" text-anchor="start" style="fill:#7fdc86">Daily limit ₹10,000</text>
 <path d="${area}" fill="url(#lcA)"/>
 <path id="lcP" d="${d}" fill="none" stroke="url(#lcS)" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round"/>
 <line x1="${lx}" x2="${lx}" y1="${ly}" y2="${wy}" stroke="#ff5a50" stroke-opacity=".5" stroke-dasharray="2 4" stroke-linecap="round"/>
 <circle cx="${lx}" cy="${wy}" r="4.5" fill="#000" stroke="#ff5a50" stroke-width="1.6"/>
 <text class="ax" x="${lx - 10}" y="${wy + 4}" text-anchor="end" style="fill:#ff9a92">If stop hit ${fmt(WHAT[1])}</text>
 <circle class="pulse" cx="${lx}" cy="${ly}" r="4" fill="#ff5a50"/><circle cx="${lx}" cy="${ly}" r="4" fill="#ff5a50" stroke="#000" stroke-width="2"/>
 <line id="lcV" y1="${Tp}" y2="${Tp + ih}" stroke="#fff" stroke-opacity=".18" style="display:none"/><circle id="lcD" r="4" fill="#fff" stroke="#f24949" stroke-width="2" style="display:none"/></svg><div class="tip" id="lcT"></div>`;
      const path = el.querySelector<SVGPathElement>("#lcP")!, len = path.getTotalLength();
      if (!matchMedia("(prefers-reduced-motion:reduce)").matches && !el.dataset.done) {
        path.style.strokeDasharray = String(len); path.style.strokeDashoffset = String(len); path.getBoundingClientRect();
        path.style.transition = "stroke-dashoffset 1.6s cubic-bezier(.3,.6,.2,1) .5s"; path.style.strokeDashoffset = "0";
        timer = window.setTimeout(() => { path.style.strokeDasharray = ""; path.style.transition = ""; }, 2200);
      }
      el.dataset.done = "1";
      const V = el.querySelector<SVGLineElement>("#lcV")!, D = el.querySelector<SVGCircleElement>("#lcD")!, Tt = el.querySelector<HTMLDivElement>("#lcT")!;
      const at = (px: number) => { let lo = 0, hi = len; for (let i = 0; i < 24; i++) { const mid = (lo + hi) / 2; path.getPointAtLength(mid).x < px ? lo = mid : hi = mid; } return path.getPointAtLength(hi); };
      el.onpointermove = e => {
        const r = el.getBoundingClientRect(), px = Math.max(X(T0), Math.min(X(NOW), e.clientX - r.left)), p = at(px), t = T0 + (p.x - L) / iw * (T1 - T0), v = (Tp + ih - p.y) / ih * YMAX;
        V.setAttribute("x1", String(p.x)); V.setAttribute("x2", String(p.x)); V.style.display = ""; D.setAttribute("cx", String(p.x)); D.setAttribute("cy", String(p.y)); D.style.display = "";
        Tt.innerHTML = `<span>${hm(t)} IST</span><b>−${fmt(Math.max(0, v))}</b>`; Tt.style.left = Math.min(Math.max(p.x, 50), W - 50) + "px"; Tt.style.top = (p.y - 12) + "px"; Tt.style.opacity = "1";
      };
      el.onpointerleave = () => { V.style.display = D.style.display = "none"; Tt.style.opacity = "0"; };
    }
    let lw = 0;
    const ro = new ResizeObserver(() => { if (el.clientWidth && el.clientWidth !== lw) { lw = el.clientWidth; draw(); } });
    ro.observe(el);
    return () => { ro.disconnect(); clearTimeout(timer); el.onpointermove = el.onpointerleave = null; };
  }, []);
  return <div className="lc" id="lc" ref={ref} aria-label="Chart of today's loss rising to ₹7,623 against a ₹10,000 limit, with ₹10,789 shown if the stop is hit"></div>;
}
