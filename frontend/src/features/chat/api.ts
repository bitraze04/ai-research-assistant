import { api, unwrap } from "@/lib/api/client";
import type { AskResponse, ChatSession, ChatSessionDetail } from "@/lib/api/types";

export const SESSIONS_PAGE_SIZE = 50;

export const sessionKeys = {
  all: ["sessions"] as const,
  list: () => [...sessionKeys.all, "list"] as const,
  detail: (id: string) => [...sessionKeys.all, "detail", id] as const,
};

export function listSessions(offset: number): Promise<ChatSession[]> {
  return unwrap(
    api.GET("/api/v1/chat/sessions", { params: { query: { limit: SESSIONS_PAGE_SIZE, offset } } }),
  );
}

export function getSession(id: string): Promise<ChatSessionDetail> {
  return unwrap(api.GET("/api/v1/chat/sessions/{session_id}", { params: { path: { session_id: id } } }));
}

/**
 * Must equal DEFAULT_SESSION_TITLE in app/domain/dtos/chat.py: the backend only
 * auto-titles a session after its first reply while it still has this title.
 */
export const DEFAULT_SESSION_TITLE = "New conversation";

export function createSession(): Promise<ChatSession> {
  return unwrap(api.POST("/api/v1/chat/sessions", { body: { title: DEFAULT_SESSION_TITLE } }));
}

export function renameSession(id: string, title: string): Promise<ChatSession> {
  return unwrap(
    api.PATCH("/api/v1/chat/sessions/{session_id}", {
      params: { path: { session_id: id } },
      body: { title },
    }),
  );
}

export function deleteSession(id: string): Promise<void> {
  return unwrap(api.DELETE("/api/v1/chat/sessions/{session_id}", { params: { path: { session_id: id } } }));
}

export function askInSession(id: string, content: string): Promise<AskResponse> {
  return unwrap(
    api.POST("/api/v1/chat/sessions/{session_id}/ask", {
      params: { path: { session_id: id } },
      body: { content },
    }),
  );
}
