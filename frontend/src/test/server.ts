import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";

import type { User } from "@/lib/api/types";

/** Test-only API double. Each test adds the handlers it needs. */
export const server = setupServer(
  http.get("*/health", () => HttpResponse.json({ status: "ok" })),
  http.get("*/api/v1/mcp/key", () => HttpResponse.json({ created_at: null })),
  // The signed-in shell always loads the sidebar; default to no conversations.
  http.get("*/api/v1/chat/sessions", () => HttpResponse.json([])),
);

export const testUser: User = {
  id: "8d0b6c1e-6f1c-4c43-9a59-0f1b1b6f2a11",
  email: "ada@example.com",
  is_active: true,
  created_at: "2026-01-15T10:00:00Z",
  updated_at: "2026-01-15T10:00:00Z",
};

export function apiError(status: number, code: string, message: string, details: unknown = null) {
  return HttpResponse.json({ error: { code, message, details } }, { status });
}
