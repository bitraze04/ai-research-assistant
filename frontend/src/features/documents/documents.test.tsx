import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it } from "vitest";

import type { Document } from "@/lib/api/types";
import { tokenStore } from "@/lib/auth/token-store";
import { renderApp } from "@/test/render";
import { apiError, server, testUser } from "@/test/server";

function doc(
  id: number,
  filename: string,
  status: Document["status"],
  extra: Partial<Document> = {},
): Document {
  return {
    id: `00000000-0000-4000-8000-${String(id).padStart(12, "0")}`,
    filename,
    content_type: "application/pdf",
    file_size: 245_760,
    status,
    created_at: "2026-11-02T09:00:00Z",
    updated_at: "2026-11-02T09:00:00Z",
    ...extra,
  };
}

function mockDocuments(initial: Document[]) {
  const docs = [...initial];
  let lastQuery: URLSearchParams | undefined;
  server.use(
    http.get("*/api/v1/documents", ({ request }) => {
      lastQuery = new URL(request.url).searchParams;
      return HttpResponse.json(docs);
    }),
    http.delete("*/api/v1/documents/:id", ({ params }) => {
      const index = docs.findIndex((d) => d.id === params.id);
      if (index < 0) return apiError(404, "not_found", "Document not found.");
      docs.splice(index, 1);
      return new HttpResponse(null, { status: 204 });
    }),
  );
  return { docs, lastQuery: () => lastQuery };
}

beforeEach(() => {
  tokenStore.set("tok-abc", 3600);
  server.use(http.get("*/api/v1/auth/me", () => HttpResponse.json(testUser)));
});

const table = () => screen.getByRole("table", { name: "Your documents" });

describe("documents page", () => {
  it("lists documents with readable type, size and status", async () => {
    const backend = mockDocuments([
      doc(1, "genome-study.pdf", "ready"),
      doc(2, "notes.txt", "failed", { content_type: "text/plain", file_size: 512 }),
    ]);
    renderApp("/documents");
    const row = (await screen.findByText("genome-study.pdf")).closest("tr")!;
    expect(within(row).getByText("PDF")).toBeInTheDocument();
    expect(within(row).getAllByText("240 KB").length).toBeGreaterThan(0);
    expect(within(row).getAllByText("Ready").length).toBeGreaterThan(0);
    expect(screen.getByText("2 documents")).toBeInTheDocument();
    expect(backend.lastQuery()?.get("limit")).toBe("100");
  });

  it("explains the empty state honestly", async () => {
    mockDocuments([]);
    renderApp("/documents");
    expect(await screen.findByText("No documents yet")).toBeInTheDocument();
    expect(screen.getByText(/Uploading files from the app isn't available yet/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /upload/i })).not.toBeInTheDocument();
  });

  it("filters by name and status", async () => {
    mockDocuments([
      doc(1, "genome-study.pdf", "ready"),
      doc(2, "protein-notes.pdf", "failed"),
      doc(3, "genome-draft.pdf", "failed"),
    ]);
    const user = userEvent.setup();
    renderApp("/documents");
    await screen.findByText("genome-study.pdf");

    await user.click(screen.getByRole("radio", { name: /Failed/ }));
    expect(within(table()).queryByText("genome-study.pdf")).not.toBeInTheDocument();
    expect(within(table()).getByText("protein-notes.pdf")).toBeInTheDocument();

    await user.type(screen.getByRole("searchbox", { name: "Search documents by name" }), "GENOME");
    expect(within(table()).getByText("genome-draft.pdf")).toBeInTheDocument();
    expect(within(table()).queryByText("protein-notes.pdf")).not.toBeInTheDocument();
    expect(screen.getByText("1 of 3 loaded documents")).toBeInTheDocument();

    await user.type(screen.getByRole("searchbox"), "zzz");
    await user.click(await screen.findByRole("button", { name: "Clear filters" }));
    expect(within(table()).getAllByRole("row")).toHaveLength(4); // header + 3
  });

  it("deletes a document after confirmation", async () => {
    const backend = mockDocuments([doc(1, "old-report.pdf", "ready"), doc(2, "keep.pdf", "ready")]);
    const user = userEvent.setup();
    renderApp("/documents");
    await user.click(await screen.findByRole("button", { name: "Delete old-report.pdf" }));
    const dialog = await screen.findByRole("alertdialog", { name: "Delete document?" });
    await user.click(within(dialog).getByRole("button", { name: "Delete" }));

    await waitFor(() => expect(screen.queryByText("old-report.pdf")).not.toBeInTheDocument());
    expect(backend.docs.map((d) => d.filename)).toEqual(["keep.pdf"]);
  });

  it("shows an error with a retry", async () => {
    let fail = true;
    server.use(
      http.get("*/api/v1/documents", () =>
        fail
          ? apiError(500, "internal_error", "Something broke.")
          : HttpResponse.json([doc(1, "back.pdf", "ready")]),
      ),
    );
    const user = userEvent.setup();
    renderApp("/documents");
    expect(await screen.findByText("Couldn't load your documents")).toBeInTheDocument();
    fail = false;
    await user.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText("back.pdf")).toBeInTheDocument();
  });

  it("is reachable from the sidebar", async () => {
    mockDocuments([]);
    const user = userEvent.setup();
    const { router } = renderApp("/");
    await user.click(await screen.findByRole("link", { name: "Documents" }));
    expect(router.state.location.pathname).toBe("/documents");
  });
});
