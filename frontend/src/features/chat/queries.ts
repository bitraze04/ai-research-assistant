import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import type { ChatSession, ChatSessionDetail } from "@/lib/api/types";

import {
  createSession,
  deleteSession,
  getSession,
  listSessions,
  renameSession,
  SESSIONS_PAGE_SIZE,
  sessionKeys,
} from "./api";
import { patchSessionInList, removeSessionFromList, upsertSessionAtTop } from "./cache";

/** The current user's sessions, most recently active first, loaded in pages. */
export function useSessions() {
  return useInfiniteQuery({
    queryKey: sessionKeys.list(),
    queryFn: ({ pageParam }) => listSessions(pageParam),
    initialPageParam: 0,
    // The API has no total count: a full page means there may be more.
    getNextPageParam: (lastPage, pages) =>
      lastPage.length === SESSIONS_PAGE_SIZE ? pages.length * SESSIONS_PAGE_SIZE : undefined,
  });
}

/** One session with all its messages. */
export function useSession(id: string) {
  return useQuery({ queryKey: sessionKeys.detail(id), queryFn: () => getSession(id) });
}

export function useCreateSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createSession,
    onSuccess: (session) => {
      // Seed the detail cache so the conversation opens instantly.
      queryClient.setQueryData<ChatSessionDetail>(sessionKeys.detail(session.id), {
        ...session,
        messages: [],
      });
      upsertSessionAtTop(queryClient, session);
    },
  });
}

export function useRenameSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, title }: { id: string; title: string }) => renameSession(id, title),
    onSuccess: (session: ChatSession) => {
      patchSessionInList(queryClient, session);
      queryClient.setQueryData<ChatSessionDetail>(sessionKeys.detail(session.id), (detail) =>
        detail ? { ...detail, title: session.title, updated_at: session.updated_at } : detail,
      );
    },
  });
}

export function useDeleteSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => deleteSession(id),
    onSuccess: (_data, id) => {
      removeSessionFromList(queryClient, id);
      queryClient.removeQueries({ queryKey: sessionKeys.detail(id) });
    },
  });
}
