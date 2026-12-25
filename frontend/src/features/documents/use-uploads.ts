import { useQueryClient } from "@tanstack/react-query";
import * as React from "react";

import { errorMessage } from "@/lib/api/errors";

import { documentKeys } from "./api";
import { fileProblem, uploadDocument } from "./upload";

export interface Upload {
  id: number;
  name: string;
  /** 0 to 1. */
  progress: number;
  error: string | null;
}

let nextId = 1;

/**
 * Uploads files one after another. Finished ones disappear from the list (they
 * are then in the documents table); failed ones stay until dismissed.
 */
export function useUploads() {
  const queryClient = useQueryClient();
  const [uploads, setUploads] = React.useState<Upload[]>([]);
  const chain = React.useRef<Promise<void>>(Promise.resolve());

  const update = React.useCallback((id: number, change: Partial<Upload>) => {
    setUploads((list) => list.map((u) => (u.id === id ? { ...u, ...change } : u)));
  }, []);

  const dismiss = React.useCallback((id: number) => {
    setUploads((list) => list.filter((u) => u.id !== id));
  }, []);

  const add = React.useCallback(
    (files: File[]) => {
      const entries = files.map((file) => ({ file, id: nextId++, error: fileProblem(file) }));
      setUploads((list) => [
        ...list,
        ...entries.map(({ file, id, error }) => ({ id, name: file.name, progress: 0, error })),
      ]);
      for (const { file, id, error } of entries) {
        if (error) continue;
        chain.current = chain.current.then(async () => {
          try {
            await uploadDocument(file, (progress) => update(id, { progress }));
            await queryClient.invalidateQueries({ queryKey: documentKeys.all });
            dismiss(id);
          } catch (failure) {
            update(id, { error: errorMessage(failure) });
          }
        });
      }
    },
    [dismiss, queryClient, update],
  );

  return { uploads, add, dismiss };
}
