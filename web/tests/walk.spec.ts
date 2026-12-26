import { expect, test, type Page } from "@playwright/test";

const open = (page: Page, hash = "", query = "") => page.goto(`/${query}#/${hash}`);
const NAME: Record<string, string> = { "clerk@demo": "Clerk", "clerk2@demo": "Second clerk", "engineer@demo": "Engineer" };
const as = async (page: Page, who: string) => { await page.getByRole("button", { name: /^Working as/ }).click(); await page.getByRole("menuitemradio", { name: new RegExp(`^${NAME[who]}, `) }).click(); await page.getByRole("button", { name: `Working as ${NAME[who]}` }).waitFor(); };
const line = (page: Page, id: string) => page.locator(`#main a[data-line="${id}"]`), group = (page: Page, r: string) => page.locator(`#g-${r}`), part = (page: Page, r: string) => page.locator(`[data-part=${r}] .num`).first();
const go = (page: Page, name: string) => page.getByRole("navigation", { name: "This bill" }).getByRole("link", { name: new RegExp(`^${name}`) }).click();

test("open a bill, a proof, answer a question, the line changes, send it out", async ({ page }) => {
  await open(page);
  await page.getByRole("link", { name: /Ward 12 storm water drain/ }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText(/^The papers back Rs|^Nothing is proved yet/);

  // the papers: what is there, and which page is missing
  await go(page, "Papers");
  await expect(page.getByRole("heading", { name: "The papers" })).toBeVisible();
  await expect(page.getByText(/Cube test report for 14-11-2026 is not in the file/)).toBeVisible();
  await expect(page.getByRole("link", { name: /open page 48/ })).toBeVisible();

  // the lines, by keyboard only: an open line stands under "needs a person"
  await go(page, "Result");
  await expect(group(page, "ask").locator('a[data-line="w12-2"]')).toBeVisible();
  const held = (await part(page, "hold").textContent())!;
  await page.locator("h1").click(); await page.keyboard.press("ArrowDown");
  await expect(group(page, "hold").locator("a[data-line]").first()).toBeFocused();
  for (let i = 0; i < 12 && !(await line(page, "w12-2").evaluate((a) => a === document.activeElement)); i++) await page.keyboard.press("ArrowDown");
  await expect(line(page, "w12-2")).toBeFocused();
  await page.keyboard.press("Enter");

  // proof: the open figure must not show our reading anywhere, not even in a label nobody sees
  const proof = page.getByTestId("proof-detail");
  await expect(proof).toBeVisible(); await expect(page.locator(".mark.open")).toHaveCount(6);
  await expect(page.locator(".pane img")).toHaveCount(2);
  const all = await page.locator("#main").innerHTML(); expect(all).not.toContain("0.070"); expect(all).not.toContain("0.100");

  // question, one key
  await proof.getByRole("link", { name: "Read the unclear number" }).click();
  await expect(page.locator('[data-tour="question"]')).toBeVisible();
  await page.keyboard.press("1");
  const outcome = page.getByTestId("outcome");
  await expect(outcome).toContainText("the sums prove 5 more numbers");
  await expect(outcome.locator(".change")).toContainText(/.+/);

  // the line changed, and the money with it
  await go(page, "Result");
  await expect(group(page, "hold").locator('a[data-line="w12-2"]')).toBeVisible();
  await expect(part(page, "hold")).not.toHaveText(held); await expect(part(page, "hold")).toContainText("89,793");

  // letter, workbook, record
  await go(page, "Send the answer");
  await expect(page.frameLocator("#note").getByText("Quantity was worked out with the wrong depth")).toBeVisible();
  await page.getByRole("tab", { name: "Excel file" }).click();
  const [file] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Save the Excel file" }).click()]);
  expect(file.suggestedFilename()).toMatch(/\.xlsx$/);
  if (process.env.KEEP_XLSX) await file.saveAs(process.env.KEEP_XLSX);
  await go(page, "History");
  await expect(page.locator(".record li").first()).toContainText("sent out");
});

test("typed answers: Enter saves, a wrong answer goes to a second person, ? means can't read", async ({ page }) => {
  await open(page, "p/w12/questions");
  await expect(page.locator('[data-tour="question"]')).toBeVisible();
  await page.keyboard.press("1");
  const input = page.getByLabel("What you see in the ring"), wait = page.getByText(/^Question \d+ of \d+$/), total = async () => Number((await wait.textContent())!.split(" ").at(-1));
  await expect(input).toBeFocused(); await expect(input).toHaveValue("");
  const many = await total();
  await page.keyboard.press("Enter");
  await expect(page.getByText(/^Type what you see, or press/)).toBeVisible();
  await page.keyboard.type("6839"); await page.keyboard.press("Enter");
  await expect(page.getByTestId("outcome")).toContainText("A second person will be asked too");
  await expect.poll(total).toBe(many - 1);
  await expect(input).toBeFocused();
  await page.keyboard.press("?");
  await expect(page.getByTestId("outcome")).toContainText("nobody can read it so far"); await expect.poll(total).toBe(many - 1);                  // the next question has come and taken the focus, or it would close the menu
  await as(page, "engineer@demo");
  for (let i = 0; i < 4 && !(await page.getByText("A second person has to read this one").count()); i++) { await page.getByRole("button", { name: "Skip" }).click(); await page.waitForTimeout(150); }
  await expect(page.locator("main")).toContainText("A second person has to read this one");
  await expect(page.locator("main")).not.toContainText("6839");                  // what the first one wrote is never told
});

test("an engineer holds a line, and pays one against the papers only with a reason", async ({ page }) => {
  await open(page, "p/w12/bill/w12-8");
  await expect(page.getByText("Only an engineer can decide about the money.")).toBeVisible();
  await as(page, "engineer@demo");
  await page.getByRole("button", { name: /^Hold Rs 7,565\.25/ }).waitFor();
  await page.locator("h1").click(); await page.keyboard.press("h");
  await expect(page.locator(".decide")).toContainText(/Held.* by Engineer/);
  await page.keyboard.press("[");
  await expect(page.locator("h1")).toContainText("DI K9 pipe 150 mm");
  await page.keyboard.press("a");
  await page.getByRole("button", { name: "Approve with this reason" }).click();
  await expect(page.getByText(/^Write a reason\./)).toBeVisible();
  await page.getByRole("textbox").fill("Invoice seen at site office"); await page.getByRole("button", { name: "Approve with this reason" }).click();
  await expect(page.locator(".decide")).toContainText("Reason: Invoice seen at site office");
  await page.keyboard.press("Escape");
  await expect(line(page, "w12-7")).toBeFocused();
});

test("ask for a total: the figure, what is proven, and every row behind it", async ({ page }) => {
  await open(page, "p/w12/ask");
  await page.getByLabel("Your question").fill("What is the total amount of the bill?"); await page.keyboard.press("Enter");
  await expect(page.getByTestId("worked")).toContainText("Rs ");
  const answer = page.getByTestId("answer"); await expect(answer).toContainText("proven");
  await answer.getByRole("button", { name: /^Item 2,/ }).click(); await expect(answer.locator('li[data-on="true"]')).toContainText("Item 2,");
});

test("ask the papers: the places it stands, or that they don't say", async ({ page }) => {
  await open(page, "p/w12/ask");
  const box = page.getByLabel("Your question");
  await box.fill("Where else is pipe 6897?"); await box.press("Enter");
  await expect(page.locator(".hits li")).toHaveCount(3);
  await expect(page.locator(".mark[data-on=true]")).toBeVisible();
  await box.fill("Where is pipe 9999?"); await box.press("Enter");
  await expect(page.getByTestId("answer")).toContainText("The papers don't say.");
});

test("a new bill: nothing there yet, then papers are added", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "New bill" }).click();
  await page.getByRole("dialog").getByRole("textbox").first().fill("Ward 7 footpath"); await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Drop the whole pile here" })).toBeVisible();
  await go(page, "Result");
  await expect(page.getByRole("heading", { name: "There is no bill in this pile yet" })).toBeVisible();
  await go(page, "Send the answer");
  await expect(page.getByRole("heading", { name: "Nothing to send yet" })).toBeVisible();
  await go(page, "Papers");
  await page.locator('input[type="file"]').first().setInputFiles([{ name: "agreement.pdf", mimeType: "application/pdf", buffer: Buffer.from("x") }]);
  await expect(page.getByRole("heading", { name: "Milaan is reading the papers" })).toBeVisible();
});

