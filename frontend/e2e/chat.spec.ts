import { expect, test } from "./fixtures";

import { registerAndSignIn } from "./helpers";

// Uses the real AI model (about 2 requests). Skip with E2E_SKIP_LLM=1.
test("ask a question, get a titled conversation, rename and delete it", async ({ page }) => {
  test.skip(!!process.env.E2E_SKIP_LLM, "E2E_SKIP_LLM is set");
  test.setTimeout(120_000);
  await registerAndSignIn(page);

  await page.getByLabel("Message", { exact: true }).fill("In one short sentence: what is photosynthesis?");
  await page.keyboard.press("Enter");

  await expect(page).toHaveURL(/\/c\/[0-9a-f-]{36}$/);
  await expect(page.getByText("In one short sentence: what is photosynthesis?")).toBeVisible();
  const reply = page.getByRole("article", { name: "Assistant reply" });
  await expect(reply).toBeVisible({ timeout: 90_000 });
  await expect(reply).not.toBeEmpty();

  // The backend generates a title after the first reply.
  const heading = page.getByRole("main").getByRole("heading", { level: 1 });
  await expect(heading).not.toHaveText("New conversation", { timeout: 15_000 });
  const title = (await heading.textContent()) ?? "";
  await expect(
    page.getByRole("navigation", { name: "Conversations" }).getByRole("link", { name: title }),
  ).toBeVisible();

  // Survives a reload: it was really stored.
  await page.reload();
  await expect(page.getByRole("article", { name: "Assistant reply" })).toBeVisible();

  await page.getByRole("button", { name: "Conversation options" }).click();
  await page.getByRole("menuitem", { name: "Rename" }).click();
  await page.getByRole("textbox", { name: "Conversation title" }).fill("Plant biology");
  await page.keyboard.press("Enter");
  await expect(heading).toHaveText("Plant biology");

  await page.getByRole("button", { name: "Conversation options" }).click();
  await page.getByRole("menuitem", { name: "Delete" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Delete" }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByText("No conversations yet")).toBeVisible();
});

test("opening a missing conversation shows not found", async ({ page }) => {
  await registerAndSignIn(page);
  await page.goto("/c/00000000-0000-4000-8000-000000000000");
  await expect(page.getByRole("heading", { name: "Conversation not found" })).toBeVisible();
});
