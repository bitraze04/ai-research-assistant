import { describe, expect, it } from "vitest";

import { ApiError, errorMessage, networkError, toApiError } from "./errors";

const response = (status: number, headers: Record<string, string> = {}) =>
  new Response(null, { status, headers });

describe("toApiError", () => {
  it("parses the backend error format", () => {
    const error = toApiError(response(404), {
      error: { code: "not_found", message: "Chat session not found.", details: null },
    });
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 404, code: "not_found", message: "Chat session not found." });
    expect(error.isTransient).toBe(false);
  });

  it("maps validation details to field errors without pydantic prefixes", () => {
    const error = toApiError(response(422), {
      error: {
        code: "validation_error",
        message: "Request validation failed.",
        details: [
          { loc: ["body", "email"], msg: "value is not a valid email address", type: "value_error" },
          { loc: ["body", "password"], msg: "Value error, too short", type: "value_error" },
          { loc: ["body"], msg: "whole body problem", type: "x" },
        ],
      },
    });
    expect(error.fieldErrors).toEqual({ email: "value is not a valid email address", password: "too short" });
  });

  it("reads Retry-After for rate limits", () => {
    const error = toApiError(response(429, { "Retry-After": "7" }), {
      error: { code: "llm_rate_limited", message: "Slow down.", details: null },
    });
    expect(error.retryAfterSeconds).toBe(7);
    expect(error.isTransient).toBe(true);
  });

  it("falls back gracefully when the body isn't the backend format", () => {
    const error = toApiError(response(502), "<html>Bad gateway</html>");
    expect(error.code).toBe("server_error");
    expect(error.message).toMatch(/server is unavailable/i);
    expect(error.isTransient).toBe(true);
  });
});

describe("errorMessage", () => {
  it("uses ApiError messages and hides unknown errors", () => {
    expect(errorMessage(networkError())).toMatch(/can't reach the server/i);
    expect(errorMessage(new Error("internal detail"))).toBe("Something went wrong. Please try again.");
  });
});
