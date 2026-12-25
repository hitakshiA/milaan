import { expect, test, type Page } from "@playwright/test";
import { readdirSync } from "node:fs";
import { join } from "node:path";

// The whole way of a bill through the screens, on a running server.
const folder = process.env.DEMO_FILES;
test.skip(!folder, "Set DEMO_FILES to the construction folder written by `milaan demo-files`");
const NAME: Record<string, string> = { "clerk@demo": "Clerk", "clerk2@demo": "Second clerk", "engineer@demo": "Engineer" };
const as = async (page: Page, who: string) => { await page.getByRole("button", { name: /^Working as/ }).click(); await page.getByRole("menuitemradio", { name: NAME[who]!, exact: true }).click(); await page.getByRole("button", { name: `Working as ${NAME[who]}` }).waitFor(); };

test("real server: upload, read, bill, proof, answer, decide, ask, note, Excel, record, quality", async ({ page }) => {
  test.setTimeout(120_000);
  const broken: string[] = [];
  page.on("pageerror", (e) => broken.push(String(e)));
  page.on("response", (r) => { if (r.status() >= 400) broken.push(`${r.status()} ${r.url()}`); });
  await page.addInitScript(() => { if (!localStorage.getItem("milaan.person")) localStorage.setItem("milaan.person", "clerk@demo"); });

  await page.goto("/#/"); await page.getByRole("button", { name: "New file" }).first().click();
  await page.getByLabel("Name of work").fill("Ward 12 storm water drain"); await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Drop the whole pile here" })).toBeVisible();
  await page.getByTestId("files").setInputFiles(readdirSync(folder!).map((f) => join(folder!, f)));
  await expect(page.getByRole("heading", { name: "Papers in this file" })).toBeVisible({ timeout: 60_000 });

  await page.getByRole("link", { name: "Bill", exact: true }).click();
  await expect(page.locator("tr[data-line]")).toHaveCount(10);
  const line = await page.locator("tr[data-line]", { has: page.locator(".result", { hasText: "Hold" }) }).first().getAttribute("data-line"), hold = page.locator(`tr[data-line="${line}"]`);
  await hold.locator("a").click();
  await expect(page.getByTestId("proof-detail")).toBeVisible(); await expect(page.locator(".pane img").first()).toBeVisible(); await expect(page.locator(".mark").first()).toBeVisible();

  await page.getByRole("link", { name: /^Questions/ }).click();
  await expect(page.locator(".crop[src]")).toBeVisible();
  if (await page.locator(".option").count()) await page.keyboard.press("1"); else {                                                      // a figure the ink does not allow goes to a second person, who settles it
    await page.getByLabel("What you see in the ink").fill("7.31"); await page.keyboard.press("Enter"); await expect(page.getByTestId("outcome")).toContainText("A second person will be asked", { timeout: 20_000 });
    await as(page, "clerk2@demo"); await expect(page.locator(".crop[src]")).toBeVisible(); await page.getByRole("button", { name: /^Can't read/ }).click();
  }
  await expect(page.getByTestId("outcome")).toContainText(/This settled|Marked as can't read/, { timeout: 20_000 });

  await as(page, "engineer@demo");
  await page.getByRole("link", { name: "Bill", exact: true }).click(); await hold.locator("a").click();
  await page.locator(".decide").getByRole("button", { name: /^Hold/ }).click();
  await expect(page.locator(".decide")).toContainText("Held by");

  await page.getByRole("link", { name: "Ask the file" }).click();
  await page.getByLabel("Your question").fill("Where else is pipe 6897?"); await page.keyboard.press("Enter");
  await expect(page.locator(".hits li").first()).toBeVisible(); await expect(page.locator(".mark[data-on=true]")).toBeVisible();
  await page.getByRole("link", { name: "Send out" }).click();
  await expect(page.locator("#note")).toBeVisible();
  await page.getByRole("tab", { name: "Excel workbook" }).click();
  const [file] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Save the Excel file" }).click()]);
  expect(await file.failure()).toBeNull();
  await page.getByRole("link", { name: "Record" }).click();
  await expect(page.locator(".record")).toContainText("decided"); await expect(page.locator(".record")).toContainText("sent out");
  await page.getByRole("link", { name: "Quality" }).click();
  await expect(page.getByRole("heading", { name: "Quality" })).toBeVisible();
  expect(broken).toEqual([]);
});

test("a page that looks like a cheque stays covered until a person asks for it", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("milaan.person", "clerk@demo"));
  await page.goto("/#/"); await page.getByRole("button", { name: "New file" }).first().click();
  await page.getByLabel("Name of work").fill("A pile with a cheque in it"); await page.keyboard.press("Enter");
  const picture = await page.evaluate(() => { const c = document.createElement("canvas"); c.width = 900; c.height = 420; const g = c.getContext("2d")!; g.fillStyle = "#fff"; g.fillRect(0, 0, 900, 420); g.fillStyle = "#000"; g.font = "40px sans-serif"; g.fillText("Pay 12,500.00 to the bearer", 60, 200); return c.toDataURL("image/png").split(",")[1]!; });
  await page.getByTestId("files").setInputFiles({ name: "cheque.png", mimeType: "image/png", buffer: Buffer.from(picture, "base64") });
  await expect(page.getByText("Set aside, not read")).toBeVisible({ timeout: 40_000 });
  await page.getByRole("link", { name: /Set aside, not read, open page/ }).click();
  await expect(page.getByText("This looks like a bank or identity paper.")).toBeVisible();
  if (process.env.SHOTS_REAL) await page.screenshot({ path: `${process.env.SHOTS_REAL}/aside.png` });
  await page.getByRole("button", { name: "Read it anyway" }).click();
  await expect(page.getByRole("heading", { name: "Papers in this file" })).toBeVisible({ timeout: 40_000 });
  await expect(page.getByText("Set aside, not read")).toHaveCount(0);
  await page.getByRole("link", { name: "Record" }).click();
  await expect(page.locator(".record")).toContainText("asked to read after all");
});
