import { expect, test, type Page } from "@playwright/test";
import { readdirSync } from "node:fs";
import { join } from "node:path";

// A new installation from its first minute: the first account, a bill, its list, the people, the keys, the bin. Needs office.py running and an empty database.
const folder = process.env.DEMO_FILES, at = process.env.OFFICE;
test.skip(!folder || !at, "Set OFFICE to the address of office.py and DEMO_FILES to the folder written by `milaan demo-files`");
test.use({ baseURL: at, actionTimeout: 12_000, viewport: { width: 1600, height: 900 } });
test.describe.configure({ mode: "serial" });
const ADMIN = "four small boats", CLERK = "a quiet green field";
let first = "";
const shot = async (page: Page, name: string) => { if (process.env.SHOTS_REAL) { await page.waitForTimeout(650); await page.screenshot({ path: `${process.env.SHOTS_REAL}/office-${name}.png` }); } };
const enter = async (page: Page, login: string, password: string) => { await page.goto("/"); await page.getByLabel("Sign-in name").fill(login); await page.getByLabel("Password", { exact: true }).fill(password); await page.getByRole("button", { name: "Sign in", exact: true }).click(); };
const more = async (page: Page, item: string) => { await page.getByRole("button", { name: /^More for / }).first().click(); await page.getByRole("menuitem", { name: item }).or(page.getByRole("menuitemradio", { name: item })).first().click(); };
const watch = (page: Page) => { const bad: string[] = []; page.on("pageerror", (e) => bad.push(String(e))); page.on("response", (r) => { if (r.status() >= 500) bad.push(`${r.status()} ${r.url()}`); }); return bad; };

test("the first minute: no marketing page, an account, an empty list", async ({ page }) => {
  const bad = watch(page);
  await page.goto("/"); await expect(page.getByRole("heading", { name: "Set up Milaan" })).toBeVisible(); await shot(page, "setup");
  await page.goto("/#/welcome"); await expect(page.getByRole("heading", { name: "Set up Milaan" })).toBeVisible();
  await page.getByLabel("Name of the office").fill("Ward 12, roads and drains"); await page.getByLabel("Your name").fill("Asha Rao"); await page.getByLabel("Sign-in name").fill("asha");
  await page.getByLabel("Password").fill("short"); await page.getByRole("button", { name: "Start" }).click(); await expect(page.getByRole("alert")).toContainText("10");
  await page.getByLabel("Password").fill(ADMIN); await page.getByRole("button", { name: "Start" }).click();
  await expect(page.getByRole("heading", { name: "Bills to check" })).toBeVisible(); await expect(page.getByText("Nothing here yet.")).toBeVisible(); await shot(page, "empty");
  expect(await page.locator('link[rel="manifest"]').count()).toBe(1); expect((await page.request.get("/milaan.webmanifest")).ok()).toBe(true);
  expect(bad).toEqual([]);
});

test("a bill: papers in, a page put right, a line approved, a note, everything as a zip", async ({ page }) => {
  test.setTimeout(150_000); const bad = watch(page);
  await enter(page, "asha", ADMIN);
  await page.getByRole("button", { name: "New bill" }).first().click(); await page.getByLabel("What was the work?").fill("Storm water drain, ward 12"); await page.keyboard.press("Enter");
  await page.getByTestId("files").setInputFiles(readdirSync(folder!).map((f) => join(folder!, f)));
  await page.getByRole("link", { name: "Result", exact: true }).click(); const agree = page.getByRole("region", { name: "Papers agree" }); await expect(agree).toBeVisible({ timeout: 60_000 }); await shot(page, "bill");
  if (!(await agree.getByRole("link").count())) await agree.getByRole("button").first().click(); await agree.getByRole("link").first().click();
  await page.getByRole("button", { name: /^Approve/ }).first().click(); await expect(page.getByText(/^Approved by/).first()).toBeVisible();
  await page.locator("summary", { hasText: "Notes" }).click(); await page.getByPlaceholder(/^Write a note/).first().fill("Seen on site on Monday."); await page.getByRole("button", { name: "Add note" }).first().click(); await expect(page.getByText("Seen on site on Monday.")).toBeVisible(); await shot(page, "line");
  await page.goto("/#/"); await expect(page.getByRole("list", { name: "Bills" }).getByText("Storm water drain, ward 12")).toBeVisible(); await shot(page, "list");
  const [zip] = await Promise.all([page.waitForEvent("download"), more(page, "Save everything as a zip")]); expect(zip.suggestedFilename()).toMatch(/\.zip$/); expect(await zip.failure()).toBeNull();
  expect(bad).toEqual([]);
});

