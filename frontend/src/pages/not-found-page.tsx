import { Link } from "react-router";

import { FullPageStatus } from "@/components/layout/full-page-status";
import { Button } from "@/components/ui/button";
import { useDocumentTitle } from "@/lib/use-document-title";

export function NotFoundPage() {
  useDocumentTitle("Page not found");
  return (
    <FullPageStatus
      title="Page not found"
      description="The page you're looking for doesn't exist or was moved."
    >
      <Button asChild>
        <Link to="/">Go to workspace</Link>
      </Button>
    </FullPageStatus>
  );
}
