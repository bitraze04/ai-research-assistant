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

export function useDocuments() {
  return useInfiniteQuery({
    queryKey: documentKeys.list(),
    queryFn: ({ pageParam }) => listDocuments(pageParam),
    initialPageParam: 0,
    getNextPageParam: (lastPage, pages) =>
      lastPage.length === DOCUMENTS_PAGE_SIZE ? pages.length * DOCUMENTS_PAGE_SIZE : undefined,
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
