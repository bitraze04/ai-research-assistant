import { isRouteErrorResponse, useRouteError } from "react-router";

import { FullPageStatus } from "@/components/layout/full-page-status";
import { Button } from "@/components/ui/button";

import { NotFoundPage } from "./not-found-page";

/** Last-resort boundary: an unexpected render error never shows a blank page. */
export function RouteErrorPage() {
  const error = useRouteError();
  if (isRouteErrorResponse(error) && error.status === 404) return <NotFoundPage />;
  if (import.meta.env.DEV) console.error(error);
  return (
    <FullPageStatus
      title="Something went wrong"
      description="An unexpected error occurred. Reloading the page usually fixes it."
    >
      <Button onClick={() => window.location.reload()}>Reload page</Button>
    </FullPageStatus>
  );
}
