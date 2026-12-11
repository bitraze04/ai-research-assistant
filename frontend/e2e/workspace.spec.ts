import { expect, test } from "./fixtures";

import { modifier, registerAndSignIn } from "./helpers";

test("command menu navigates and lists shortcuts", async ({ page }) => {
  await registerAndSignIn(page);
  await page.locator("body").click({ position: { x: 5, y: 5 } }); // focus outside the message box

  await page.keyboard.press(`${modifier}+k`);
  const menu = page.getByRole("dialog", { name: "Command menu" });
  await expect(menu).toBeVisible();
  await menu.getByRole("combobox").fill("docu");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/documents$/);
  await expect(page.getByText("No documents yet")).toBeVisible();

  await page.locator("body").click({ position: { x: 5, y: 5 } });
  await page.keyboard.press("?");
  await expect(page.getByRole("dialog", { name: "Keyboard shortcuts" })).toBeVisible();
});

test("settings shows real usage and the theme persists", async ({ page }) => {
  await registerAndSignIn(page);
  await page.getByRole("link", { name: "Settings" }).click();
  await expect(page).toHaveTitle("Settings · Research Assistant");
  await expect(page.getByText(/No usage yet/)).toBeVisible();

  await page.getByText("Dark", { exact: true }).click();
  await expect(page.locator("html")).toHaveClass(/dark/);
  await page.reload();
  await expect(page.locator("html")).toHaveClass(/dark/);
});

test("sidebar collapses and reopens", async ({ page }) => {
  await registerAndSignIn(page);
  await page.getByRole("button", { name: "Close sidebar" }).click();
  await expect(page.getByRole("navigation", { name: "Conversations" })).toBeHidden();
  await page.getByRole("button", { name: "Open sidebar" }).click();
  await expect(page.getByRole("navigation", { name: "Conversations" })).toBeVisible();
});
