import { useQuery } from "@tanstack/react-query";

import { api, unwrap } from "@/lib/api/client";
import type { UsageSummary } from "@/lib/api/types";

export const usageKeys = { summary: ["usage", "summary"] as const };

export function fetchUsage(): Promise<UsageSummary> {
  return unwrap(api.GET("/api/v1/usage"));
}

/** Always refetched when Settings opens: usage changes with every chat message. */
export function useUsage() {
  return useQuery({
    queryKey: usageKeys.summary,
    queryFn: fetchUsage,
    staleTime: 0,
    refetchOnMount: "always",
  });
}
