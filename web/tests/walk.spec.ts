import { expect, test, type Page } from "@playwright/test";

const open = (page: Page, hash = "", query = "") => page.goto(`/${query}#/${hash}`);
const NAME: Record<string, string> = { "clerk@demo": "Clerk", "clerk2@demo": "Second clerk", "engineer@demo": "Engineer" };
const as = async (page: Page, who: string) => { await page.getByRole("button", { name: /^Working as/ }).click(); await page.getByRole("menuitemradio", { name: NAME[who]!, exact: true }).click(); await page.getByRole("button", { name: `Working as ${NAME[who]}` }).waitFor(); };
const part = (page: Page, r: string) => page.getByTestId("money").locator(`[data-part=${r}] dd`);

test("open a project, bill, proof, answer a question, the line changes, export", async ({ page }) => {
  await open(page);
  await page.getByRole("link", { name: /Ward 12 storm water drain/ }).click();
  await expect(page.getByRole("heading", { name: "Papers in this file" })).toBeVisible();
  await expect(page.getByText("Cube test report for 14-11-2026 is not in the file")).toBeVisible();
  await expect(page.getByRole("link", { name: /open page 48/ })).toBeVisible();

  // bill, by keyboard only, in the order of the paper bill
  await page.getByRole("link", { name: "Bill", exact: true }).click();
  const two = page.locator('tr[data-line="w12-2"]');
  await expect(two.locator(".result")).toHaveText("Ask");
  await expect(page.locator("tbody").first()).toContainText("The papers do not agree");
  await page.getByRole("radio", { name: "As on the bill" }).click();
  await page.locator("h1").click();
  await page.keyboard.press("ArrowDown"); await page.keyboard.press("ArrowDown");
  await expect(two.locator("a")).toBeFocused();
  await page.keyboard.press("Enter");

  // proof: the open figure must not show our reading anywhere
  const proof = page.getByTestId("proof-detail");
  await expect(proof).toContainText("A person must look at the ink");
  await expect(page.locator(".mark.open")).toHaveCount(6);
  await expect(proof).not.toContainText("0.070"); await expect(proof).not.toContainText("0.100");
  await expect(page.locator(".pane img")).toHaveCount(2);

  // question, one key
  const held = await part(page, "hold").textContent();
  await proof.getByRole("link", { name: "Answer the question" }).click();
  await expect(page.getByRole("heading", { name: "What depth is written in this row?" })).toBeVisible();
  await page.keyboard.press("1");
  const outcome = page.getByTestId("outcome");
  await expect(outcome).toContainText("This settled 6 figures");
  await expect(outcome.locator(".change .result")).toHaveText(["Ask", "Hold"]);
  await expect(part(page, "hold")).not.toHaveText(held!);
  await expect(part(page, "hold")).toHaveText("89,793.08");

  // the line changed
  await page.getByRole("link", { name: "Bill", exact: true }).click();
  await expect(two.locator(".result")).toHaveText("Hold");
  await expect(two).toContainText("26,049.60");

  // export
  await page.getByRole("link", { name: "Send out" }).click();
  await expect(page.frameLocator("#note").getByText("Quantity was worked out with the wrong depth")).toBeVisible();
  await page.getByRole("tab", { name: "Excel workbook" }).click();
  const [file] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Save the Excel file" }).click()]);
  expect(file.suggestedFilename()).toMatch(/\.xlsx$/);
  if (process.env.KEEP_XLSX) await file.saveAs(process.env.KEEP_XLSX);
  await page.getByRole("link", { name: "Record" }).click();
  await expect(page.locator(".record li").first()).toContainText("sent out");
});

test("typed answers: Enter saves, a wrong answer goes to a second person, ? means can't read", async ({ page }) => {
  await open(page, "p/w12/questions");
  await expect(page.getByRole("heading", { name: "What depth is written in this row?" })).toBeVisible();
  await page.keyboard.press("1");
  const input = page.getByLabel("What you see in the ink");
  await expect(input).toBeFocused(); await expect(input).toHaveValue("");
  await page.keyboard.press("Enter");
  await expect(page.getByText("Write what you see, or press ?")).toBeVisible();
  await page.keyboard.type("6839"); await page.keyboard.press("Enter");
  await expect(page.getByTestId("outcome")).toContainText("A second person will be asked");
  await expect(page.locator(".queue li")).toHaveCount(2);
  await expect(page.locator(".crop")).toHaveAttribute("src", /q-pipe52/);
  await expect(input).toBeFocused();
  await page.keyboard.press("?");
  await expect(page.getByTestId("outcome")).toContainText("Marked as can't read");
  await expect(page.locator(".queue li")).toHaveCount(1);
  await as(page, "engineer@demo");
  await expect(page.locator(".queue li")).toHaveCount(2);
  await input.fill("22.00"); await page.keyboard.press("Enter");
  await expect(page.getByText("Please read it fresh")).toBeVisible();
  await expect(page.locator("main")).not.toContainText("6839");
});

