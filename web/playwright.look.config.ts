import { defineConfig } from "@playwright/test";

// Pictures of the screens of a running Milaan with real sample papers. LOOK=http://127.0.0.1:8124, see infra/look.
export default defineConfig({ testDir: "tests/real", testMatch: "look.spec.ts", timeout: 120_000, workers: 4, fullyParallel: true, reporter: "line", use: { baseURL: process.env.LOOK, channel: process.env.BROWSER_CHANNEL ?? "chrome" } });
