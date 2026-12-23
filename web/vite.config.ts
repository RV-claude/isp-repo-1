import path from "node:path";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import { PAGES, renderPage } from "./pages";

const root = __dirname;
const byPath = new Map(PAGES.map((p) => [path.resolve(root, p.file), p]));

/** Serves each page's HTML from pages.ts, so no .html file exists in the source tree. */
function pagesFromTypeScript(): Plugin {
  return {
    name: "pages-from-typescript",
    enforce: "pre",
    resolveId(id) {
      return [id, path.resolve(root, id.replace(/^\//, ""))].find((c) => byPath.has(c)) ?? null;
    },
    load(id) {
      const p = byPath.get(id);
      return p ? renderPage(p) : null;
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const url = (req.url || "/").split("?")[0];
        const p = PAGES.find((x) => "/" + x.file === url || (url.endsWith("/") && x.file === url.slice(1) + "index.html"));
        if (!p) return next();
        server.transformIndexHtml(req.url!, renderPage(p)).then((html) => { res.setHeader("content-type", "text/html"); res.end(html); }, next);
      });
    },
  };
}

// base "./" so pages work under /isp-repo-1/ on GitHub Pages.
export default defineConfig({
  plugins: [pagesFromTypeScript(), react()],
  base: "./",
  build: {
    outDir: "../site",
    emptyOutDir: false,
    rollupOptions: { input: Object.fromEntries(PAGES.map((p) => [p.file.replace(/\.html$/, "").replace(/\//g, "-"), path.resolve(root, p.file)])) },
  },
});