test("an engineer holds a line, and accepts one only with a reason", async ({ page }) => {
  await open(page, "p/w12/bill/w12-8");
  await expect(page.getByText("An engineer decides money")).toBeVisible();
  await as(page, "engineer@demo");
  await page.getByRole("button", { name: /^Hold Rs 7,565\.25/ }).waitFor();
  await page.locator("h1").click(); await page.keyboard.press("h");
  await expect(page.locator(".decide")).toContainText("Held by engineer@demo");
  await page.keyboard.press("[");
  await expect(page.locator("h1")).toContainText("DI K9 pipe 150 mm, supply");
  await page.keyboard.press("a");
  await page.getByRole("button", { name: "Accept with this reason" }).click();
  await expect(page.getByText("Write a reason.")).toBeVisible();
  await page.getByRole("textbox").fill("Invoice seen at site office"); await page.getByRole("button", { name: "Accept with this reason" }).click();
  await expect(page.locator(".decide")).toContainText("Accepted by engineer@demo. Reason: Invoice seen at site office");
  await page.keyboard.press("Escape");
  await expect(page.locator('tr[data-line="w12-7"] a')).toBeFocused();
  await expect(page.locator('tr[data-line="w12-7"]')).toContainText("Accepted");
});

test("ask for a total: the figure, what is proven, and every row behind it", async ({ page }) => {
  await open(page, "p/w12/ask");
  await page.getByLabel("Your question").fill("What is the total amount of the bill?"); await page.keyboard.press("Enter");
  await expect(page.getByTestId("worked")).toContainText("Rs ");
  const answer = page.getByTestId("answer"); await expect(answer).toContainText("proven");
  await answer.getByRole("button", { name: /^Item 2,/ }).click(); await expect(answer.locator('li[data-on="true"]')).toContainText("Item 2,");
});

test("ask the file: boxed quotes, or not found", async ({ page }) => {
  await open(page, "p/w12/ask");
  const box = page.getByLabel("Your question");
  await box.fill("Where else is pipe 6897?"); await box.press("Enter");
  await expect(page.locator(".hits li")).toHaveCount(3);
  await expect(page.locator(".mark[data-on=true]")).toBeVisible();
  await box.fill("Where is pipe 9999?"); await box.press("Enter");
  await expect(page.getByTestId("answer")).toContainText("Not found in this file.");
});

test("a new project: paper missing, then files are added", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "New file" }).click();
  await page.getByLabel("Name of work").fill("Ward 7 footpath"); await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Drop the whole pile here" })).toBeVisible();
  await page.getByRole("link", { name: "Bill", exact: true }).click();
  await expect(page.getByRole("heading", { name: "The bill to check is not in this file" })).toBeVisible();
  await page.getByRole("link", { name: "Send out" }).click();
  await expect(page.getByRole("heading", { name: "Nothing to send yet" })).toBeVisible();
  await page.getByRole("link", { name: "Papers", exact: true }).click();
  await page.getByTestId("files").setInputFiles([{ name: "agreement.pdf", mimeType: "application/pdf", buffer: Buffer.from("x") }]);
  await expect(page.getByRole("heading", { name: "Reading the papers" })).toBeVisible();
  await expect(page.getByText("agreement.pdf")).toBeVisible();
  await expect(page.getByText("Paper missing").first()).toBeVisible();
});

test("every screen has an error and a loading state", async ({ page }) => {
  for (const [fail, hash] of [["projects", ""], ["bill", "p/w12/bill"], ["lines", "p/w12/bill/w12-8"], ["questions", "p/w12/questions"], ["note", "p/w12/send"], ["record", "p/w12/record"], ["release", "release"]]) {
    await open(page, hash, `?mockfail=${fail}`);
    await expect(page.locator("[data-state=error]"), hash).toBeVisible();
    await expect(page.getByRole("button", { name: "Try again" })).toBeVisible();
  }
  await open(page, "p/w12/bill", "?mockslow=1");
  await expect(page.locator("[data-state=loading]")).toBeVisible();
});

test("the site list: rows to measure again, for two officers", async ({ page }) => {
  await open(page, "p/w12/site");
  await expect(page.getByRole("heading", { name: "Measure again at the site" })).toBeVisible();
  const rows = page.locator("tbody tr"), many = await rows.count();
  expect(many).toBeGreaterThan(1);
  await page.getByRole("radio", { name: "Engineer in charge" }).click();
  expect(await rows.count()).toBeLessThan(many);
  await expect(page.getByText("It does not say the work was done")).toBeVisible();
  await rows.first().getByRole("link").click();
  await expect(page.locator(".pane img")).toHaveCount(1);
});

test("spot check: the machine's reading is never shown, and nobody checks one figure twice", async ({ page }) => {
  await open(page, "spot");
  await expect(page.getByRole("heading", { name: "What is written in this box?" })).toBeVisible();
  const left = page.getByText(/figures? waiting for you/), before = parseInt((await left.textContent())!, 10);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("alert").filter({ hasText: "Write what you see" })).toBeVisible();
  await page.keyboard.type("0.070"); await page.keyboard.press("Enter");
  await expect(left).toHaveText(new RegExp(`^${before - 1} `));
  await expect(page.getByText(/0 of 41 checked figures were wrong/)).toBeVisible();
});

test("find anything: a line by its words, a question for the file", async ({ page }) => {
  await open(page, "p/w12/bill"); await page.locator('tr[data-line="w12-2"]').waitFor();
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
