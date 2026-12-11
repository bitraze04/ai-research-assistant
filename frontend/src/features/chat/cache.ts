/** Helpers that keep cached session data consistent after mutations. */
import type { InfiniteData, QueryClient } from "@tanstack/react-query";

import type { ChatSession, ChatSessionDetail, Message } from "@/lib/api/types";

import { sessionKeys } from "./api";

type SessionPages = InfiniteData<ChatSession[], number>;

/** Insert or update a session in the sidebar list and move it to the top. */
export function upsertSessionAtTop(queryClient: QueryClient, session: ChatSession): void {
  queryClient.setQueryData<SessionPages>(sessionKeys.list(), (data) => {
    if (!data) return data;
    const pages = data.pages.map((page) => page.filter((s) => s.id !== session.id));
    pages[0] = [session, ...(pages[0] ?? [])];
    return { ...data, pages };
  });
}

/** Update a session in place (e.g. rename) without changing its position. */
export function patchSessionInList(queryClient: QueryClient, session: ChatSession): void {
  queryClient.setQueryData<SessionPages>(sessionKeys.list(), (data) =>
    data
      ? { ...data, pages: data.pages.map((page) => page.map((s) => (s.id === session.id ? session : s))) }
      : data,
  );
}

export function removeSessionFromList(queryClient: QueryClient, id: string): void {
  queryClient.setQueryData<SessionPages>(sessionKeys.list(), (data) =>
    data ? { ...data, pages: data.pages.map((page) => page.filter((s) => s.id !== id)) } : data,
  );
}

/** Append messages to a cached session, skipping any already present (by id). */
export function appendMessages(
  queryClient: QueryClient,
  sessionId: string,
  messages: Message[],
  patch: Partial<Pick<ChatSessionDetail, "title" | "updated_at">> = {},
): void {
  queryClient.setQueryData<ChatSessionDetail>(sessionKeys.detail(sessionId), (detail) => {
    if (!detail) return detail;
    const known = new Set(detail.messages.map((m) => m.id));
    return {
      ...detail,
      ...patch,
      messages: [...detail.messages, ...messages.filter((m) => !known.has(m.id))],
    };
  });
}
