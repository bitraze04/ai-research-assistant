/**
 * Sending a message (POST .../ask).
 *
 * The backend is all-or-nothing: the question and reply are stored together
 * only if the model succeeds. The UI mirrors that: the pending question is
 * rendered from the mutation's own state (never written into the cache), and
 * the cache is updated only with the real stored messages on success. A
 * background refetch therefore can't make the question vanish or duplicate.
 *
 * Cache updates live in the mutation options, which run even if the user has
 * navigated to another conversation in the meantime.
 */
import { useMutation, useMutationState, useQueryClient } from "@tanstack/react-query";

import type { ApiError } from "@/lib/api/errors";
import type { AskResponse, ChatSessionDetail } from "@/lib/api/types";

import { askInSession, sessionKeys } from "./api";
import { appendMessages, upsertSessionAtTop } from "./cache";

export interface AskVariables {
  sessionId: string;
  content: string;
}

const askKey = ["ask"] as const;

export function useSendMessage() {
  const queryClient = useQueryClient();
  return useMutation<AskResponse, ApiError, AskVariables>({
    mutationKey: askKey,
    mutationFn: ({ sessionId, content }) => askInSession(sessionId, content),
    onSuccess: (response, { sessionId }) => {
      const updatedAt = response.assistant_message.created_at;
      appendMessages(queryClient, sessionId, [response.user_message, response.assistant_message], {
        title: response.session_title,
        updated_at: updatedAt,
      });
      const detail = queryClient.getQueryData<ChatSessionDetail>(sessionKeys.detail(sessionId));
      upsertSessionAtTop(queryClient, {
        id: sessionId,
        title: response.session_title,
        created_at: detail?.created_at ?? response.user_message.created_at,
        updated_at: updatedAt,
      });
    },
  });
}

export interface AskState {
  status: "idle" | "pending" | "success" | "error";
  variables: AskVariables | undefined;
  error: ApiError | null;
  data: AskResponse | undefined;
  submittedAt: number;
}

/** The most recent send in a given session (pending, failed or succeeded). */
export function useLatestAsk(sessionId: string): AskState | undefined {
  const states = useMutationState({
    filters: {
      mutationKey: askKey,
      predicate: (mutation) =>
        (mutation.state.variables as AskVariables | undefined)?.sessionId === sessionId,
    },
    select: (mutation): AskState => ({
      status: mutation.state.status,
      variables: mutation.state.variables as AskVariables | undefined,
      error: mutation.state.error as ApiError | null,
      data: mutation.state.data as AskResponse | undefined,
      submittedAt: mutation.state.submittedAt,
    }),
  });
  return states.at(-1);
}
