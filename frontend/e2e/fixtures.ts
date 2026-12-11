import { expect, test as base } from "@playwright/test";

/**
 * Every test fails if the page throws an uncaught error or the browser blocks
 * something under the production Content-Security-Policy.
 */
export const test = base.extend<{ pageHealth: void }>({
  pageHealth: [
    async ({ page }, use) => {
      const problems: string[] = [];
      page.on("pageerror", (error) => problems.push(`Uncaught error: ${error.message}`));
      page.on("console", (message) => {
        const text = message.text();
        if (
          message.type() === "error" &&
          /Content Security Policy|Refused to (load|execute|apply|connect)/i.test(text)
        ) {
          problems.push(`CSP violation: ${text}`);
        }
      });
      await use();
      expect(problems, problems.join("\n")).toEqual([]);
    },
    { auto: true },
  ],
});

export { expect };
