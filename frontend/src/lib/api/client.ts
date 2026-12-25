import createClient, { type Middleware } from "openapi-fetch";

import { tokenStore } from "@/lib/auth/token-store";

import { networkError, toApiError } from "./errors";
import type { paths } from "./schema";

/**
 * The single typed HTTP client. Paths, parameters and response bodies are
 * checked against the backend's OpenAPI schema (`npm run api:generate`).
 *
 * Same-origin by default: Vite proxies /api in development, and production
 * should serve the frontend and API from one origin. Set VITE_API_BASE_URL to
 * call a different origin (the backend then needs CORS configured).
 */
const baseUrl = (import.meta.env.VITE_API_BASE_URL as string | undefined) || window.location.origin;

let onUnauthorized: (() => void) | null = null;

/** Called when an authenticated request is rejected (expired/revoked token). */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler;
}

/** For requests made outside this client (file uploads need XMLHttpRequest). */
export function notifyUnauthorized(): void {
  onUnauthorized?.();
}

export function apiUrl(path: string): string {
  return new URL(path, baseUrl).toString();
}

const authMiddleware: Middleware = {
  onRequest({ request }) {
    const token = tokenStore.getToken();
    if (token) request.headers.set("Authorization", `Bearer ${token}`);
    return request;
  },
  onResponse({ request, response }) {
    // Only a rejected *token* signs the user out; a wrong password on the
    // login form (no Authorization header) must not.
    if (response.status === 401 && request.headers.has("Authorization")) {
      onUnauthorized?.();
    }
    return response;
  },
};

export const api = createClient<paths>({
  baseUrl,
  // Resolve fetch at call time rather than capturing it at import, so anything
  // that wraps fetch later (test interceptors, monitoring) is respected.
  fetch: (request) => globalThis.fetch(request),
});
api.use(authMiddleware);

type FetchResult<T> = { data?: T; error?: unknown; response: Response };

/**
 * Await an `api.GET/POST/...` call and return its data, or throw an ApiError.
 * Every failure (network, HTTP error, malformed body) becomes an ApiError.
 */
export async function unwrap<T>(request: Promise<FetchResult<T>>): Promise<T> {
  let result: FetchResult<T>;
  try {
    result = await request;
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    // fetch() rejects with TypeError when the server can't be reached.
    if (error instanceof TypeError) throw networkError();
    throw toApiError(undefined, undefined);
  }
  if (!result.response.ok || result.error !== undefined) {
    throw toApiError(result.response, result.error);
  }
  return result.data as T;
}
