import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import type { Citation } from "@/lib/api/types";
import { tokenStore } from "@/lib/auth/token-store";
import { createChatBackend } from "@/test/chat-backend";
import { renderApp } from "@/test/render";
import { server, testUser } from "@/test/server";

import { textWithSources } from "./citations";
import { Markdown } from "./components/markdown";

const cite = (marker: number, extra: Partial<Citation> = {}): Citation => ({
  marker,
  document_id: "00000000-0000-4000-8000-000000000001",
  filename: `file-${marker}.pdf`,
  heading: null,
  page_start: 4,
  page_end: 5,
  snippet: `Passage ${marker}`,
  ...extra,
});

describe("citations in Markdown", () => {
  it("turns markers into buttons, except in code or without a source", () => {
    render(<Markdown content={"**Yes** [S1][S2]. Unknown [S9]. `x[S1]`"} citations={[cite(1), cite(2)]} />);
    expect(screen.getAllByRole("button").map((b) => b.textContent)).toEqual(["1", "2"]);
    expect(screen.getByText(/Unknown \[S9\]/)).toBeInTheDocument();
    expect(screen.getByText("x[S1]").tagName).toBe("CODE");
  });

  it("copies with a list of sources", () => {
    expect(textWithSources("Yes [S1].", [cite(1, { heading: "Rules", page_end: 4 })])).toBe(
      "Yes [1].\n\nSources:\n[1] file-1.pdf, page 4 · Rules",
    );
    expect(textWithSources("Plain", [])).toBe("Plain");
  });
});

it("a cited reply lists its sources and opens the passage", async () => {
  tokenStore.set("tok-abc", 3600);
  server.use(http.get("*/api/v1/auth/me", () => HttpResponse.json(testUser)));
  const backend = createChatBackend();
  backend.nextAsk({
    reply: "Thirty days [S1], see also [S2].",
    toolCalls: [{ name: "search_documents", ok: true, error_code: null, latency_ms: 5 }],
    citations: [cite(1), cite(2, { document_id: null, snippet: "" })],
  });
  const user = userEvent.setup();
  renderApp("/");
  await user.type(await screen.findByRole("textbox", { name: "Message" }), "Refunds?{Enter}");

  const reply = await screen.findByRole("article", { name: "Assistant reply" });
  expect(within(reply).getByText("Searched your documents")).toBeInTheDocument();
  const sources = within(reply).getByRole("region", { name: "Sources" });
  expect(within(sources).getAllByRole("listitem")).toHaveLength(2);
  expect(within(sources).getAllByText("pages 4–5")).toHaveLength(2);

  await user.click(within(reply).getByRole("button", { name: "Source 1: file-1.pdf" }));
  expect(await screen.findByText("Passage 1")).toBeInTheDocument();
  await user.keyboard("{Escape}");
  await user.click(within(reply).getByRole("button", { name: "Source 2: file-2.pdf" }));
  expect(await screen.findByText(/This document was deleted/)).toBeInTheDocument();
});
