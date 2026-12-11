import * as React from "react";

export const APP_NAME = "Research Assistant";

/** Sets the browser tab title ("Settings · Research"); route changes announce it. */
export function useDocumentTitle(title?: string | null): void {
  React.useEffect(() => {
    document.title = title ? `${title} · ${APP_NAME}` : APP_NAME;
  }, [title]);
}
