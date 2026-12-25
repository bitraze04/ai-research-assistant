import { useInfiniteQuery, useMutation, useQueryClient, type InfiniteData } from "@tanstack/react-query";

import { api, unwrap } from "@/lib/api/client";
import type { Document } from "@/lib/api/types";

/** The backend's maximum page size. */
export const DOCUMENTS_PAGE_SIZE = 100;

export const documentKeys = {
  all: ["documents"] as const,
  list: () => [...documentKeys.all, "list"] as const,
};

export function listDocuments(offset: number): Promise<Document[]> {
  return unwrap(api.GET("/api/v1/documents", { params: { query: { limit: DOCUMENTS_PAGE_SIZE, offset } } }));
}

export function deleteDocument(id: string): Promise<void> {
  return unwrap(api.DELETE("/api/v1/documents/{document_id}", { params: { path: { document_id: id } } }));
}

export function reprocessDocument(id: string): Promise<Document> {
  return unwrap(
    api.POST("/api/v1/documents/{document_id}/reprocess", { params: { path: { document_id: id } } }),
  );
}

/** Fetch the original file (with the auth header) and save it. */
export async function downloadDocument(doc: Document): Promise<void> {
  const blob = (await unwrap(
    api.GET("/api/v1/documents/{document_id}/file", {
      params: { path: { document_id: doc.id } },
      parseAs: "blob",
    }),
  )) as Blob;
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = doc.filename;
  link.click();
  // The browser has started reading the blob by the next tick.
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const isBusy = (doc: Document) => doc.status === "pending" || doc.status === "processing";
const POLL_MS = 1500;

export function useDocuments() {
  return useInfiniteQuery({
    queryKey: documentKeys.list(),
    queryFn: ({ pageParam }) => listDocuments(pageParam),
    initialPageParam: 0,
    getNextPageParam: (lastPage, pages) =>
      lastPage.length === DOCUMENTS_PAGE_SIZE ? pages.length * DOCUMENTS_PAGE_SIZE : undefined,
    // Follow documents while the backend is indexing them.
    refetchInterval: (query) => (query.state.data?.pages.flat().some(isBusy) ? POLL_MS : false),
  });
}

export function useReprocessDocument() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => reprocessDocument(id),
    onSettled: () => queryClient.invalidateQueries({ queryKey: documentKeys.all }),
  });
}

export function useDeleteDocument() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => deleteDocument(id),
    onSuccess: (_data, id) => {
      queryClient.setQueryData<InfiniteData<Document[], number>>(documentKeys.list(), (data) =>
        data ? { ...data, pages: data.pages.map((page) => page.filter((d) => d.id !== id)) } : data,
      );
    },
  });
}
