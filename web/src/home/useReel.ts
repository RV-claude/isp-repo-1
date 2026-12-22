import { useEffect, type MutableRefObject } from "react";

export interface ReelCtl { go(k: string, smooth?: boolean): void }

const $ = <T extends HTMLElement = HTMLElement>(i: string) => document.getElementById(i) as T;

/** One camera move driven by scroll: walk in (video scrubbed), settle on the boardroom TV, push in until the demo fills the screen. */
export function useReel(ctl: MutableRefObject<ReelCtl | null>) {
  useEffect(() => {
    const reel = $("reel"), rs = $("rs"), film = $<HTMLVideoElement>("film"), cam = $("cam"), cam2 = $("cam2"), f = $<HTMLIFrameElement>("demoFrame"), hero = $("hero"), scr = $("scr"), fin = $("fin"), cue = $("cue"), dcap = $("dcap"), last = $("lastimg");
    const hdr = document.querySelector<HTMLElement>("header.top")!, glass = cam2.querySelector<HTMLElement>(".tvglass")!, occ = cam2.querySelector<HTMLElement>(".occ")!;
    const W = 1280, H = 720, Q: [number, number][] = [[526, 244], [769, 244], [769, 370], [526, 370]], P_VID = .7, P_ZOOM = .7, P_END = .95;
    const SEC: Record<string, number> = { home: 0, how: .18, trust: .375, about: .57, try: .95 };
    const CH = [...document.querySelectorAll<HTMLElement>(".ch")].map(e => ({ e, a: +e.dataset.a!, b: +e.dataset.b! }));
    const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v)), sm = (t: number) => { t = clamp(t); return t * t * (3 - 2 * t); }, eio = (t: number) => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    let curSec = "", fx = false, tgt = 0, cur = 0, raf = 0, lastT = -1, pt = 0, read = 0;
    const off: (() => void)[] = [];
    const on = <K extends keyof WindowEventMap>(k: K, fn: (e: WindowEventMap[K]) => void, o?: AddEventListenerOptions) => { addEventListener(k, fn, o); off.push(() => removeEventListener(k, fn)); };

    function mat(w: number, h: number, d: number[][]) {
      const s = [[0, 0], [w, 0], [w, h], [0, h]], A: number[][] = [], b: number[] = [];
      for (let i = 0; i < 4; i++) { const [x, y] = s[i], [u, v] = d[i]; A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u); A.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v); }
      for (let i = 0; i < 8; i++) {
        let m = i; for (let r = i + 1; r < 8; r++) if (Math.abs(A[r][i]) > Math.abs(A[m][i])) m = r;
        [A[i], A[m]] = [A[m], A[i]]; [b[i], b[m]] = [b[m], b[i]];
        for (let r = 0; r < 8; r++) { if (r === i) continue; const k = A[r][i] / A[i][i]; for (let c = i; c < 8; c++) A[r][c] -= k * A[i][c]; b[r] -= k * b[i]; }
      }
      const q = b.map((v, i) => v / A[i][i]);
      return `matrix3d(${q[0]},${q[3]},0,${q[6]},${q[1]},${q[4]},0,${q[7]},0,0,1,0,${q[2]},${q[5]},0,1)`;
    }
    let vidBad = false;
    const narrow = () => innerWidth < 700, mode = () => !vidBad && !matchMedia("(prefers-reduced-motion:reduce)").matches && innerHeight >= 520;
    /* if the film cannot be scrubbed on this device, fall back to the still hero */
    let vidOk = film.readyState >= 2;
    const onLoaded = () => { vidOk = true; schedule(true); };
    film.addEventListener("loadeddata", onLoaded); off.push(() => film.removeEventListener("loadeddata", onLoaded));
    const bad = window.setTimeout(() => { if (!vidOk) { vidBad = true; setMode(); } }, 8000); off.push(() => clearTimeout(bad));

    function setMode() {
      fx = mode(); document.body.classList.toggle("nofx", !fx);
      /* phones: the header is taller, so the pinned stage starts below it; desktop keeps its fixed 68px */
      if (narrow()) document.documentElement.style.setProperty("--hh", hdr.offsetHeight + "px"); else document.documentElement.style.removeProperty("--hh");
      const da = dcap.querySelector<HTMLAnchorElement>("a")!; da.textContent = narrow() ? "Open the full demo" : "Open in a new tab"; da.target = narrow() ? "_self" : "_blank";
      cue.firstElementChild!.textContent = matchMedia("(hover:none)").matches ? "Swipe up" : "Scroll";
      if (!fx) { [cam, cam2, hero, f, scr, fin, cue, dcap, ...CH.map(c => c.e)].forEach(e => e.style.cssText = ""); f.style.width = f.style.height = ""; lastT = -1; } else schedule(true);
      measure();
    }
    const span = () => Math.max(1, reel.offsetHeight - read - rs.offsetHeight); // the camera move; the extra scroll after it is for reading the demo
    const idoc = () => { try { return f.contentDocument && f.contentDocument.documentElement; } catch { return null; } };
    /* The demo has no scrollbar of its own: whatever does not fit in the frame becomes extra page scroll, which scrolls the demo. */
    function measure() {
      const d = idoc(); let r = 0;
      if (d) { d.style.overflow = fx ? "hidden" : ""; if (fx) r = Math.min(8000, Math.max(0, Math.ceil(d.scrollHeight - (parseFloat(f.style.height) || f.offsetHeight)))); }
      if (Math.abs(r - read) > 2) { read = r; reel.style.height = r && fx ? `calc(880vh + ${r}px)` : ""; schedule(true); }
    }
    let ro: ResizeObserver | null = null;
    const onFrame = () => { measure(); try { ro?.disconnect(); ro = new ResizeObserver(measure); ro.observe(f.contentDocument!.body); } catch { /* cross-origin or no body */ } };
    f.addEventListener("load", onFrame); off.push(() => { f.removeEventListener("load", onFrame); ro?.disconnect(); });
    const prog = () => clamp(-reel.getBoundingClientRect().top / span());

    function draw(p: number) {
      const vw = innerWidth, sh = rs.clientHeight, sc = Math.max(vw / W, sh / H), ox = (vw - W * sc) / 2, oy = (sh - H * sc) / 2;
      const Rw = Math.min(1120, vw - 32), Rh = sh - (vw < 700 ? 68 : 46), Rl = (vw - Rw) / 2, Rt = 10;
      if (f.style.width !== Rw + "px" || f.style.height !== Rh + "px") { f.style.width = Rw + "px"; f.style.height = Rh + "px"; } // height too: it is invalid (and dropped) while Home is hidden
      /* video time: slow and cinematic, scrubbed by scroll */
      const vp = clamp(p / P_VID), dur = (film.duration || 3.93) - .03, t = dur * vp;
      if (Math.abs(t - lastT) > .004) { film.currentTime = t; lastT = t; }
      last.style.opacity = String(sm((p - P_VID + .05) / .05));
      hero.style.opacity = String(1 - sm(p / .05)); hero.style.transform = `translateY(${-60 * sm(p / .06)}px) scale(${1 - .04 * sm(p / .06)})`;
      scr.style.opacity = String(1 - sm(p / .07)); cue.style.opacity = String(1 - sm(p / .02));
      /* push in to the screen, then the page grows out of it */
      const u = clamp((p - P_ZOOM) / (P_END - P_ZOOM)), fi = sm((p - P_VID) / .04);
      const q0 = Q.map(([x, y]) => [ox + x * sc, oy + y * sc]), qc = [(q0[0][0] + q0[1][0]) / 2, (q0[0][1] + q0[2][1]) / 2], rc = [Rl + Rw / 2, Rt + Rh / 2];
      const zEnd = Rw / ((Q[1][0] - Q[0][0]) * sc), e = u * .45 + eio(u) * .55, z = Math.pow(zEnd, e), m = sm((u - .52) / .48);
      const cp = [qc[0] + (rc[0] - qc[0]) * e, qc[1] + (rc[1] - qc[1]) * e];
      cam.style.transform = cam2.style.transform = `translate(${cp[0] + z * (ox - qc[0])}px,${cp[1] + z * (oy - qc[1])}px) scale(${z * sc})`;
      fin.style.opacity = String(.96 * sm((u - .2) / .55));
      f.style.opacity = String(fi);
      if (fi > 0) {
        if (m >= .999) f.style.transform = `translate(${Rl}px,${Rt}px)`;
        else {
          const rect = [[Rl, Rt], [Rl + Rw, Rt], [Rl + Rw, Rt + Rh], [Rl, Rt + Rh]];
          f.style.transform = mat(Rw, Rh, q0.map(([x, y], i) => { const X = cp[0] + z * (x - qc[0]), Y = cp[1] + z * (y - qc[1]); return [X + (rect[i][0] - X) * m, Y + (rect[i][1] - Y) * m]; }));
        }
        f.style.filter = m >= .999 ? "none" : `brightness(${.72 + .28 * m}) contrast(${1.06 - .06 * m}) saturate(${1.15 - .15 * m})`;
        f.style.borderRadius = (14 * m) + "px";
      }
      glass.style.opacity = occ.style.opacity = String(fi * (1 - m));
      if (read) { const d = idoc(); if (d) d.scrollTop = clamp((-reel.getBoundingClientRect().top - span()) / read) * read; }
      f.style.pointerEvents = u >= .999 && !narrow() ? "auto" : "none";
      dcap.style.opacity = String(sm((u - .92) / .08));
      for (const c of CH) {
        const i = sm((p - c.a) / .03), o = 1 - sm((p - c.b + .03) / .03), v = i * o;
        c.e.style.opacity = String(v); c.e.style.visibility = v < .01 ? "hidden" : "visible"; c.e.style.pointerEvents = v > .6 ? "auto" : "none";
        c.e.style.transform = `translateY(calc(-50% + ${(1 - i) * 34 - (1 - o) * 34}px))`;
      }
      const cur_ = p < .08 ? "home" : p < .28 ? "how" : p < .47 ? "trust" : p < .69 ? "about" : "try";
      if (cur_ !== curSec && !(document.getElementById("p-login") as HTMLElement).offsetParent) {
        curSec = cur_;
        document.querySelectorAll<HTMLElement>("#nav a").forEach(a => { if (a.dataset.p === cur_) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
      }
    }
    function tick(now: number) {
      raf = 0; if (!fx) return;
      const dt = Math.min(.05, (now - pt) / 1000 || .016); pt = now;
      const d = tgt - cur; cur = Math.abs(d) < .0002 ? tgt : cur + d * (1 - Math.exp(-dt / .11)); draw(cur);
      if (cur !== tgt) { tgt = prog(); raf = requestAnimationFrame(tick); }
    }
    function schedule(jump?: boolean) { if (!fx) return; tgt = prog(); if (jump) cur = tgt; if (!raf) { pt = performance.now(); raf = requestAnimationFrame(tick); } }
    on("scroll", () => schedule(), { passive: true });
    on("resize", () => { setMode(); if (fx) schedule(true); });
    const mq = matchMedia("(prefers-reduced-motion:reduce)"); mq.addEventListener("change", setMode); off.push(() => mq.removeEventListener("change", setMode));
    /* router hook: go to the top or the end of the move; smooth if we are already on Home */
    const FALLBACK: Record<string, string> = { how: "ch-how", trust: "ch-trust", about: "ch-about", try: "demoFrame" };
    ctl.current = {
      go(k, smooth) {
        const t = fx ? reel.getBoundingClientRect().top + scrollY + span() * (SEC[k] ?? 0) : (FALLBACK[k] ? $(FALLBACK[k]).getBoundingClientRect().top + scrollY - 80 : 0);
        scrollTo({ top: Math.max(0, t), behavior: smooth ? "smooth" : "auto" }); if (!smooth && fx) requestAnimationFrame(() => schedule(true));
      },
    };
    setMode(); draw(0);
    return () => { off.forEach(x => x()); cancelAnimationFrame(raf); ctl.current = null; };
  }, [ctl]);
}
