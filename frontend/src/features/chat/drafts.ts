import { usePersistentState } from "@/lib/use-persistent-state";
import { USER_STORAGE_PREFIX } from "@/lib/user-storage";

export const NEW_CHAT_DRAFT = "new";

/**
 * Unsent text per conversation, in sessionStorage: it survives reloads and an
 * expired sign-in, but not closing the tab, and is wiped on sign-out.
 */
export function useDraft(id: string) {
  return usePersistentState<string>(`${USER_STORAGE_PREFIX}draft.${id}`, "", "session");
}
