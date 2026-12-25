import { tokenStore } from "@/lib/auth/token-store";
import { apiUrl, notifyUnauthorized } from "@/lib/api/client";
import { ApiError, networkError, toApiError } from "@/lib/api/errors";
import type { Document } from "@/lib/api/types";

/** Mirrors the backend's limits (app/application/rag/parsing.py, MAX_DOCUMENT_SIZE_BYTES). */
export const ACCEPTED_EXTENSIONS = [".pdf", ".docx", ".txt", ".md", ".markdown"];
export const MAX_FILE_BYTES = 25 * 1024 * 1024;

/** Quick local check, so obvious mistakes fail without a pointless upload. */
export function fileProblem(file: File): string | null {
  const name = file.name.toLowerCase();
  if (!ACCEPTED_EXTENSIONS.some((extension) => name.endsWith(extension))) {
    return "Unsupported file type. Use PDF, Word (.docx), text or Markdown.";
  }
  if (file.size === 0) return "The file is empty.";
  if (file.size > MAX_FILE_BYTES) return "The file is larger than the 25 MB limit.";
  return null;
}

/**
 * Upload one file. Uses XMLHttpRequest because fetch can't report upload
 * progress; errors are the same ApiErrors the rest of the app uses.
 */
export function uploadDocument(file: File, onProgress: (fraction: number) => void): Promise<Document> {
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    request.open("POST", apiUrl("/api/v1/documents/upload"));
    const token = tokenStore.getToken();
    if (token) request.setRequestHeader("Authorization", `Bearer ${token}`);
    request.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(event.loaded / event.total);
    };
    request.onerror = () => reject(networkError());
    request.onload = () => {
      let body: unknown;
      try {
        body = JSON.parse(request.responseText);
      } catch {
        body = undefined;
      }
      if (request.status === 201 && body) {
        resolve(body as Document);
        return;
      }
      if (request.status === 401) notifyUnauthorized();
      reject(
        request.status >= 400
          ? toApiError(new Response(null, { status: request.status }), body)
          : new ApiError({
              status: 0,
              code: "server_error",
              message: "Unexpected response from the server.",
            }),
      );
    };
    const form = new FormData();
    form.append("file", file);
    request.send(form);
  });
}
