import { defineConfig } from "@playwright/test";

// Against a Milaan that already runs. look: pictures of every screen (LOOK=http://127.0.0.1:8124). office: a new installation from its first minute (tests/real/office.py).
export default defineConfig({ testDir: "tests/real", testMatch: ["look.spec.ts", "office.spec.ts"], timeout: 120_000, workers: 4, fullyParallel: true, reporter: "line", use: { baseURL: process.env.LOOK, channel: process.env.BROWSER_CHANNEL ?? "chrome" } });
