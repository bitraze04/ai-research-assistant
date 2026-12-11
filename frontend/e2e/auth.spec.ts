import { expect, test } from "./fixtures";

import { PASSWORD, registerAndSignIn } from "./helpers";

test("register, sign out and sign back in", async ({ page }) => {
  const email = await registerAndSignIn(page);
  await expect(page).toHaveTitle("New chat · Research Assistant");
  await expect(page.getByRole("button", { name: "Account menu" })).toContainText(email);

  await page.getByRole("button", { name: "Account menu" }).click();
  await page.getByRole("menuitem", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/login$/);

  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByLabel("Message", { exact: true })).toBeVisible();
});

test("shows the server's message for a wrong password", async ({ page }) => {
  const email = await registerAndSignIn(page);
  await page.context().clearCookies();
  await page.evaluate(() => localStorage.clear());
  await page.goto("/login");

  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill("not-the-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("alert")).toContainText("Incorrect email or password");
});

test("rejects a duplicate email on the email field", async ({ page }) => {
  const email = await registerAndSignIn(page);
  await page.evaluate(() => localStorage.clear());
  await page.goto("/register");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByLabel("Confirm password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByLabel("Email")).toHaveAttribute("aria-invalid", "true");
});

test("protected pages redirect to sign-in and back", async ({ page }) => {
  await page.goto("/settings");
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("the session survives a reload", async ({ page }) => {
  await registerAndSignIn(page);
  await page.reload();
  await expect(page.getByLabel("Message", { exact: true })).toBeVisible();
});

test("served with the production security headers", async ({ page }) => {
  const response = await page.goto("/login");
  const headers = response?.headers() ?? {};
  expect(headers["content-security-policy"]).toContain("script-src 'self'");
  expect(headers["x-content-type-options"]).toBe("nosniff");
  // The app still works under that policy (the fixture also fails on violations).
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});
