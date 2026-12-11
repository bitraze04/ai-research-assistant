import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it } from "vitest";

import { tokenStore } from "@/lib/auth/token-store";
import { createChatBackend, storedSession } from "@/test/chat-backend";
import { renderApp } from "@/test/render";
import { server, testUser } from "@/test/server";

const S1 = "11111111-1111-4111-8111-111111111111";
const S2 = "22222222-2222-4222-8222-222222222222";
const daysAgo = (n: number) => new Date(Date.now() - n * 86_400_000).toISOString();

beforeEach(() => {
  tokenStore.set("tok-abc", 3600);
  server.use(http.get("*/api/v1/auth/me", () => HttpResponse.json(testUser)));
});

const sidebar = () => screen.getByRole("navigation", { name: "Conversations" });

describe("conversation list", () => {
  it("shows an empty state for new accounts", async () => {
    createChatBackend();
    renderApp("/");
    expect(await screen.findByText(/No conversations yet/)).toBeInTheDocument();
  });

  it("groups conversations by recency", async () => {
    createChatBackend([
      storedSession({ id: S1, title: "Protein folding", updated_at: daysAgo(0) }),
      storedSession({ id: S2, title: "Tax law basics", updated_at: daysAgo(40) }),
    ]);
    renderApp("/");
    const today = await screen.findByRole("region", { name: "Today" });
    expect(within(today).getByRole("link", { name: "Protein folding" })).toHaveAttribute("href", `/c/${S1}`);
    expect(
      within(screen.getByRole("region", { name: "Older" })).getByText("Tax law basics"),
    ).toBeInTheDocument();
  });
});

