import { act, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { isTypingTarget } from "@/lib/keyboard";
import { tokenStore } from "@/lib/auth/token-store";
import { createChatBackend, storedSession } from "@/test/chat-backend";
import { renderApp } from "@/test/render";
import { server, testUser } from "@/test/server";

const S1 = "11111111-1111-4111-8111-111111111111";
const S2 = "22222222-2222-4222-8222-222222222222";

beforeEach(() => {
  tokenStore.set("tok-abc", 3600);
  server.use(
    http.get("*/api/v1/auth/me", () => HttpResponse.json(testUser)),
    http.get("*/api/v1/documents", () => HttpResponse.json([])),
  );
});

describe("command menu", () => {
  it("opens with Ctrl+K and jumps to a conversation by title", async () => {
    createChatBackend([
      storedSession({ id: S1, title: "Protein folding" }),
      storedSession({ id: S2, title: "Tax law basics" }),
    ]);
    const user = userEvent.setup();
    const { router } = renderApp("/");
    await screen.findByRole("link", { name: "Protein folding" }); // sidebar loaded

    await user.keyboard("{Control>}k{/Control}");
    const dialog = await screen.findByRole("dialog", { name: "Command menu" });
    await user.type(within(dialog).getByRole("combobox"), "tax");
    expect(within(dialog).queryByText("Protein folding")).not.toBeInTheDocument();
    await user.keyboard("{Enter}");

    await waitFor(() => expect(router.state.location.pathname).toBe(`/c/${S2}`));
    expect(screen.queryByRole("dialog", { name: "Command menu" })).not.toBeInTheDocument();
  });

  it("opens from the sidebar Search button and runs actions", async () => {
    createChatBackend();
    const user = userEvent.setup();
    const { router } = renderApp("/");
    await user.click(await screen.findByRole("button", { name: "Search" }));
    const dialog = await screen.findByRole("dialog", { name: "Command menu" });
    await user.click(within(dialog).getByRole("option", { name: "Documents" }));
    await waitFor(() => expect(router.state.location.pathname).toBe("/documents"));
  });

  it("switches the theme", async () => {
    createChatBackend();
    const user = userEvent.setup();
    renderApp("/");
    await screen.findByLabelText("Message");
    await user.keyboard("{Control>}k{/Control}");
    await user.type(await screen.findByRole("combobox"), "dark");
    await user.keyboard("{Enter}");
    expect(document.documentElement).toHaveClass("dark");
  });
});

describe("keyboard shortcuts", () => {
  it("Ctrl+Shift+O starts a new chat", async () => {
    createChatBackend([storedSession({ id: S1, title: "Research" })]);
    const user = userEvent.setup();
    const { router } = renderApp(`/c/${S1}`);
    await screen.findByRole("heading", { name: "Research" });
    await user.keyboard("{Control>}{Shift>}o{/Shift}{/Control}");
    await waitFor(() => expect(router.state.location.pathname).toBe("/"));
  });

  it("? shows the shortcut list, but not while typing", async () => {
    createChatBackend();
    const user = userEvent.setup();
    renderApp("/");
    const box = await screen.findByLabelText("Message");

    await user.type(box, "why?");
    expect(screen.queryByRole("dialog", { name: "Keyboard shortcuts" })).not.toBeInTheDocument();
    expect(box).toHaveValue("why?");

    box.blur();
    await user.keyboard("?");
    expect(await screen.findByRole("dialog", { name: "Keyboard shortcuts" })).toHaveTextContent(
      "Open command menu",
    );
  });

  it("/ focuses the message box", async () => {
    createChatBackend();
    const user = userEvent.setup();
    renderApp("/");
    const box = await screen.findByLabelText("Message");
    box.blur();
    await user.keyboard("/");
    expect(box).toHaveFocus();
    expect(box).toHaveValue("");
  });

  it("knows which elements are text fields", () => {
    const text = document.createElement("input");
    const checkbox = Object.assign(document.createElement("input"), { type: "checkbox" });
    expect(isTypingTarget(text)).toBe(true);
    expect(isTypingTarget(document.createElement("textarea"))).toBe(true);
    expect(isTypingTarget(checkbox)).toBe(false);
    expect(isTypingTarget(document.createElement("button"))).toBe(false);
  });
});

describe("offline", () => {
  it("shows a notice and blocks sending until the connection returns", async () => {
    createChatBackend();
    const user = userEvent.setup();
    renderApp("/");
    await screen.findByLabelText("Message");

    // The connection drops mid-session.
    const onLine = vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
    act(() => void window.dispatchEvent(new Event("offline")));

    expect(await screen.findByText(/You're offline\. Messages can't be sent/)).toBeInTheDocument();
    await user.type(screen.getByLabelText("Message"), "hello");
    expect(screen.getByRole("button", { name: "Send message" })).toBeDisabled();

    onLine.mockReturnValue(true);
    act(() => void window.dispatchEvent(new Event("online")));
    await waitFor(() => expect(screen.getByRole("button", { name: "Send message" })).toBeEnabled());
    expect(screen.queryByText(/You're offline\. Messages/)).not.toBeInTheDocument();
  });
});

describe("page titles", () => {
  it("names each page in the browser tab", async () => {
    createChatBackend([storedSession({ id: S1, title: "Protein folding" })]);
    const user = userEvent.setup();
    renderApp(`/c/${S1}`);
    await waitFor(() => expect(document.title).toBe("Protein folding · Research Assistant"));
    await user.click(screen.getByRole("link", { name: "Settings" }));
    await waitFor(() => expect(document.title).toBe("Settings · Research Assistant"));
  });
});
