import * as React from "react";
import { useLocation } from "react-router";

/**
 * Announces the new page title to screen readers after client-side
 * navigation (browsers only do this on full page loads).
 */
export function RouteAnnouncer() {
  const { pathname } = useLocation();
  const [message, setMessage] = React.useState("");
  const first = React.useRef(true);

  React.useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    // Pages set document.title in their own effects (lazy pages a bit later).
    const timer = window.setTimeout(() => setMessage(document.title), 250);
    return () => window.clearTimeout(timer);
  }, [pathname]);

  return (
    <div aria-live="polite" aria-atomic="true" className="sr-only">
      {message}
    </div>
  );
}