test("every screen has an error and a loading state, and a slow server leaves no white screen", async ({ page }) => {
  for (const [fail, hash] of [["projects", ""], ["bill", "p/w12/bill"], ["lines", "p/w12/bill/w12-8"], ["questions", "p/w12/questions"], ["note", "p/w12/send"], ["record", "p/w12/record"], ["release", "quality"]]) {
    await page.goto("about:blank"); await open(page, hash, `?mockfail=${fail}`);
    await expect(page.locator("[data-state=error]").first(), hash).toBeVisible();
    await expect(page.getByRole("button", { name: "Try again" }).first()).toBeVisible();
  }
  await page.goto("about:blank"); await open(page, "p/w12/bill", "?mockslow=1");
  await expect(page.locator("[data-state=loading]")).toBeVisible();
});

test("the site list: places to measure again, for two officers", async ({ page }) => {
  await open(page, "p/w12/site");
  await expect(page.getByRole("heading", { name: "Check at the site" })).toBeVisible();
  const rows = page.locator("tbody tr"), many = await rows.count();
  expect(many).toBeGreaterThan(1);
  await page.getByRole("radio", { name: "Engineer in charge" }).click();
  await expect.poll(() => rows.count()).toBeLessThan(many);
  await expect(page.getByText("It does not say the work was done")).toBeVisible();
  await rows.first().getByRole("link").click();
  await expect(page.locator(".pane img")).toHaveCount(1);
});

