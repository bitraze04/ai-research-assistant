import { expect, test } from "./fixtures";

import { registerAndSignIn } from "./helpers";

// Runs in the "mobile" project (Pixel 7 viewport).
test("mobile: navigation lives in a drawer", async ({ page }) => {
  await registerAndSignIn(page);
  await expect(page.getByRole("navigation", { name: "Conversations" })).toBeHidden();

  await page.getByRole("button", { name: "Open navigation" }).click();
  const drawer = page.getByRole("dialog", { name: "Navigation" });
  await expect(drawer).toBeVisible();
  await drawer.getByRole("link", { name: "Documents" }).click();
  await expect(page).toHaveURL(/\/documents$/);
  await expect(drawer).toBeHidden();

  // No horizontal scrolling at phone width.
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});
