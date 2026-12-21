import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// base "./" so the built page works under /isp-repo-1/broker/ on GitHub Pages and inside an artifact.
export default defineConfig({
  plugins: [react()],
  base: "./",
  build: { outDir: "../site/broker", emptyOutDir: true },
});
