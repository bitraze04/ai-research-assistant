import { useQuery, useQueryClient } from "@tanstack/react-query";
import * as React from "react";
import { toast } from "sonner";

import { setUnauthorizedHandler } from "@/lib/api/client";
import { isApiError } from "@/lib/api/errors";
import { tokenStore } from "@/lib/auth/token-store";
import { clearUserStorage } from "@/lib/user-storage";

import { authKeys, fetchCurrentUser, registerAccount, requestToken } from "./api";
import { AuthContext, type AuthContextValue, type AuthStatus } from "./auth-context";

// setTimeout delays above ~24.8 days overflow and fire immediately.
const MAX_TIMEOUT_MS = 2_147_483_647;

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const queryClient = useQueryClient();
  const token = React.useSyncExternalStore(tokenStore.subscribe, tokenStore.snapshot);

  const me = useQuery({
    queryKey: authKeys.me,
    queryFn: fetchCurrentUser,
    enabled: token !== null,
    staleTime: 5 * 60_000,
  });

  const logout = React.useCallback(
    (options?: { expired?: boolean }) => {
      const wasSignedIn = tokenStore.getToken() !== null;
      tokenStore.clear();
      // Drop every cached response so nothing leaks into the next account.
      queryClient.clear();
      // Keep unsent drafts across an expiry (the user signs back in); wipe them otherwise.
      if (!options?.expired) clearUserStorage();
      if (options?.expired && wasSignedIn) {
        toast("Your session has expired", {
          id: "session-expired",
          description: "Please sign in again to continue.",
        });
      }
    },
    [queryClient],
  );

  // A request rejected with 401 means the token is no longer valid.
  React.useEffect(() => {
    setUnauthorizedHandler(() => logout({ expired: true }));
    return () => setUnauthorizedHandler(null);
  }, [logout]);

  // Sign out when the token expires, even if the app is idle.
  React.useEffect(() => {
    if (!token) return;
    const expiresAt = tokenStore.getExpiresAt();
    if (!expiresAt) return;
    const delay = Math.min(Math.max(expiresAt - Date.now(), 0), MAX_TIMEOUT_MS);
    const timer = window.setTimeout(() => logout({ expired: true }), delay);
    return () => window.clearTimeout(timer);
  }, [token, logout]);

  const login = React.useCallback(
    async (email: string, password: string) => {
      const result = await requestToken(email, password);
      tokenStore.set(result.access_token, result.expires_in);
      // Resolve once the profile is loaded, so callers can navigate straight in.
      await queryClient.fetchQuery({ queryKey: authKeys.me, queryFn: fetchCurrentUser });
    },
    [queryClient],
  );

  const register = React.useCallback(
    async (email: string, password: string) => {
      await registerAccount(email, password);
      await login(email, password);
    },
    [login],
  );

  const retry = React.useCallback(() => void me.refetch(), [me]);

  let status: AuthStatus;
  if (!token) status = "anonymous";
  else if (me.data) status = "authenticated";
  else if (me.isError && isApiError(me.error) && me.error.isTransient) status = "unavailable";
  else if (me.isError) status = "anonymous";
  else status = "loading";

  const value = React.useMemo<AuthContextValue>(
    () => ({ status, user: me.data ?? null, login, register, logout, retry }),
    [status, me.data, login, register, logout, retry],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