describe("chatting", () => {
  it("starts a conversation on first send and shows the reply", async () => {
    const backend = createChatBackend();
    backend.nextAsk({
      reply: "Here is **bold** text.\n\n- one\n- two",
      title: "Greeting",
      toolCalls: [{ name: "list_documents", ok: true, error_code: null, latency_ms: 3 }],
    });
    const release = backend.holdAsks();
    const user = userEvent.setup();
    const { router } = renderApp("/");

    await user.type(await screen.findByLabelText("Message"), "Hello there{Enter}");

    // While waiting: the question is shown, sending is blocked.
    await waitFor(() => expect(router.state.location.pathname).toMatch(/^\/c\//));
    expect(await screen.findByText("Hello there")).toBeInTheDocument();
    expect(screen.getByText("Thinking…")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send message" })).toBeDisabled();

    release();
    const reply = await screen.findByRole("article", { name: "Assistant reply" });
    expect(within(reply).getByText("bold").tagName).toBe("STRONG");
    expect(reply.querySelectorAll(".markdown li")).toHaveLength(2);
    expect(within(reply).getByText("Looked up your documents")).toBeInTheDocument();
    expect(screen.queryByText("Thinking…")).not.toBeInTheDocument();

    // The auto-generated title reaches the header and the sidebar.
    expect(await screen.findByRole("heading", { name: "Greeting" })).toBeInTheDocument();
    expect(within(sidebar()).getByRole("link", { name: "Greeting" })).toBeInTheDocument();
    expect(backend.sessions.size).toBe(1);
  });

  it("Shift+Enter adds a new line instead of sending", async () => {
    createChatBackend();
    const user = userEvent.setup();
    renderApp("/");
    const box = await screen.findByLabelText("Message");
    await user.type(box, "line one{Shift>}{Enter}{/Shift}line two");
    expect(box).toHaveValue("line one\nline two");
  });

  it("keeps a failed question so it can be retried", async () => {
    const backend = createChatBackend([storedSession({ id: S1, title: "Research" })]);
    backend.nextAsk({
      status: 503,
      code: "llm_unavailable",
      message: "The AI service is temporarily unavailable.",
    });
    backend.nextAsk({ reply: "Recovered answer." });
    const user = userEvent.setup();
    renderApp(`/c/${S1}`);

    await user.type(await screen.findByLabelText("Message"), "What is CRISPR?{Enter}");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("The AI service is temporarily unavailable.");
    expect(backend.sessions.get(S1)!.messages).toHaveLength(0); // nothing stored

    await user.click(within(alert).getByRole("button", { name: "Retry" }));
    expect(await screen.findByText("Recovered answer.")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("counts down before allowing a retry after a rate limit", async () => {
    const backend = createChatBackend([storedSession({ id: S1, title: "Research" })]);
    backend.nextAsk({ status: 429, code: "llm_rate_limited", message: "Too many requests.", retryAfter: 30 });
    const user = userEvent.setup();
    renderApp(`/c/${S1}`);
    await user.type(await screen.findByLabelText("Message"), "Hi{Enter}");
    expect(await screen.findByRole("button", { name: /Retry in 30s/ })).toBeDisabled();
  });

  it("puts a failed question back in the composer to edit", async () => {
    const backend = createChatBackend([storedSession({ id: S1, title: "Research" })]);
    backend.nextAsk({ status: 502, code: "llm_bad_response", message: "Bad response." });
    const user = userEvent.setup();
    renderApp(`/c/${S1}`);
    await user.type(await screen.findByLabelText("Message"), "Typo questoin{Enter}");
    await user.click(await screen.findByRole("button", { name: "Edit" }));
    expect(screen.getByLabelText("Message")).toHaveValue("Typo questoin");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("never renders model HTML or script links", async () => {
    createChatBackend([
      storedSession({
        id: S1,
        title: "Safety",
        messages: [
          {
            id: 1,
            session_id: S1,
            role: "assistant",
            content:
              'Hi <img src=x onerror="alert(1)"> <b>raw</b> [click](javascript:alert(1)) [ok](https://example.com)',
            created_at: daysAgo(0),
            tool_calls: [],
          },
        ],
      }),
    ]);
    renderApp(`/c/${S1}`);
    const reply = await screen.findByRole("article", { name: "Assistant reply" });
    expect(reply.querySelector("img, b, script")).toBeNull();
    expect(within(reply).getByText("click").getAttribute("href") ?? "").not.toMatch(/javascript/i);
    const safe = within(reply).getByRole("link", { name: "ok" });
    expect(safe).toHaveAttribute("href", "https://example.com");
    expect(safe).toHaveAttribute("rel", expect.stringContaining("noopener"));
  });

  it("shows a not-found state for a missing conversation", async () => {
    createChatBackend();
    renderApp(`/c/${S1}`);
    expect(await screen.findByRole("heading", { name: "Conversation not found" })).toBeInTheDocument();
  });
});

describe("managing conversations", () => {
  it("renames from the conversation header", async () => {
    const backend = createChatBackend([storedSession({ id: S1, title: "Old title" })]);
    const user = userEvent.setup();
    renderApp(`/c/${S1}`);
    await user.click(await screen.findByRole("button", { name: "Conversation options" }));
    await user.click(await screen.findByRole("menuitem", { name: "Rename" }));
    const input = screen.getByRole("textbox", { name: "Conversation title" });
    await user.clear(input);
    await user.type(input, "New title{Enter}");
    expect(await screen.findByRole("heading", { name: "New title" })).toBeInTheDocument();
    await waitFor(() => expect(backend.sessions.get(S1)!.title).toBe("New title"));
    expect(within(sidebar()).getByRole("link", { name: "New title" })).toBeInTheDocument();
  });

  it("deletes after confirmation and leaves the deleted conversation", async () => {
    const backend = createChatBackend([storedSession({ id: S1, title: "Doomed" })]);
    const user = userEvent.setup();
    const { router } = renderApp(`/c/${S1}`);
    await user.click(await screen.findByRole("button", { name: "Options for Doomed" }));
    await user.click(await screen.findByRole("menuitem", { name: "Delete" }));
    const dialog = await screen.findByRole("alertdialog", { name: "Delete conversation?" });
    await user.click(within(dialog).getByRole("button", { name: "Delete" }));

    await waitFor(() => expect(router.state.location.pathname).toBe("/"));
    expect(backend.sessions.size).toBe(0);
    expect(within(sidebar()).queryByText("Doomed")).not.toBeInTheDocument();
  });

  it("cancelling the confirmation keeps the conversation", async () => {
    const backend = createChatBackend([storedSession({ id: S1, title: "Keep me" })]);
    const user = userEvent.setup();
    renderApp("/");
    await user.click(await screen.findByRole("button", { name: "Options for Keep me" }));
    await user.click(await screen.findByRole("menuitem", { name: "Delete" }));
    await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Cancel" }));
    expect(backend.sessions.size).toBe(1);
  });
});
