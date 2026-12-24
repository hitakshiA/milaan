import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

const mock = process.env.VITE_MOCK === "1";

export default defineConfig({
  plugins: [tailwindcss()],
  // Sample pages are copied only into a mock build. A real build carries no fixture.
  publicDir: mock ? "mock/public" : false,
  esbuild: { jsx: "automatic" },
  define: { __MOCK__: JSON.stringify(mock) },
  build: { chunkSizeWarningLimit: 900 },
  server: { proxy: mock ? undefined : { "/api": { target: process.env.MILAAN_API ?? "http://127.0.0.1:8000", changeOrigin: true } } },
});
