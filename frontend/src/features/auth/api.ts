import { api, unwrap } from "@/lib/api/client";
import type { Token, User } from "@/lib/api/types";

export const authKeys = {
  me: ["auth", "me"] as const,
};

export function fetchCurrentUser(): Promise<User> {
  return unwrap(api.GET("/api/v1/auth/me"));
}

/** OAuth2 password flow: form-encoded, with the email in `username`. */
export function requestToken(email: string, password: string): Promise<Token> {
  return unwrap(
    api.POST("/api/v1/auth/login", {
      body: { username: email, password, scope: "" },
      bodySerializer: (body) => new URLSearchParams(body as Record<string, string>),
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    }),
  );
}

export function registerAccount(email: string, password: string): Promise<User> {
  return unwrap(api.POST("/api/v1/auth/register", { body: { email, password } }));
}
