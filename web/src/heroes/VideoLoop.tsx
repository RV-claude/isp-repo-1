import { useEffect, useRef } from "react";

// Two copies of one video: the next fades in over the last second of the current, so the loop never jumps.
export function VideoLoop({ src }: { src: string }) {
  const a = useRef<HTMLVideoElement>(null);
  const b = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    const A = a.current!;
    const B = b.current!;
    let cur = A;
    let nxt = B;
    let raf = 0;
    const timers = new Set<number>();
    const onCanPlay = () => {
      A.classList.add("on");
      A.play().catch(() => {});
    };
    A.addEventListener("canplay", onCanPlay, { once: true });
    const tick = () => {
      const d = cur.duration;
      if (d && cur.currentTime > d - 1 && nxt.paused) {
        nxt.currentTime = 0;
        nxt.play().catch(() => {});
        nxt.classList.add("on");
        cur.classList.remove("on");
        const o = cur;
        cur = nxt;
        nxt = o;
        const t = window.setTimeout(() => {
          o.pause();
          timers.delete(t);
        }, 900);
        timers.add(t);
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(raf);
      A.removeEventListener("canplay", onCanPlay);
      timers.forEach(clearTimeout);
      A.pause();
      B.pause();
      A.classList.remove("on");
      B.classList.remove("on");
    };
  }, []);
  return (
    <>
      <video className="vid" ref={a} muted playsInline preload="auto" src={src} />
      <video className="vid" ref={b} muted playsInline preload="auto" src={src} />
    </>
  );
}
