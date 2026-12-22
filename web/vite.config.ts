import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// base "./" so pages work under /isp-repo-1/ on GitHub Pages. Each *.html here is a tiny mount shell for one React page.
export default defineConfig({
  plugins: [react()],
  base: "./",
  build: {
    outDir: "../site",
    emptyOutDir: false,
    rollupOptions: { input: { index: "index.html", demo: "demo.html", app: "app.html", broker: "broker/index.html", hero: "tradeguard-hero.html", zapline: "zapline.html" } },
  },
});
