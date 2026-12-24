import { expect, test } from "@playwright/test";

// Needs a server started with MILAAN_AUTH=token and a person whose code is in SIGNIN_CODE.
const code = process.env.SIGNIN_CODE;
test.skip(!code, "Set SIGNIN_CODE.");

test("a wrong code is refused, the right one opens the projects, signing out closes them", async ({ page }) => {
  await page.goto("/");
  const box = page.getByLabel("Access code");
  await box.fill("not-a-code");
  await box.press("Enter");
  await expect(page.getByRole("alert")).not.toBeEmpty();
  await box.fill(code!);
  await box.press("Enter");
  const out = page.getByRole("button", { name: /sign out/ });
  await expect(out).toBeVisible();
  await expect(box).toHaveCount(0);
  await page.reload();
  await expect(out).toBeVisible();
  await out.click();
  await expect(box).toBeVisible();
  expect(await page.context().cookies()).toEqual([]);
});
