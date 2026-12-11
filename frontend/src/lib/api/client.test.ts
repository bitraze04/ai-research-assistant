import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, it, vi } from "vitest";

import { tokenStore } from "@/lib/auth/token-store";
import { apiError, server, testUser } from "@/test/server";

import { api, setUnauthorizedHandler, unwrap } from "./client";
import { ApiError } from "./errors";

afterEach(() => setUnauthorizedHandler(null));

describe("api client", () => {
  it("sends the bearer token and returns typed data", async () => {
    let auth: string | null = null;
    server.use(
      http.get("*/api/v1/auth/me", ({ request }) => {
        auth = request.headers.get("authorization");
        return HttpResponse.json(testUser);
      }),
    );
    tokenStore.set("tok-123", 3600);
    const user = await unwrap(api.GET("/api/v1/auth/me"));
    expect(user.email).toBe(testUser.email);
    expect(auth).toBe("Bearer tok-123");
  });

  it("turns HTTP errors into ApiError", async () => {
    server.use(http.get("*/api/v1/auth/me", () => apiError(404, "not_found", "Nope.")));
    await expect(unwrap(api.GET("/api/v1/auth/me"))).rejects.toMatchObject({
      status: 404,
      code: "not_found",
    });
  });

  it("turns network failures into a network_error", async () => {
    server.use(http.get("*/api/v1/auth/me", () => HttpResponse.error()));
    const error = await unwrap(api.GET("/api/v1/auth/me")).catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).code).toBe("network_error");
  });

  it("reports a rejected token, but not a failed login", async () => {
    const onUnauthorized = vi.fn();
    setUnauthorizedHandler(onUnauthorized);
    server.use(
      http.get("*/api/v1/auth/me", () =>
        apiError(401, "not_authenticated", "Could not validate credentials."),
      ),
      http.post("*/api/v1/auth/login", () =>
        apiError(401, "not_authenticated", "Incorrect email or password."),
      ),
    );

    // No token: a 401 from the login form must not trigger sign-out.
    await unwrap(
      api.POST("/api/v1/auth/login", {
        body: { username: "a@b.co", password: "x", scope: "" },
        bodySerializer: (b) => new URLSearchParams(b as Record<string, string>),
      }),
    ).catch(() => {});
    expect(onUnauthorized).not.toHaveBeenCalled();

    tokenStore.set("expired", 3600);
    await unwrap(api.GET("/api/v1/auth/me")).catch(() => {});
    expect(onUnauthorized).toHaveBeenCalledTimes(1);
  });
});
