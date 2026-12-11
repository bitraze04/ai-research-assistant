import { Navigate, Outlet, useLocation } from "react-router";

import { FullPageStatus } from "@/components/layout/full-page-status";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";

import { useAuth } from "./auth-context";

export interface RedirectState {
  from?: { pathname: string; search?: string };
}

/** Renders child routes only for signed-in users. */
export function RequireAuth() {
  const { status, retry, logout } = useAuth();
  const location = useLocation();

  if (status === "loading") {
    return (
      <FullPageStatus>
        <Spinner className="size-5 text-muted-foreground" label="Loading your workspace" />
      </FullPageStatus>
    );
  }
  if (status === "unavailable") {
    return (
      <FullPageStatus
        title="Can't reach the server"
        description="Your session is saved. Check that the backend is running, then try again."
      >
        <div className="flex gap-2">
          <Button onClick={retry}>Try again</Button>
          <Button variant="secondary" onClick={() => logout()}>
            Sign out
          </Button>
        </div>
      </FullPageStatus>
    );
  }
  if (status === "anonymous") {
    const state: RedirectState = { from: { pathname: location.pathname, search: location.search } };
    return <Navigate to="/login" replace state={state} />;
  }
  return <Outlet />;
}

/** Login and register pages: signed-in users are sent on to the app. */
export function PublicOnly() {
  const { status } = useAuth();
  const location = useLocation();
  if (status === "authenticated") {
    const from = (location.state as RedirectState | null)?.from;
    return <Navigate to={from ? `${from.pathname}${from.search ?? ""}` : "/"} replace />;
  }
  return <Outlet />;
}
