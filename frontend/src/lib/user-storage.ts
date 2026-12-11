/** Prefix for per-user data kept in sessionStorage (e.g. unsent drafts). */
export const USER_STORAGE_PREFIX = "ra.user.";

/** Remove all per-user session data; called on explicit sign-out. */
export function clearUserStorage(): void {
  try {
    for (const key of Object.keys(sessionStorage)) {
      if (key.startsWith(USER_STORAGE_PREFIX)) sessionStorage.removeItem(key);
    }
  } catch {
    /* storage unavailable */
  }
}
