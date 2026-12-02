import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// API_TARGET overrides the proxy target (e.g. API_TARGET=http://127.0.0.1:8001 npm run dev).
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const target: string = (globalThis as any).process?.env?.API_TARGET ?? "http://127.0.0.1:8000";

// Dev: /api is proxied to the FastAPI service. Prod: nginx serves dist/ and proxies /api.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  base: "/",
  server: {
    port: 5173,
    proxy: { "/api": { target, changeOrigin: true } },
  },
  preview: {
    port: 4173,
    proxy: { "/api": { target, changeOrigin: true } },
  },
  build: {
    outDir: "dist",
    chunkSizeWarningLimit: 1200,
    rollupOptions: {
      output: {
        manualChunks: {
          charts: ["recharts"],
          graph: ["react-force-graph-2d"],
        },
      },
    },
  },
});
