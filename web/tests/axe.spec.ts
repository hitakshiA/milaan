import { expect, test } from "@playwright/test";

// Accessibility sweep with axe-core. It is only used here and is no part of what is built (its licence is MPL).
const AXE = process.env.AXE ?? "node_modules/axe-core/axe.min.js";
const SCREENS = ["", "p/w12/file", "p/w12/bill", "p/w12/bill/w12-1", "p/w12/bill/w12-2", "p/w12/bill/w12-3", "p/w12/questions", "p/w12/ask", "p/w12/site", "p/w12/send", "p/w12/record", "p/w12/page/mb48", "quality", "spot", "settings"];
for (const theme of ["light", "dark"]) for (const half of [0, 1]) test(`axe, ${theme}, part ${half + 1}`, async ({ page }) => {
  await page.addInitScript((t) => { localStorage.setItem("milaan.theme", t); localStorage.setItem("milaan.person", "engineer@demo"); }, theme);
  const bad: string[] = [];
  for (const hash of SCREENS.filter((_, i) => i % 2 === half)) {
    await page.goto("about:blank"); await page.goto(`/#/${hash}`); await page.locator("h1").first().waitFor(); await page.waitForTimeout(450);
    if (hash.endsWith("ask")) { await page.locator(".ideas .link").first().click(); await page.waitForTimeout(500); }
    await page.addScriptTag({ path: AXE });
    const found = await page.evaluate(async () => {
      const r = await (window as unknown as { axe: { run: (c: object, o: object) => Promise<{ violations: { id: string; nodes: { target: string[]; failureSummary: string }[] }[] }> } }).axe.run({ exclude: ["iframe"] }, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"] });
      return r.violations.flatMap((v) => v.nodes.slice(0, 3).map((n) => `${v.id}: ${n.target.join(" ")} | ${n.failureSummary.split("\n")[1]?.trim().slice(0, 170)}`));
    });
    bad.push(...found.map((f) => `${hash || "home"} ${f}`));
  }
  expect(bad).toEqual([]);
});
