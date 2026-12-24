import { defineConfig } from "@playwright/test";

// Uses the Chrome that is already on the machine. The preview server starts and stops with the test run.
export default defineConfig({
  testDir: "tests", testIgnore: "real/**",
  timeout: 30_000,
  workers: 2,
  fullyParallel: true,
  reporter: "list",
  use: { baseURL: "http://127.0.0.1:4179", channel: process.env.BROWSER_CHANNEL ?? "chrome", viewport: { width: 1440, height: 900 } },
  webServer: { command: "npm run build:mock && npx vite preview --outDir dist-mock --port 4179 --host 127.0.0.1 --strictPort", url: "http://127.0.0.1:4179", env: { VITE_MOCK: "1" }, reuseExistingServer: false, timeout: 60_000 },
});
