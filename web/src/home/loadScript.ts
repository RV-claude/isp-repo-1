declare global { interface Window { QRCode: new (el: HTMLElement, opts: Record<string, unknown>) => unknown } }

const loaded = new Map<string, Promise<void>>();
/** Loads a classic script from a CDN once. */
export const loadScript = (src: string) => {
  if (!loaded.has(src)) loaded.set(src, new Promise<void>((ok, no) => {
    const s = document.createElement("script");
    s.src = src; s.onload = () => ok(); s.onerror = () => { loaded.delete(src); no(new Error("load failed")); };
    document.head.append(s);
  }));
  return loaded.get(src)!;
};
