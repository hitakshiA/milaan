import { test, type Page } from "@playwright/test";

test.skip(!process.env.SHOTS, "Run with: npm run shots");
const at = async (page: Page, hash: string, query = "") => { await page.goto(`/${query}#/${hash}`); await page.locator("h1, .state").first().waitFor(); await page.waitForTimeout(650); };
const LIST: [string, string, ((p: Page) => Promise<unknown>)?, string?][] = [
  ["01-projects", ""], ["01b-new-file", "", async (p) => { await p.getByRole("button", { name: "New file" }).click(); await p.waitForTimeout(600); }], ["01c-find", "p/w12/bill", async (p) => { await p.keyboard.press("ControlOrMeta+k"); await p.waitForTimeout(600); }], ["21-welcome", "welcome"], ...(["read", "papers", "results", "ask", "inside", "run"].map((id) => [`21-welcome-${id}`, "welcome", async (p: Page) => { await p.locator(`#${id}`).evaluate((e) => e.scrollIntoView()); await p.waitForTimeout(1300); }]) as [string, string, (p: Page) => Promise<unknown>][]), ["02-file", "p/w12/file"], ["03-bill", "p/w12/bill"], ["04-proof-rate", "p/w12/bill/w12-8"], ["05-proof-row", "p/w12/bill/w12-1"],
  ["05b-proof-wrong-row", "p/w12/bill/w12-1", async (p) => { await p.getByRole("button", { name: /multiplied wrongly/ }).click(); await p.waitForTimeout(500); }],
  ["06-proof-missing-paper", "p/w12/bill/w12-3"], ["07-question", "p/w12/questions"],
  ["08-question-answered", "p/w12/questions", async (p) => { await p.keyboard.press("1"); await p.getByTestId("outcome").waitFor(); await p.waitForTimeout(500); }],
  ["09b-ask-total", "p/w12/ask", async (p) => { await p.getByLabel("Your question").fill("What is the total amount of the bill?"); await p.keyboard.press("Enter"); await p.getByTestId("worked").waitFor(); await p.waitForTimeout(900); }],
  ["09-ask", "p/w12/ask", async (p) => { await p.getByRole("button", { name: /Where else is pipe/ }).click(); await p.waitForTimeout(700); }],
  ["10-send", "p/w12/send"], ["11-record", "p/w12/record"], ["12-quality", "quality"], ["13-whole-bill-check", "p/w12/bill/whole/w12-bill-invoice_used_twice"], ["14-page", "p/w12/page/mb48"],
  ["15-freight", "p/fr3/bill"], ["19-site", "p/w12/site"], ["20-spot", "spot"], ["16-error", "p/w12/bill", undefined, "?mockfail=bill"], ["17-empty", "", undefined, "?mockempty=1"],
];
for (const width of [1600, 1100]) for (const [name, hash, act, query] of LIST) test(`${name} ${width}`, async ({ page }) => {
  await page.setViewportSize({ width, height: width === 1600 ? 900 : 768 });
  await at(page, hash, query); await act?.(page);
  await page.screenshot({ path: `shots/${name}-${width}.png` });
});
for (const [name, hash] of [["bill", "p/w12/bill"], ["proof", "p/w12/bill/w12-8"]] as const) test(`dark ${name}`, async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("milaan.theme", "dark"));
  await at(page, hash); await page.screenshot({ path: `shots/18-dark-${name}-1600.png` });
});
