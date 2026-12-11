import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it } from "vitest";

import type { UsageSummary } from "@/lib/api/types";
import { formatCompact, formatInteger, formatUsd } from "@/lib/format";
import { tokenStore } from "@/lib/auth/token-store";
import { renderApp } from "@/test/render";
import { server, testUser } from "@/test/server";

const usage: UsageSummary = {
  requests: 42,
  failed_requests: 3,
  input_tokens: 128_400,
  output_tokens: 9_210,
  estimated_cost_usd: "0",
  by_model: [
    {
      model: "openai/gpt-oss-120b",
      requests: 42,
      failed_requests: 3,
      input_tokens: 128_400,
      output_tokens: 9_210,
      estimated_cost_usd: "0",
      avg_latency_ms: 1840,
    },
  ],
  tools: [{ tool: "list_documents", calls: 5, failed_calls: 1, avg_latency_ms: 4 }],
};

beforeEach(() => {
  tokenStore.set("tok-abc", 3600);
  server.use(http.get("*/api/v1/auth/me", () => HttpResponse.json(testUser)));
});

describe("settings page", () => {
  it("shows the account and real usage figures", async () => {
    server.use(http.get("*/api/v1/usage", () => HttpResponse.json(usage)));
    renderApp("/settings");

    const account = await screen.findByRole("region", { name: "Account" });
    expect(within(account).getByText(testUser.email)).toBeInTheDocument();

    const section = screen.getByRole("region", { name: "Usage" });
    const requestsTile = (await within(section).findByText("Requests", { selector: "dt" })).parentElement!;
    expect(within(requestsTile).getByText("42")).toBeInTheDocument();
    expect(within(section).getByText("3 failed")).toBeInTheDocument();
    // Compact display, exact value on hover and for screen readers.
    // (Formats follow the reader's locale, e.g. 1,28,400 / 1.3L in en-IN.)
    const exact = formatInteger(128_400);
    expect(section.querySelector(`dd[title="${exact}"]`)).toHaveTextContent(
      `${formatCompact(128_400)} (${exact})`,
    );
    expect(within(section).getAllByText(formatInteger(9_210)).length).toBeGreaterThan(0);
    // Free tier: cost is $0 and the page says why.
    expect(within(section).getByText("No prices set on the server")).toBeInTheDocument();
    expect(within(section).getByRole("table", { name: "By model" })).toHaveTextContent("openai/gpt-oss-120b");
    expect(within(section).getByRole("table", { name: "Tools used by the assistant" })).toHaveTextContent(
      "Looked up your documents",
    );
  });

  it("formats small costs without rounding them to zero", async () => {
    server.use(
      http.get("*/api/v1/usage", () => HttpResponse.json({ ...usage, estimated_cost_usd: "0.003120" })),
    );
    renderApp("/settings");
    expect(formatUsd("0.003120")).toMatch(/0\.0031/);
    expect(await screen.findByText(formatUsd("0.003120"))).toBeInTheDocument();
    expect(screen.queryByText("No prices set on the server")).not.toBeInTheDocument();
  });

  it("has an empty state before any usage", async () => {
    server.use(
      http.get("*/api/v1/usage", () =>
        HttpResponse.json({
          ...usage,
          requests: 0,
          failed_requests: 0,
          input_tokens: 0,
          output_tokens: 0,
          by_model: [],
          tools: [],
        }),
      ),
    );
    renderApp("/settings");
    expect(await screen.findByText(/No usage yet/)).toBeInTheDocument();
  });

  it("changes the theme", async () => {
    server.use(http.get("*/api/v1/usage", () => HttpResponse.json(usage)));
    const user = userEvent.setup();
    renderApp("/settings");
    await user.click(await screen.findByRole("radio", { name: "Dark" }));
    expect(screen.getByRole("radio", { name: "Dark" })).toBeChecked();
    expect(document.documentElement).toHaveClass("dark");
    expect(localStorage.getItem("ra.theme")).toBe("dark");
  });

  it("signs out", async () => {
    server.use(http.get("*/api/v1/usage", () => HttpResponse.json(usage)));
    const user = userEvent.setup();
    const { router } = renderApp("/settings");
    const session = await screen.findByRole("region", { name: "Session" });
    await user.click(within(session).getByRole("button", { name: "Sign out" }));
    await waitFor(() => expect(router.state.location.pathname).toBe("/login"));
    expect(tokenStore.getToken()).toBeNull();
  });
});
