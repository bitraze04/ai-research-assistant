import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, expect, it } from "vitest";

import { tokenStore } from "@/lib/auth/token-store";
import { renderApp } from "@/test/render";
import { apiError, server, testUser } from "@/test/server";

beforeEach(() => {
  tokenStore.set("tok-abc", 3600);
  server.use(
    http.get("*/api/v1/auth/me", () => HttpResponse.json(testUser)),
    http.get("*/api/v1/usage", () => apiError(503, "unavailable", "Not in this test.")),
  );
});

it("creates a key, shows it once with instructions, and removes it", async () => {
  server.use(
    http.post("*/api/v1/mcp/key", () =>
      HttpResponse.json({ key: "rka_test", created_at: "2026-12-25T10:00:00Z" }, { status: 201 }),
    ),
    http.delete("*/api/v1/mcp/key", () => new HttpResponse(null, { status: 204 })),
  );
  const user = userEvent.setup();
  renderApp("/settings");
  const section = await screen.findByRole("region", { name: "Connect AI apps" });

  await user.click(await within(section).findByRole("button", { name: "Create key" }));
  expect(await within(section).findByText("rka_test")).toBeInTheDocument();
  expect(
    within(section).getByText(/^claude mcp add .*\/api\/v1\/mcp .*Bearer rka_test"$/),
  ).toBeInTheDocument();
  expect(within(section).getByRole("button", { name: "Replace key" })).toBeInTheDocument();

  await user.click(within(section).getByRole("button", { name: "Remove key" }));
  expect(await within(section).findByText("You don't have a key yet.")).toBeInTheDocument();
  expect(within(section).queryByText("rka_test")).not.toBeInTheDocument();
});

it("reports a failure", async () => {
  server.use(http.post("*/api/v1/mcp/key", () => apiError(500, "internal_error", "It broke.")));
  const user = userEvent.setup();
  renderApp("/settings");
  await user.click(await screen.findByRole("button", { name: "Create key" }));
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  expect(screen.getByText("You don't have a key yet.")).toBeInTheDocument();
});

it("never claims a key was removed when it wasn't", async () => {
  server.use(
    http.get("*/api/v1/mcp/key", () => HttpResponse.json({ created_at: "2026-12-25T10:00:00Z" })),
    http.delete("*/api/v1/mcp/key", () => apiError(500, "internal_error", "It broke.")),
  );
  const user = userEvent.setup();
  renderApp("/settings");
  await user.click(await screen.findByRole("button", { name: "Remove key" }));
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  expect(screen.getByText(/^Key created on/)).toBeInTheDocument();
});