test("double-check: the machine's reading is never shown, and nobody checks one number twice", async ({ page }) => {
  await open(page, "spot");
  await expect(page.getByRole("heading", { name: "What is written in the ring?" })).toBeVisible();
  const left = page.getByText(/^\d+ numbers? to double-check$/).first(), before = parseInt((await left.textContent())!, 10);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("alert").filter({ hasText: "Type what you see" })).toBeVisible();
  await page.keyboard.type("0.070"); await page.keyboard.press("Enter");
  await expect(left).toHaveText(new RegExp(`^${before - 1} `));
  await expect(page.getByText(/0 of 41 checked numbers were wrong/)).toBeVisible();
});

test("find anything: a page by its number, a question for the papers", async ({ page }) => {
  await open(page, "p/w12/bill"); await line(page, "w12-2").waitFor();
  await page.keyboard.press("ControlOrMeta+k");
  const box = page.getByRole("combobox"); await expect(box).toBeFocused();
  await box.fill("page 48"); await page.keyboard.press("Enter");
  await expect(page.locator("h1")).toContainText("page 48");
  await page.keyboard.press("ControlOrMeta+k"); await box.fill("Where else is pipe 6897?"); await page.keyboard.press("Enter");
  await expect(page.locator(".hits li")).toHaveCount(3);
});

test("the tape runs from the ink to the sum, and stops apart when the papers do not agree", async ({ page }) => {
  await open(page, "p/w12/bill/w12-8");
  await expect(page.locator('.thread[data-result="hold"] path').first()).toBeAttached();
  await open(page, "p/w12/bill/w12-2");
  await expect(page.locator('.thread[data-result="ask"]')).toBeAttached();
});

test("an installed copy has no pages that advertise it, and a fault in one screen leaves the others usable", async ({ page }) => {
  await open(page, "welcome"); await expect(page.getByRole("link", { name: /Ward 12 storm water drain/ })).toBeVisible();
  await page.goto("about:blank"); await open(page, "p/w12/questions", "?mockodd=questions");                       // an answer of the server nobody foresaw
  await expect(page.locator("[data-state=fault]").first()).toContainText("This screen has a fault");
  await page.getByRole("button", { name: "Back to all bills" }).click(); await expect(page.getByRole("link", { name: /Ward 12 storm water drain/ })).toBeVisible();
});

test("whoever steps from line to line with the keyboard stays on the button", async ({ page }) => {
  await open(page, "p/w12/bill/w12-2"); const next = page.getByRole("button", { name: "Next line" }), before = page.getByRole("button", { name: "Line before" });
  await next.focus(); await page.keyboard.press("Enter"); await expect(page).not.toHaveURL(/bill\/w12-2$/); await expect(next).toBeFocused();
  await before.focus(); await page.keyboard.press("Enter"); await expect(page).toHaveURL(/bill\/w12-2$/); await expect(before).toBeFocused();
});
