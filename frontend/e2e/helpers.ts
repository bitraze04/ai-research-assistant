import { randomUUID } from "node:crypto";

import { expect, type Page } from "@playwright/test";

export const PASSWORD = "e2e-correct-horse-1";

/** A fresh address the cleanup script will remove (e2e-…@example.com). */
export function uniqueEmail(): string {
  return `e2e-${randomUUID().slice(0, 12)}@example.com`;
}

/** Create an account through the UI and land in the workspace. */
export async function registerAndSignIn(page: Page, email = uniqueEmail()): Promise<string> {
  await page.goto("/register");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByLabel("Confirm password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByLabel("Message", { exact: true })).toBeVisible();
  return email;
}

export const modifier = process.platform === "darwin" ? "Meta" : "Control";
