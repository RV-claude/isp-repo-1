import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";
import { VideoLoop } from "./VideoLoop";

const W = 1672;
const H = 941;

/** CSS custom property --d (animation delay) as a style object. */
export const d = (delay: string, extra: CSSProperties = {}) => ({ "--d": delay, ...extra }) as CSSProperties;

export type Stop = [number, string];
const isMobile = () => innerWidth < 900 || innerHeight > innerWidth;
const reduced = () => matchMedia("(prefers-reduced-motion:reduce)").matches;

function paint(cv: HTMLCanvasElement, stops: Stop[], mob: boolean, s: number, ox: number, oy: number) {
  const cx = cv.getContext("2d")!;
  const vw = innerWidth;
  const vh = innerHeight;
  cx.fillStyle = "#000";
  cx.fillRect(0, 0, vw, vh);
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const n = Math.round((vw * vh) / 4500);
  for (let i = 0; i < n; i++) {
    const x = rnd() * vw, y = rnd() * vh, r = rnd() * 1.1 + 0.2;
    cx.globalAlpha = 0.25 + rnd() * 0.7;
    cx.fillStyle = "#fff";
    cx.beginPath();
    cx.arc(x, y, r, 0, 7);
    cx.fill();
  }
  cx.globalAlpha = 1;
  // fallback rim: a big circle whose top arc shows
  const cxm = mob ? vw / 2 : ox + (W * s) / 2;
  const R = mob ? vw * 1.15 : W * s * 0.62;
  const top = mob ? vh * 0.06 : oy + 130 * s;
  const cy = top + R;
  const g = cx.createRadialGradient(cxm, cy, R * 0.93, cxm, cy, R * 1.12);
  stops.forEach(([o, c]) => g.addColorStop(o, c));
  cx.save();
  cx.beginPath();
  cx.rect(0, 0, vw, vh);
  cx.clip();
  cx.fillStyle = "#000";
  cx.beginPath();
  cx.arc(cxm, cy, R * 0.97, 0, 7);
  cx.fill();
  cx.fillStyle = g;
  cx.beginPath();
  cx.arc(cxm, cy, R * 1.12, 0, 7);
  cx.arc(cxm, cy, R * 0.93, 0, 7, true);
  cx.fill();
  cx.restore();
}

interface Props {
  videoSrc: string;
  glowSrc: string;
  stops: Stop[];
  logo: ReactNode;
  menu: string[];
  cta: string;
  title: ReactNode;
  lede: string;
  buttons: [string, string];
  side: ReactNode;
  user: ReactNode;
  stats: ReactNode;
  calendar: ReactNode;
}

export function HeroShell(p: Props) {
  const stage = useRef<HTMLDivElement>(null);
  const sky = useRef<HTMLCanvasElement>(null);
  const [open, setOpen] = useState(false);
  const [glow, setGlow] = useState(true);
  // decided once at load, like the original page
  const [video] = useState(() => !reduced() && !isMobile());

  useEffect(() => {
    const layout = () => {
      const vw = innerWidth, vh = innerHeight, mob = isMobile();
      document.body.classList.toggle("m", mob);
      const cv = sky.current!;
      const dpr = Math.min(devicePixelRatio || 1, 2);
      cv.width = vw * dpr;
      cv.height = vh * dpr;
      cv.getContext("2d")!.setTransform(dpr, 0, 0, dpr, 0, 0);
      let s = 1, ox = 0, oy = 0;
      if (!mob) {
        s = Math.min(vw / W, vh / H);
        ox = (vw - W * s) / 2;
        oy = (vh - H * s) / 2;
        stage.current!.style.transform = `translate(${ox}px,${oy}px) scale(${s})`;
      }
      paint(cv, p.stops, mob, s, ox, oy);
    };
    layout();
    addEventListener("resize", layout);
    return () => {
      removeEventListener("resize", layout);
      document.body.classList.remove("m");
    };
  }, [p.stops]);

  return (
    <>
      <canvas id="sky" ref={sky} />
      <div id="stage" ref={stage}>
        {video && <VideoLoop src={p.videoSrc} />}
        <div className="nav fade" style={d(".1s")}>
          <a className="logo" href="#">{p.logo}</a>
          <nav className={"menu" + (open ? " open" : "")} id="menu">
            {p.menu.map((m, i) => <a key={m} className={i === 0 ? "act" : undefined} href="#">{m}</a>)}
          </nav>
          <a className="pill" href="#">{p.cta}</a>
          <button id="menuBtn" type="button" aria-label="Menu" onClick={() => setOpen((o) => !o)}>Menu</button>
        </div>
        <div className="hero">
          <h1>{p.title}</h1>
          <p className="lede rise" style={d(".75s")}>{p.lede}</p>
          <div className="btns rise" style={d(".9s")}>
            <a className="pill" href="#">{p.buttons[0]}</a>
            <a className="pill dark" href="#">{p.buttons[1]}</a>
          </div>
        </div>
        {glow && <img className="dglow" src={p.glowSrc} alt="" onError={() => setGlow(false)} />}
        <div className="dash rise" style={d("1.05s")}>
          <aside className="side">{p.side}</aside>
          <div className="main">
            <div className="top fade" style={d("1.5s")}><i /><i /><i />{p.user}</div>
            <div className="cols">
              <div className="stats">{p.stats}</div>
              {p.calendar}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}

/** Headline line that wipes in. */
export const Line = ({ delay, children }: { delay: string; children: ReactNode }) => (
  <span className="ln wipe" style={d(delay)}><span>{children}</span></span>
);
