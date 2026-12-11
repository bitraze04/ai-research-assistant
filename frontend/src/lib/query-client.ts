import { QueryClient } from "@tanstack/react-query";

import { isApiError } from "@/lib/api/errors";

/** Retry only failures that might succeed on retry (network, 5xx). */
function shouldRetry(failureCount: number, error: unknown): boolean {
  if (!isApiError(error)) return false;
  if (error.status === 429) return false; // the UI shows the wait instead
  return error.isTransient && failureCount < 2;
}

export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        retry: shouldRetry,
        refetchOnWindowFocus: true,
      },
      mutations: { retry: false },
    },
  });
}
