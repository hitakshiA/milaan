import { readFileSync } from "node:fs";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

const mock = process.env.VITE_MOCK === "1", replay = process.env.VITE_REPLAY === "1";

export default defineConfig({
  plugins: [tailwindcss(), ...(replay ? [{
    // The website carries the paper, which an installed copy has in docs/, and the licences, which the product takes from public/.
    name: "paper", generateBundle(this: { emitFile: (f: { type: "asset"; fileName: string; source: Uint8Array }) => void }) { this.emitFile({ type: "asset", fileName: "milaan-paper.pdf", source: readFileSync("../docs/milaan-paper.pdf") }); this.emitFile({ type: "asset", fileName: "licences.txt", source: readFileSync("public/licences.txt") }); },
  }] : [{
    // The installed product can sit on a desktop in its own window. The website is a page like any other.
    name: "own-window", transformIndexHtml: () => [{ tag: "link", attrs: { rel: "manifest", href: "/milaan.webmanifest" }, injectTo: "head" as const }, { tag: "link", attrs: { rel: "apple-touch-icon", href: "/icon-192.png" }, injectTo: "head" as const }, { tag: "meta", attrs: { name: "theme-color", content: "#f4f4f4" }, injectTo: "head" as const }],
  }])],
  // Sample pages are copied only into a mock build, recorded ones only into the website. The product carries neither.
  publicDir: mock ? "mock/public" : replay ? "replay/public" : "public",
  esbuild: { jsx: "automatic" },
  define: { __MOCK__: JSON.stringify(mock), __REPLAY__: JSON.stringify(replay), __BUILD__: JSON.stringify(Date.now().toString(36)) },
  build: { chunkSizeWarningLimit: 900, outDir: replay ? "dist-replay" : undefined },
  server: { proxy: mock ? undefined : { "/api": { target: process.env.MILAAN_API ?? "http://127.0.0.1:8000", changeOrigin: true } } },
});
