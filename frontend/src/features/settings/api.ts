import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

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

const mcpKeyStatus = ["mcp", "key"] as const;

export function useMcpKey() {
  return useQuery({ queryKey: mcpKeyStatus, queryFn: () => unwrap(api.GET("/api/v1/mcp/key")) });
}

export function useCreateMcpKey() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => unwrap(api.POST("/api/v1/mcp/key")),
    // The key itself stays out of the cache: it is shown once and forgotten.
    onSuccess: ({ created_at }) => client.setQueryData(mcpKeyStatus, { created_at }),
    gcTime: 0,
  });
}

export function useDeleteMcpKey() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => unwrap(api.DELETE("/api/v1/mcp/key")),
    onSuccess: () => client.setQueryData(mcpKeyStatus, { created_at: null }),
  });
}
