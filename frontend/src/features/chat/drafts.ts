import { usePersistentState } from "@/lib/use-persistent-state";
import { USER_STORAGE_PREFIX } from "@/lib/user-storage";

export const NEW_CHAT_DRAFT = "new";

const draftKey = (id: string) => `${USER_STORAGE_PREFIX}draft.${id}`;

/** Prepare a question about a document, keeping anything already typed. */
export function startDraftAbout(filename: string): void {
  try {
    const raw = sessionStorage.getItem(draftKey(NEW_CHAT_DRAFT));
    const typed = raw ? `${JSON.parse(raw) as string}\n` : "";
    sessionStorage.setItem(
      draftKey(NEW_CHAT_DRAFT),
      JSON.stringify(`${typed}In my document "${filename}": `),
    );
  } catch {
    /* storage unavailable: the user just starts with an empty box */
  }
}

/**
 * Unsent text per conversation, in sessionStorage: it survives reloads and an
 * expired sign-in, but not closing the tab, and is wiped on sign-out.
 */
export function useDraft(id: string) {
  return usePersistentState<string>(draftKey(id), "", "session");
}
