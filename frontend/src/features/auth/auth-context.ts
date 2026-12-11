import * as React from "react";

import type { User } from "@/lib/api/types";

/**
 * - loading:       a token exists and the user is being fetched
 * - authenticated: the user is known
 * - anonymous:     no valid token
 * - unavailable:   a token exists but the server couldn't be reached to verify it
 */
export type AuthStatus = "loading" | "authenticated" | "anonymous" | "unavailable";

export interface AuthContextValue {
  status: AuthStatus;
  user: User | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: (options?: { expired?: boolean }) => void;
  retry: () => void;
}

export const AuthContext = React.createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const context = React.useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>");
  return context;
}
