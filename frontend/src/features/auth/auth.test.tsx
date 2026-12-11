import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { tokenStore } from "@/lib/auth/token-store";
import { renderApp } from "@/test/render";
import { apiError, server, testUser } from "@/test/server";

const PASSWORD = "correct-horse-battery";

function mockLogin(onBody?: (body: URLSearchParams) => void) {
  server.use(
    http.post("*/api/v1/auth/login", async ({ request }) => {
      const body = new URLSearchParams(await request.text());
      onBody?.(body);
      if (body.get("password") !== PASSWORD)
        return apiError(401, "not_authenticated", "Incorrect email or password.");
      return HttpResponse.json({ access_token: "tok-abc", token_type: "bearer", expires_in: 28800 });
    }),
    http.get("*/api/v1/auth/me", ({ request }) =>
      request.headers.get("authorization") === "Bearer tok-abc"
        ? HttpResponse.json(testUser)
        : apiError(401, "not_authenticated", "Could not validate credentials."),
    ),
  );
}

describe("authentication", () => {
  it("sends signed-out visitors to the sign-in page", async () => {
    const { router } = renderApp("/");
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/login");
  });

  it("signs in with a form-encoded OAuth2 request and shows the account", async () => {
    let sent: URLSearchParams | undefined;
    mockLogin((body) => (sent = body));
    const user = userEvent.setup();
    const { router } = renderApp("/login");

    await user.type(await screen.findByLabelText("Email"), "  Ada@Example.com ");
    await user.type(screen.getByLabelText("Password"), PASSWORD);
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText(testUser.email)).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/");
    expect(sent?.get("username")).toBe("Ada@Example.com"); // trimmed; backend lowercases
    expect(tokenStore.getToken()).toBe("tok-abc");
  });

  it("shows the server's message for wrong credentials", async () => {
    mockLogin();
    const user = userEvent.setup();
    renderApp("/login");
    await user.type(await screen.findByLabelText("Email"), "ada@example.com");
    await user.type(screen.getByLabelText("Password"), "wrong-password");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect email or password.");
    expect(tokenStore.getToken()).toBeNull();
  });

  it("validates before calling the server", async () => {
    let called = false;
    server.use(http.post("*/api/v1/auth/login", () => ((called = true), HttpResponse.json({}))));
    const user = userEvent.setup();
    renderApp("/login");
    await user.click(await screen.findByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Enter your email address.")).toBeInTheDocument();
    expect(screen.getByText("Enter your password.")).toBeInTheDocument();
    expect(screen.getByLabelText("Email")).toHaveAttribute("aria-invalid", "true");
    expect(called).toBe(false);
  });

  it("registers, then signs in automatically", async () => {
    mockLogin();
    let registered: unknown;
    server.use(
      http.post("*/api/v1/auth/register", async ({ request }) => {
        registered = await request.json();
        return HttpResponse.json(testUser, { status: 201 });
      }),
    );
    const user = userEvent.setup();
    renderApp("/register");
    await user.type(await screen.findByLabelText("Email"), "ada@example.com");
    await user.type(screen.getByLabelText("Password"), PASSWORD);
    await user.type(screen.getByLabelText("Confirm password"), PASSWORD);
    await user.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText(testUser.email)).toBeInTheDocument();
    expect(registered).toEqual({ email: "ada@example.com", password: PASSWORD });
  });

  it("puts a duplicate-email error on the email field", async () => {
    server.use(
      http.post("*/api/v1/auth/register", () =>
        apiError(409, "conflict", "An account with this email already exists."),
      ),
    );
    const user = userEvent.setup();
    renderApp("/register");
    await user.type(await screen.findByLabelText("Email"), "ada@example.com");
    await user.type(screen.getByLabelText("Password"), PASSWORD);
    await user.type(screen.getByLabelText("Confirm password"), PASSWORD);
    await user.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("An account with this email already exists.")).toBeInTheDocument();
    expect(screen.getByLabelText("Email")).toHaveAttribute("aria-invalid", "true");
  });

  it("checks that passwords match", async () => {
    const user = userEvent.setup();
    renderApp("/register");
    await user.type(await screen.findByLabelText("Email"), "ada@example.com");
    await user.type(screen.getByLabelText("Password"), PASSWORD);
    await user.type(screen.getByLabelText("Confirm password"), "something-else");
    await user.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByText("Passwords don't match.")).toBeInTheDocument();
  });

  it("signs out when the saved token is rejected", async () => {
    mockLogin();
    tokenStore.set("stale-token", 3600);
    const { router } = renderApp("/");
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/login");
    expect(tokenStore.getToken()).toBeNull();
  });

  it("keeps the session and offers a retry when the server is down", async () => {
    server.use(http.get("*/api/v1/auth/me", () => HttpResponse.error()));
    tokenStore.set("tok-abc", 3600);
    renderApp("/");
    expect(await screen.findByRole("heading", { name: "Can't reach the server" })).toBeInTheDocument();
    expect(tokenStore.getToken()).toBe("tok-abc");

    mockLogin(); // server is back
    await userEvent.setup().click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText(testUser.email)).toBeInTheDocument();
  });

  it("signs out and clears the token", async () => {
    mockLogin();
    tokenStore.set("tok-abc", 3600);
    const { router } = renderApp("/");
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: /^Account menu/ }));
    await user.click(await screen.findByRole("menuitem", { name: "Sign out" }));
    await waitFor(() => expect(router.state.location.pathname).toBe("/login"));
    expect(tokenStore.getToken()).toBeNull();
  });

  it("sends signed-in users away from the sign-in page", async () => {
    mockLogin();
    tokenStore.set("tok-abc", 3600);
    const { router } = renderApp("/login");
    expect(await screen.findByText(testUser.email)).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/");
  });

  it("shows a 404 page for unknown routes", async () => {
    renderApp("/does-not-exist");
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
  });
});
