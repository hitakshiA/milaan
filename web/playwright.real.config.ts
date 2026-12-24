import { defineConfig } from "@playwright/test";

// The screens against a running Milaan server. Start one first, see README.md.
const port = 4180;
export default defineConfig({
  testDir: "tests/real", timeout: 60_000, workers: 1, reporter: "list",
  use: { baseURL: `http://127.0.0.1:${port}`, channel: process.env.BROWSER_CHANNEL ?? "chrome", viewport: { width: 1440, height: 900 } },
  webServer: { command: `npm run build && npx vite preview --port ${port} --host 127.0.0.1 --strictPort`, url: `http://127.0.0.1:${port}`, env: { VITE_MOCK: "", MILAAN_API: process.env.MILAAN_API ?? "http://127.0.0.1:8000" }, reuseExistingServer: false, timeout: 60_000 },
});
