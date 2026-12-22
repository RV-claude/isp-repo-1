import { useEffect } from "react";

const reduced = () => matchMedia("(prefers-reduced-motion:reduce)").matches;

/** Cards fade up as they scroll into view. */
export function useReveal() {
  useEffect(() => {
    const io = new IntersectionObserver(es => es.forEach(x => { if (x.isIntersecting) { x.target.classList.add("in"); io.unobserve(x.target); } }), { rootMargin: "0px 0px -8% 0px" });
    document.querySelectorAll(".sec .card,.sec .kpi,.sec .flow,.sec .run,.sec .tw,.sec .notice,.sec .pn,.sec>.wrap>h2,.sec .eyebrow,.sec .lead").forEach(e => { e.classList.add("rv"); io.observe(e); });
    return () => io.disconnect();
  }, []);
}

/** Team cards tilt toward the pointer. */
export function useTilt() {
  useEffect(() => {
    if (reduced()) return;
    const fn = (e: PointerEvent) => {
      const c = (e.target as Element).closest?.<HTMLElement>(".tilt") ?? null;
      document.querySelectorAll<HTMLElement>(".tilt").forEach(t => { if (t !== c) t.style.transform = ""; });
      if (!c) return;
      const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
      c.style.transform = `perspective(700px) rotateY(${x * 14}deg) rotateX(${-y * 14}deg) translateZ(8px)`;
    };
    document.addEventListener("pointermove", fn);
    return () => document.removeEventListener("pointermove", fn);
  }, []);
}

/** Gentle parallax on the three hero cards. */
export function useParallax() {
  useEffect(() => {
    const o = document.getElementById("stage");
    if (!o || reduced()) return;
    let raf = 0;
    if (matchMedia("(hover:none)").matches) { /* touch: no pointer to follow, so the cards sway and turn as you scroll away */
      const sway = (t: number) => { if (scrollY < 700) { o.style.setProperty("--ry", (Math.sin(t / 1700) * 6 + Math.min(scrollY, 300) / 300 * 14).toFixed(2) + "deg"); o.style.setProperty("--rx", (Math.sin(t / 2300) * 2.5).toFixed(2) + "deg"); } raf = requestAnimationFrame(sway); };
      raf = requestAnimationFrame(sway);
    }
    const mv = (e: PointerEvent) => { if (e.pointerType === "touch") return; o.style.setProperty("--ry", ((e.clientX / innerWidth - .5) * 10).toFixed(2) + "deg"); o.style.setProperty("--rx", (-(e.clientY / innerHeight - .5) * 6).toFixed(2) + "deg"); };
    addEventListener("pointermove", mv);
    return () => { removeEventListener("pointermove", mv); cancelAnimationFrame(raf); };
  }, []);
}
