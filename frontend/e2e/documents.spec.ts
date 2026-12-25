import { readFile } from "node:fs/promises";
import path from "node:path";

import { expect, test } from "./fixtures";

import { registerAndSignIn } from "./helpers";

const MANUAL = path.join(import.meta.dirname, "files", "zephyr-manual.pdf");

test("upload, process, download and delete a document", async ({ page }) => {
  test.setTimeout(120_000); // the first run may load the search model
  await registerAndSignIn(page);
  await page.goto("/documents");
  await expect(page.getByText("No documents yet")).toBeVisible();

  const input = page.getByLabel("Choose files to upload");
  await input.setInputFiles(MANUAL);
  const row = page.getByRole("row", { name: /zephyr-manual\.pdf/ });
  await expect(row.getByRole("button", { name: "Ask about zephyr-manual.pdf" })).toBeVisible({
    timeout: 90_000,
  });
  await expect(row.getByText("2 pages")).toBeVisible();

  await input.setInputFiles(MANUAL);
  await expect(page.getByText('You already uploaded this file as "zephyr-manual.pdf".')).toBeVisible();
  await page.getByRole("button", { name: "Dismiss zephyr-manual.pdf" }).click();

  // A real type check: this is text with a PDF extension.
  await input.setInputFiles({ name: "fake.pdf", mimeType: "application/pdf", buffer: Buffer.from("hello") });
  await expect(page.getByText("The file's contents don't match its extension.")).toBeVisible();

  const downloading = page.waitForEvent("download");
  await row.getByRole("button", { name: "Download zephyr-manual.pdf" }).click();
  const download = await downloading;
  expect(download.suggestedFilename()).toBe("zephyr-manual.pdf");
  expect(await readFile(await download.path())).toEqual(await readFile(MANUAL));

  await row.getByRole("button", { name: "Delete zephyr-manual.pdf" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Delete" }).click();
  await expect(page.getByText("No documents yet")).toBeVisible();
});

// Uses the real AI model (about 3 requests). Skip with E2E_SKIP_LLM=1.
test("ask about a document and open the cited passage", async ({ page }) => {
  test.skip(!!process.env.E2E_SKIP_LLM, "E2E_SKIP_LLM is set");
  test.setTimeout(180_000);
  await registerAndSignIn(page);
  await page.goto("/documents");
  await page.getByLabel("Choose files to upload").setInputFiles(MANUAL);
  await page.getByRole("button", { name: "Ask about zephyr-manual.pdf" }).click({ timeout: 90_000 });

  const message = page.getByLabel("Message", { exact: true });
  await expect(message).toHaveValue('In my document "zephyr-manual.pdf": ');
  await message.press("End");
  await message.pressSequentially("after how many operating hours is the filter replaced?");
  await page.keyboard.press("Enter");

  // The number is made up, so it can only come from the document.
  const reply = page.getByRole("article", { name: "Assistant reply" });
  await expect(reply).toContainText("420", { timeout: 120_000 });
  await reply.getByRole("button", { name: "Source 1: zephyr-manual.pdf" }).first().click();
  await expect(page.getByRole("region", { name: "Cited passage" })).toContainText(
    "every 420 operating hours",
  );

  await page.reload();
  await expect(reply.getByRole("region", { name: "Sources" })).toContainText("zephyr-manual.pdf");
});
