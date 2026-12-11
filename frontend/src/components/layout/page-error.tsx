import { isRouteErrorResponse, Link, useRouteError } from "react-router";

import { Button } from "@/components/ui/button";

import { PageHeader } from "./page-header";

/** A failed import of a lazily loaded page (usually: the app was updated). */
function isChunkLoadError(error: unknown): boolean {
  return (
    error instanceof Error &&
    /Failed to fetch dynamically imported module|Importing a module script failed|error loading dynamically imported module/i.test(
      error.message,
    )
  );
}

/**
 * Error boundary for pages inside the signed-in shell: the sidebar stays
 * usable, so one broken page never takes down the whole app.
 */
export function PageError() {
  const error = useRouteError();
  if (import.meta.env.DEV) console.error(error);

  const updated = isChunkLoadError(error);
  const notFound = isRouteErrorResponse(error) && error.status === 404;

  return (
    <div className="flex h-full flex-col">
      <PageHeader />
      <div
        role="alert"
        className="flex flex-1 flex-col items-center justify-center gap-3 px-6 pb-[12vh] text-center"
      >
        <h1 className="text-lg font-semibold tracking-tight">
          {updated
            ? "A new version is available"
            : notFound
              ? "Page not found"
              : "This page ran into a problem"}
        </h1>
        <p className="max-w-sm text-base text-muted-foreground">
          {updated
            ? "The app was updated since you opened it. Reload to continue."
            : "Your conversations are safe. Reloading usually fixes it."}
        </p>
        <div className="mt-1 flex gap-2">
          <Button onClick={() => window.location.reload()}>Reload</Button>
          {!updated && (
            <Button asChild variant="secondary">
              <Link to="/">Go to new chat</Link>
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
