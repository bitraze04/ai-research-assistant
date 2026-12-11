import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";

import { expect, test } from "./fixtures";

import { registerAndSignIn } from "./helpers";

/** Fails on serious or critical WCAG 2.x A/AA problems, listing each one. */
async function expectAccessible(page: Page, label: string) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const problems = results.violations
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .map(
      (v) => `${v.id} (${v.impact}): ${v.help}\n    ${v.nodes.map((n) => n.target.join(" ")).join("\n    ")}`,
    );
  expect(problems, `${label}\n  ${problems.join("\n  ")}`).toEqual([]);
}

for (const theme of ["light", "dark"] as const) {
  test.describe(`${theme} theme`, () => {
    test.use({ colorScheme: theme });

    test("sign-in and registration pages", async ({ page }) => {
      await page.goto("/login");
      await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
      await expectAccessible(page, `login (${theme})`);
      await page.goto("/register");
      await expect(page.getByRole("heading", { name: "Create your account" })).toBeVisible();
      await expectAccessible(page, `register (${theme})`);
    });

    test("workspace pages", async ({ page }) => {
      await registerAndSignIn(page);
      await expectAccessible(page, `new chat (${theme})`);
      for (const [path, heading] of [
        ["/documents", "Documents"],
        ["/settings", "Settings"],
      ] as const) {
        await page.goto(path);
        await expect(page.getByRole("heading", { name: heading, exact: true })).toBeVisible();
        await expectAccessible(page, `${path} (${theme})`);
      }
    });
  });
}
