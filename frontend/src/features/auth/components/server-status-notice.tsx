import { useQuery } from "@tanstack/react-query";

import { Alert } from "@/components/ui/alert";
import { api, unwrap } from "@/lib/api/client";

/** Warns before the user types anything if the backend can't be reached. */
export function ServerStatusNotice() {
  const health = useQuery({
    queryKey: ["health"],
    queryFn: () => unwrap(api.GET("/health")),
    retry: false,
    staleTime: 0,
    // While the server is down, keep checking so the notice clears by itself.
    refetchInterval: (query) => (query.state.status === "error" ? 5_000 : false),
  });

  if (!health.isError) return null;
  return (
    <Alert variant="warning" className="mb-5">
      Can&apos;t reach the server. Make sure the backend is running; this message clears automatically.
    </Alert>
  );
}
