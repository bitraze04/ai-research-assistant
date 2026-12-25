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
    error_message: null,
    page_count: null,
    chunk_count: 0,
    processed_at: null,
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

  it("uploads a file, follows its processing and offers to ask about it", async () => {
    const backend = mockDocuments([]);
    let body = "";
    server.use(
      http.post("*/api/v1/documents/upload", async ({ request }) => {
        expect(request.headers.get("Authorization")).toBe("Bearer tok-abc");
        body = await request.text(); // jsdom's File can't go through request.formData()
        const created = doc(7, "plan.pdf", "pending");
        backend.docs.push(created);
        return HttpResponse.json(created, { status: 201 });
      }),
    );
    const user = userEvent.setup();
    const { router } = renderApp("/documents");
    expect(await screen.findByText("No documents yet")).toBeInTheDocument();
    await user.upload(
      screen.getByLabelText("Choose files to upload"),
      new File(["hello"], "plan.pdf", { type: "application/pdf" }),
    );
    const row = (await within(await screen.findByRole("table")).findByText("plan.pdf")).closest("tr")!;
    expect(body).toMatch(/name="file"; filename="plan\.pdf"/);
    expect(within(row).getAllByText("Waiting").length).toBeGreaterThan(0);
    expect(screen.queryByRole("list", { name: "Uploads" })).not.toBeInTheDocument();

    backend.docs[0] = { ...backend.docs[0]!, status: "ready", page_count: 3 };
    await user.click(await screen.findByRole("button", { name: "Ask about plan.pdf" }));
    expect(await screen.findByRole("textbox", { name: "Message" })).toHaveValue(
      'In my document "plan.pdf": ',
    );
    expect(router.state.location.pathname).toBe("/");
  });

  it("explains rejected files and lets them be dismissed", async () => {
    mockDocuments([doc(1, "a.pdf", "ready")]);
    server.use(
      http.post("*/api/v1/documents/upload", () =>
        apiError(409, "duplicate_document", 'You already uploaded this file as "a.pdf".'),
      ),
    );
    const user = userEvent.setup({ applyAccept: false });
    renderApp("/documents");
    const input = await screen.findByLabelText("Choose files to upload");
    await user.upload(input, [
      new File(["x"], "photo.png"),
      new File([], "empty.txt"),
      new File(["x"], "b.pdf"),
    ]);

    const list = screen.getByRole("list", { name: "Uploads" });
    expect(within(list).getByText(/Unsupported file type/)).toBeInTheDocument();
    expect(within(list).getByText("The file is empty.")).toBeInTheDocument();
    expect(await within(list).findByText(/already uploaded this file as "a.pdf"/)).toBeInTheDocument();

    await user.click(within(list).getByRole("button", { name: "Dismiss photo.png" }));
    expect(within(list).queryByText("photo.png")).not.toBeInTheDocument();
  });

  it("shows why processing failed and retries", async () => {
    const backend = mockDocuments([doc(1, "scan.pdf", "failed", { error_message: "No text was found." })]);
    server.use(
      http.post("*/api/v1/documents/:id/reprocess", () => {
        backend.docs[0] = doc(1, "scan.pdf", "processing");
        return HttpResponse.json(backend.docs[0], { status: 202 });
      }),
    );
    const user = userEvent.setup();
    renderApp("/documents");
    expect(await screen.findByText("No text was found.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Process scan.pdf again" }));
    expect((await within(table()).findAllByText("Processing")).length).toBeGreaterThan(0);
    expect(screen.queryByText("No text was found.")).not.toBeInTheDocument();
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
