/**
 * Test-only, in-memory stand-in for the chat endpoints, so tests can drive
 * full flows (create → ask → rename → delete) against realistic responses.
 */
import { delay, http, HttpResponse } from "msw";

import type { AskResponse, ChatSession, Citation, Message, ToolCallSummary } from "@/lib/api/types";

import { apiError, server } from "./server";

interface StoredSession extends ChatSession {
  messages: Message[];
}

type AskResult =
  | {
      reply: string;
      title?: string;
      toolCalls?: ToolCallSummary[];
      citations?: Citation[];
      truncated?: boolean;
    }
  | { status: number; code: string; message: string; retryAfter?: number };

export function createChatBackend(seed: StoredSession[] = []) {
  const sessions = new Map(seed.map((s) => [s.id, structuredClone(s)]));
  const askQueue: AskResult[] = [];
  let nextMessageId = 1000;
  let nextSessionId = 1;
  let askGate: Promise<void> | null = null;

  const summary = ({ messages: _m, ...rest }: StoredSession): ChatSession => rest;
  const message = (
    sessionId: string,
    role: Message["role"],
    content: string,
    tool_calls: ToolCallSummary[] = [],
    citations: Citation[] = [],
  ): Message => ({
    id: nextMessageId++,
    session_id: sessionId,
    role,
    content,
    created_at: new Date().toISOString(),
    tool_calls,
    citations,
  });

  server.use(
    http.get("*/api/v1/chat/sessions", () =>
      HttpResponse.json(
        [...sessions.values()].sort((a, b) => b.updated_at.localeCompare(a.updated_at)).map(summary),
      ),
    ),
    http.post("*/api/v1/chat/sessions", async ({ request }) => {
      const body = (await request.json()) as { title: string };
      const now = new Date().toISOString();
      const id = `00000000-0000-4000-8000-${String(nextSessionId++).padStart(12, "0")}`;
      const session: StoredSession = {
        id,
        title: body.title,
        created_at: now,
        updated_at: now,
        messages: [],
      };
      sessions.set(id, session);
      return HttpResponse.json(summary(session), { status: 201 });
    }),
    http.get("*/api/v1/chat/sessions/:id", ({ params }) => {
      const session = sessions.get(params.id as string);
      return session ? HttpResponse.json(session) : apiError(404, "not_found", "Chat session not found.");
    }),
    http.patch("*/api/v1/chat/sessions/:id", async ({ params, request }) => {
      const session = sessions.get(params.id as string);
      if (!session) return apiError(404, "not_found", "Chat session not found.");
      session.title = ((await request.json()) as { title: string }).title;
      session.updated_at = new Date().toISOString();
      return HttpResponse.json(summary(session));
    }),
    http.delete("*/api/v1/chat/sessions/:id", ({ params }) => {
      if (!sessions.delete(params.id as string)) return apiError(404, "not_found", "Chat session not found.");
      return new HttpResponse(null, { status: 204 });
    }),
    http.post("*/api/v1/chat/sessions/:id/ask", async ({ params, request }) => {
      const session = sessions.get(params.id as string);
      if (!session) return apiError(404, "not_found", "Chat session not found.");
      const { content } = (await request.json()) as { content: string };
      if (askGate) await askGate;
      else await delay(10);
      const result = askQueue.shift() ?? { reply: "OK." };
      if ("status" in result) {
        const response = apiError(result.status, result.code, result.message);
        if (result.retryAfter) response.headers.set("Retry-After", String(result.retryAfter));
        return response; // like the backend: nothing stored on failure
      }
      const user_message = message(session.id, "user", content);
      const assistant_message = message(
        session.id,
        "assistant",
        result.reply,
        result.toolCalls,
        result.citations,
      );
      session.messages.push(user_message, assistant_message);
      if (result.title) session.title = result.title;
      session.updated_at = assistant_message.created_at;
      const body: AskResponse = {
        user_message,
        assistant_message,
        session_title: session.title,
        truncated: result.truncated ?? false,
        tool_calls: result.toolCalls ?? [],
        usage: { model: "test-model", llm_calls: 1, input_tokens: 10, output_tokens: 5, latency_ms: 12 },
      };
      return HttpResponse.json(body);
    }),
  );

  return {
    sessions,
    /** Queue the outcome of the next /ask call. */
    nextAsk(result: AskResult) {
      askQueue.push(result);
    },
    /** Hold /ask responses until the returned function is called. */
    holdAsks() {
      let release!: () => void;
      askGate = new Promise((resolve) => (release = resolve));
      return () => {
        askGate = null;
        release();
      };
    },
  };
}

export function storedSession(overrides: Partial<StoredSession> & { id: string }): StoredSession {
  const now = new Date().toISOString();
  return { title: "Untitled", created_at: now, updated_at: now, messages: [], ...overrides };
}
