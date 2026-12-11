import * as React from "react";

/**
 * useState backed by Web Storage. Values are JSON; storage failures (private
 * mode, quota) degrade to in-memory state.
 */
export function usePersistentState<T>(
  key: string,
  initial: T,
  storage: "local" | "session" = "local",
): [T, (value: T) => void] {
  const getStore = React.useCallback(
    () => (storage === "local" ? window.localStorage : window.sessionStorage),
    [storage],
  );

  const read = React.useCallback((): T => {
    try {
      const raw = getStore().getItem(key);
      return raw === null ? initial : (JSON.parse(raw) as T);
    } catch {
      return initial;
    }
    // `initial` is a default, not a dependency to track.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, getStore]);

  const [value, setValue] = React.useState<T>(read);

  // Re-read when the key changes (e.g. switching conversations).
  const [currentKey, setCurrentKey] = React.useState(key);
  if (currentKey !== key) {
    setCurrentKey(key);
    setValue(read());
  }

  const update = React.useCallback(
    (next: T) => {
      setValue(next);
      try {
        if (next === initial || next === "") getStore().removeItem(key);
        else getStore().setItem(key, JSON.stringify(next));
      } catch {
        /* ignore */
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [key, getStore],
  );

  return [value, update];
}