test("the list: rename, finish, search, bin and back", async ({ page }) => {
  const bad = watch(page); await enter(page, "asha", ADMIN);
  await more(page, "Change the name"); await page.getByLabel("What was the work?").fill("Drain, ward 12"); await page.getByRole("button", { name: "Save", exact: true }).click(); await expect(page.getByRole("link", { name: "Drain, ward 12" })).toBeVisible();
  await more(page, "Mark as finished"); const open = page.getByRole("dialog", { name: "This bill still has open points" }); await expect(open).toContainText("An engineer has decided"); await open.getByLabel("Why is it finished anyway?").fill("Settled by hand"); await open.getByRole("button", { name: "Finish it anyway" }).click(); await expect(page.getByText("No open bill").or(page.getByText("Nothing here yet."))).toBeVisible();
  await page.getByRole("radio", { name: "Finished" }).or(page.getByRole("button", { name: "Finished" })).first().click(); await expect(page.getByRole("link", { name: "Drain, ward 12" })).toBeVisible(); await shot(page, "finished");
  await page.getByPlaceholder("Search names, papers and items").fill("no such thing"); await expect(page.getByText('No bill has "no such thing" in it')).toBeVisible();
  await page.getByPlaceholder("Search names, papers and items").fill("ward"); await expect(page.getByRole("link", { name: "Drain, ward 12" })).toBeVisible();
  await more(page, "Put in the bin"); await page.getByRole("button", { name: "Put in the bin" }).last().click(); await page.getByPlaceholder("Search names, papers and items").fill("");
  await page.getByRole("radio", { name: "Bin" }).or(page.getByRole("button", { name: "Bin", exact: true })).first().click(); await expect(page.getByText(/^In the bin since/)).toBeVisible(); await shot(page, "bin");
  await more(page, "Take it out of the bin"); await expect(page.getByText("The bin is empty")).toBeVisible(); expect(bad).toEqual([]);
});

test("the settings: every room, a new person, a key, a limit with its reason", async ({ page }) => {
  const bad = watch(page); await enter(page, "asha", ADMIN); await page.getByRole("link", { name: "Settings" }).click();
  await expect(page.getByRole("heading", { name: "Settings" })).toBeVisible(); await shot(page, "you");
  await page.getByRole("link", { name: "People", exact: true }).click(); await page.getByRole("button", { name: "Add a person" }).click();
  const w = page.getByRole("dialog"); await w.getByLabel("Name", { exact: true }).fill("Bala Iyer"); await w.getByLabel("Sign-in name").fill("bala"); await shot(page, "add"); await w.getByRole("button", { name: "Add", exact: true }).click();
  first = (await page.locator("dialog code, [role=dialog] code").first().textContent())!.trim(); expect(first.length).toBeGreaterThan(9); await shot(page, "first-password"); await page.keyboard.press("Escape"); await expect(page.getByText("Bala Iyer")).toBeVisible(); await shot(page, "people");
  await page.getByRole("link", { name: "Office and payments" }).click(); await page.getByRole("radio", { name: "Milaan may approve small bills" }).click(); await page.getByLabel("Limit for one bill, in rupees").fill("5000"); await page.getByLabel(/^Why\?/).fill("Two weeks compared, no difference"); await shot(page, "office");
  await page.getByRole("button", { name: "Save", exact: true }).click(); await expect(page.getByText("Saved in the history of the office")).toBeVisible(); await expect(page.getByLabel(/^Why\?/)).toHaveCount(0);
  await page.getByRole("link", { name: "Keys", exact: true }).click(); await page.getByRole("button", { name: "New key" }).click(); await page.getByLabel("What is it for?").fill("The scanner in room 4"); await page.getByRole("button", { name: "Make the key" }).click();
  await expect(page.locator("[role=dialog] code")).toBeVisible(); await page.keyboard.press("Escape"); await expect(page.getByText("The scanner in room 4")).toBeVisible(); await shot(page, "keys");
  await page.getByRole("link", { name: "This machine" }).click(); await expect(page.getByText("The database answers.")).toBeVisible(); await expect(page.getByText(/pages from the queue/)).toBeVisible(); await shot(page, "machine");
  await page.getByRole("link", { name: "Keyboard" }).click(); await shot(page, "keyboard"); expect(bad).toEqual([]);
});

test("the new person chooses an own password first, and can't look after the office", async ({ page }) => {
  await enter(page, "bala", first); await expect(page.getByRole("heading", { name: "Welcome, Bala Iyer" })).toBeVisible(); await shot(page, "own-password");
  await page.getByLabel("The password you were given").fill(first); await page.getByLabel("Your new password").fill(CLERK); await page.getByRole("button", { name: "Save and go on" }).click();
  await expect(page.getByRole("heading", { name: "Bills to check" })).toBeVisible(); await page.getByRole("link", { name: "Settings" }).click();
  await expect(page.getByRole("link", { name: "People", exact: true })).toHaveCount(0); await page.getByRole("link", { name: "Office and payments" }).click(); await expect(page.getByText(/^Only an administrator who also decides/)).toBeVisible();
});
