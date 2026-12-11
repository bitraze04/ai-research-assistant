/**
 * One error type for every failed API call.
 *
 * The backend always answers errors as
 *   { "error": { "code": "not_found", "message": "...", "details": [...] | null } }
 * (validation errors list `{loc, msg, type}` in `details`). That shape isn't in
 * the OpenAPI schema, so it is parsed here with runtime checks instead of
 * trusting generated types.
 */

export type ApiErrorCode =
  | "network_error"
  | "server_error"
  | "validation_error"
  | "not_authenticated"
  | "not_found"
  | "conflict"
  | "llm_rate_limited"
  | "llm_unavailable"
  | "llm_not_configured"
  | "llm_bad_response"
  | (string & {});

export class ApiError extends Error {
  readonly status: number;
  readonly code: ApiErrorCode;
  readonly details: unknown;
  /** Field name → message, from validation errors (e.g. { email: "..." }). */
  readonly fieldErrors: Record<string, string>;
  /** Seconds to wait before retrying, from a Retry-After header. */
  readonly retryAfterSeconds: number | null;

  constructor(init: {
    status: number;
    code: ApiErrorCode;
    message: string;
    details?: unknown;
    retryAfterSeconds?: number | null;
  }) {
    super(init.message);
    this.name = "ApiError";
    this.status = init.status;
    this.code = init.code;
    this.details = init.details ?? null;
    this.fieldErrors = extractFieldErrors(init.details);
    this.retryAfterSeconds = init.retryAfterSeconds ?? null;
  }

  /** Worth retrying automatically or offering a "Try again" button. */
  get isTransient(): boolean {
    return this.status === 0 || this.status === 429 || this.status === 503 || this.status >= 500;
  }
}

export function isApiError(value: unknown): value is ApiError {
  return value instanceof ApiError;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function parseRetryAfter(response: Response | undefined): number | null {
  const raw = response?.headers.get("retry-after");
  if (!raw) return null;
  const seconds = Number(raw);
  if (Number.isFinite(seconds)) return Math.max(0, Math.ceil(seconds));
  const date = Date.parse(raw);
  return Number.isNaN(date) ? null : Math.max(0, Math.ceil((date - Date.now()) / 1000));
}

const VALUE_ERROR_PREFIX = /^Value error,\s*/;

function extractFieldErrors(details: unknown): Record<string, string> {
  const result: Record<string, string> = {};
  if (!Array.isArray(details)) return result;
  for (const item of details) {
    if (!isRecord(item) || !Array.isArray(item.loc) || typeof item.msg !== "string") continue;
    // loc is e.g. ["body", "email"]; the last string segment is the field.
    const field = [...item.loc].reverse().find((part): part is string => typeof part === "string");
    if (field && field !== "body" && !(field in result)) {
      result[field] = item.msg.replace(VALUE_ERROR_PREFIX, "");
    }
  }
  return result;
}

/** Build an ApiError from a non-OK response and its parsed body. */
export function toApiError(response: Response | undefined, body: unknown): ApiError {
  const status = response?.status ?? 0;
  const retryAfterSeconds = parseRetryAfter(response);
  if (isRecord(body) && isRecord(body.error) && typeof body.error.message === "string") {
    return new ApiError({
      status,
      code: typeof body.error.code === "string" ? body.error.code : "server_error",
      message: body.error.message,
      details: body.error.details,
      retryAfterSeconds,
    });
  }
  // A proxy or crashed server answered with something that isn't our format.
  return new ApiError({
    status,
    code: status >= 500 || status === 0 ? "server_error" : "unknown_error",
    message:
      status >= 500 || status === 0
        ? "The server is unavailable right now. Please try again in a moment."
        : `Unexpected response from the server (${status}).`,
    retryAfterSeconds,
  });
}

export function networkError(): ApiError {
  return new ApiError({
    status: 0,
    code: "network_error",
    message: "Can't reach the server. Check your connection and that the backend is running.",
  });
}

/** A user-facing message for any thrown value. */
export function errorMessage(error: unknown): string {
  if (isApiError(error)) return error.message;
  return "Something went wrong. Please try again.";
}
