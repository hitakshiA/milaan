import { expect, test, type Locator, type Page } from "@playwright/test";

// The whole way through a bill on a phone, by touch.
test.use({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
const LOW = 40;
/** What is wrong with the screen as it stands: a page that goes sideways, words outside it, a button too small for a finger. The boxes drawn on a paper are as small as what is written there. */
const faults = (page: Page) => page.evaluate((low) => {
  const out: string[] = [], root = document.documentElement, main = document.getElementById("main"), name = (e: Element) => `${e.tagName.toLowerCase()} "${(e.getAttribute("aria-label") ?? e.textContent ?? "").trim().slice(0, 40)}"`;
  if (root.scrollWidth > innerWidth) out.push(`the page is ${root.scrollWidth} wide`); if (main && main.scrollWidth > main.clientWidth + 1) out.push(`the screen is ${main.scrollWidth} wide`);
  for (const e of document.querySelectorAll<HTMLElement>("button, input, select, textarea, summary, h1, h2, p, a")) {
    const r = e.getBoundingClientRect(); if (r.width < 2 || !e.checkVisibility({ visibilityProperty: true }) || e.closest(".paper, .sr-only, [aria-hidden=true]")) continue;
    let box = e.parentElement; while (box && box !== main && !/auto|scroll/.test(getComputedStyle(box).overflowX)) box = box.parentElement;
    if ((!box || box === main) && (r.right > innerWidth + 1 || r.left < -1)) out.push(`outside: ${name(e)}`);
    const t = (e.matches(".cover") && e.closest(".relative") || e).getBoundingClientRect();      // a button that covers its whole row
    if (e.matches("button, input:not([type=checkbox]), select, textarea, summary") && (t.height < low || t.width < low)) out.push(`small: ${name(e)} ${Math.round(t.width)} x ${Math.round(t.height)}`);
  }
  return [...new Set(out)];
}, LOW);
const fits = async (page: Page, what: string) => { await expect(page.locator("h1").first(), what).toBeVisible(); await expect.poll(() => faults(page), { message: what }).toEqual([]); };
/** Can be tapped as the screen stands, without scrolling. */
const reach = async (what: Locator) => { await expect(what).toBeInViewport({ ratio: 1 }); await what.tap({ trial: true }); };
const menu = (page: Page) => page.getByRole("button", { name: "Open the menu" }), drawer = (page: Page) => page.getByRole("dialog", { name: "Menu" });
const go = async (page: Page, name: string) => { await menu(page).tap(); await drawer(page).getByRole("link", { name: new RegExp(`^${name}`) }).tap(); await expect(drawer(page)).toBeHidden(); };

test("on a phone: the bills, the papers, a page, the result, a line's proof and a question", async ({ page }) => {
  await page.goto("/#/"); await expect(page.locator("meta[name=viewport]")).toHaveAttribute("content", /width=device-width/); expect(await page.evaluate(() => innerWidth)).toBe(390); await fits(page, "the bills");
  await page.getByRole("link", { name: /Ward 12 storm water drain/ }).tap(); await fits(page, "the result"); await expect(page.locator("header").first()).toContainText("Ward 12");

  await go(page, "Papers"); await fits(page, "the papers");
  await page.getByRole("link", { name: /open page 48/ }).tap(); const paper = page.locator(".paper img").first(); await expect(paper).toBeInViewport(); await fits(page, "a page");
  await page.getByRole("button", { name: "Open the page over the whole screen" }).tap(); await expect(page.getByRole("dialog").locator(".paper img")).toBeInViewport(); await fits(page, "a page, full screen"); await page.keyboard.press("Escape"); await expect(page.getByRole("dialog")).toHaveCount(0);

  await go(page, "Result"); await page.locator('#main a[data-line="w12-8"]').tap(); await expect(page.getByTestId("proof-detail")).toBeVisible(); await expect(page.locator(".mark").first()).toBeInViewport(); await fits(page, "a line's proof");
  const papers = page.getByRole("group", { name: "Which paper to look at" }).getByRole("button"); await expect(papers).toHaveCount(2); await expect(papers.nth(1)).toBeEnabled(); await papers.nth(1).tap(); await expect(papers.nth(1)).toHaveAttribute("aria-pressed", "true"); await expect(page.locator(".mark").first()).toBeInViewport();
  await page.getByRole("button", { name: "Act as the engineer" }).tap(); const decide = page.getByRole("region", { name: "Decision" }); await expect(decide).toBeFocused();
  await reach(decide.getByRole("button", { name: /^Hold Rs/ })); await reach(decide.getByRole("button", { name: "Approve it anyway" })); await fits(page, "the decision");
  await decide.getByRole("button", { name: "Approve it anyway" }).tap(); await decide.getByRole("textbox").fill("Agreed with the contractor in writing."); await page.setViewportSize({ width: 932, height: 430 }); await expect(decide.getByRole("textbox")).toHaveValue(/in writing/); await page.setViewportSize({ width: 390, height: 844 }); await decide.getByRole("button", { name: "Approve with this reason" }).tap(); await expect(decide).toContainText("Approved with a reason");
  await go(page, "Result"); await expect(page.locator('#g-approved a[data-line="w12-8"]')).toBeInViewport(); await expect(page.locator('#g-hold a[data-line="w12-8"]')).toHaveCount(0); await fits(page, "the result with an approved line");

  await go(page, "Questions for you"); await expect(page.locator('[data-tour="question"]')).toBeVisible(); await fits(page, "a question");
  await reach(page.getByRole("button", { name: "I can't read it" })); const choice = page.getByRole("group", { name: "What is written" }).getByRole("button").first(); await reach(choice); await choice.tap(); await expect(page.getByTestId("outcome")).toBeVisible(); await fits(page, "after an answer");
  for (const name of ["Ask the papers", "Check at the site", "Send the answer", "History", "How accurate it is", "Double-check it", "Settings"]) { await go(page, name); await fits(page, name); }
});

test("on a phone: the menu keeps the cursor, and closes with Escape, beside it and after a choice", async ({ page }) => {
  await page.goto("/#/p/w12/bill"); await expect(page.locator("h1")).toBeVisible(); await expect(page.locator("aside[aria-label=Milaan]")).toHaveCount(0);
  const size = (await menu(page).boundingBox())!; expect(Math.min(size.width, size.height)).toBeGreaterThanOrEqual(44);
  await menu(page).tap(); await expect(drawer(page)).toBeVisible(); await fits(page, "the menu");
  for (let i = 0; i < 24; i++) { await page.keyboard.press("Tab"); expect(await page.evaluate(() => !!document.activeElement?.closest("[role=dialog]"))).toBe(true); }
  await page.keyboard.press("Escape"); await expect(drawer(page)).toBeHidden(); await expect(menu(page)).toBeFocused();
  await menu(page).tap(); await expect(drawer(page)).toBeVisible(); await page.touchscreen.tap(378, 500); await expect(drawer(page)).toBeHidden();
  await go(page, "History"); await expect(page.getByRole("heading", { level: 1 })).toHaveText("History");
  await menu(page).tap(); await expect(drawer(page)).toBeVisible(); await page.goBack(); await expect(drawer(page)).toBeHidden(); await expect(page.getByRole("heading", { level: 1 })).not.toHaveText("History");
});

test("on a phone: the first start, signing in, and a new bill", async ({ page }) => {
  await page.goto("/?mockstart=setup#/"); await expect(page.getByRole("heading", { name: "Set up Milaan" })).toBeVisible(); await fits(page, "the first start");
  await page.goto("/?mockstart=token#/"); await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible(); await fits(page, "signing in");
  await page.goto("/#/"); await page.getByRole("button", { name: "New bill" }).tap(); await fits(page, "a new bill"); await page.getByRole("dialog").getByRole("textbox").first().fill("Ward_7_footpath_from_the_school_gate_to_the_water_tank_2026-27_final_scan.pdf"); await page.getByRole("dialog").getByRole("button", { name: "Start" }).tap(); await expect(page.getByRole("dialog")).toHaveCount(0); await fits(page, "a bill without papers"); await go(page, "All bills"); await fits(page, "the bills, one with a long name");
});
