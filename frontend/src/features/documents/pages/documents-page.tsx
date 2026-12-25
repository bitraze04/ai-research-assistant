import { Download, FileText, MessageSquare, RotateCw, Search, Trash2 } from "lucide-react";
import * as React from "react";
import { useNavigate } from "react-router";
import { toast } from "sonner";

import { PageHeader } from "@/components/layout/page-header";
import { ConfirmDialog } from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Tooltip } from "@/components/ui/tooltip";
import { startDraftAbout } from "@/features/chat/drafts";
import { errorMessage } from "@/lib/api/errors";
import type { Document, DocumentStatus } from "@/lib/api/types";
import { formatFullDate } from "@/lib/dates";
import { useDocumentTitle } from "@/lib/use-document-title";
import { formatBytes, formatContentType } from "@/lib/format";
import { cn } from "@/lib/utils";

import { downloadDocument, useDeleteDocument, useDocuments, useReprocessDocument } from "../api";
import { StatusBadge } from "../components/status-badge";
import { UploadArea, UploadList } from "../components/upload-area";
import { STATUS_META } from "../status";
import { useUploads } from "../use-uploads";

type StatusFilter = DocumentStatus | "all";
const FILTERS: StatusFilter[] = ["all", "ready", "processing", "pending", "failed"];
const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });

export function DocumentsPage() {
  useDocumentTitle("Documents");
  const query = useDocuments();
  const documents = React.useMemo(() => query.data?.pages.flat() ?? [], [query.data]);
  const { uploads, add, dismiss } = useUploads();
  useFinishedNotices(documents);
  const [search, setSearch] = React.useState("");
  const [status, setStatus] = React.useState<StatusFilter>("all");
  const [toDelete, setToDelete] = React.useState<Document | null>(null);

  const counts = React.useMemo(() => {
    const result: Record<StatusFilter, number> = {
      all: documents.length,
      ready: 0,
      processing: 0,
      pending: 0,
      failed: 0,
    };
    for (const doc of documents) result[doc.status] += 1;
    return result;
  }, [documents]);

  const term = search.trim().toLowerCase();
  const visible = documents.filter(
    (doc) =>
      (status === "all" || doc.status === status) && (!term || doc.filename.toLowerCase().includes(term)),
  );
  const filtering = term !== "" || status !== "all";
  const clearFilters = () => {
    setSearch("");
    setStatus("all");
  };

  return (
    <div className="flex h-full min-h-0 flex-col">
      <PageHeader>
        <h1 className="text-base font-medium">Documents</h1>
      </PageHeader>

      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-[960px] px-4 pt-2 pb-10 sm:px-6">
          <p className="mb-5 max-w-prose text-base text-muted-foreground">
            Upload files, then ask about them in a chat. The assistant searches documents that are ready and
            cites the passages it used.
          </p>
          {query.isSuccess && (
            <div className="mb-5">
              <UploadArea onFiles={add} large={documents.length === 0} />
              <UploadList uploads={uploads} onDismiss={dismiss} />
            </div>
          )}

          {query.isPending ? (
            <DocumentsSkeleton />
          ) : query.isError ? (
            <div className="rounded-lg border border-border px-6 py-12 text-center">
              <p className="font-medium">Couldn't load your documents</p>
              <p className="mt-1 text-base text-muted-foreground">{errorMessage(query.error)}</p>
              <Button
                className="mt-4"
                variant="secondary"
                onClick={() => void query.refetch()}
                loading={query.isRefetching}
              >
                Try again
              </Button>
            </div>
          ) : documents.length === 0 ? null : (
            <>
              <div className="mb-3 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <div className="relative w-full sm:max-w-xs">
                  <Search
                    aria-hidden
                    className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-subtle-foreground"
                  />
                  <input
                    type="search"
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                    placeholder="Search by name"
                    aria-label="Search documents by name"
                    className="h-9 w-full rounded-md border border-input bg-background pr-3 pl-8 text-base outline-none placeholder:text-subtle-foreground focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/30"
                  />
                </div>
                <div role="radiogroup" aria-label="Filter by status" className="flex flex-wrap gap-1">
                  {FILTERS.map((value) => (
                    <button
                      key={value}
                      type="button"
                      role="radio"
                      aria-checked={status === value}
                      onClick={() => setStatus(value)}
                      className={cn(
                        "h-7 rounded-md px-2.5 text-sm transition-colors",
                        status === value
                          ? "bg-accent font-medium text-foreground"
                          : "text-muted-foreground hover:bg-accent/60 hover:text-foreground",
                      )}
                    >
                      {value === "all" ? "All" : STATUS_META[value].label}
                      <span className="ml-1.5 text-subtle-foreground tabular-nums">{counts[value]}</span>
                    </button>
                  ))}
                </div>
              </div>

              {visible.length === 0 ? (
                <div className="rounded-lg border border-border px-6 py-12 text-center">
                  <p className="text-base text-muted-foreground">No documents match your filters.</p>
                  <Button variant="link" size="sm" className="mt-1" onClick={clearFilters}>
                    Clear filters
                  </Button>
                </div>
              ) : (
                <div className="overflow-hidden rounded-lg border border-border">
                  <table className="w-full text-base">
                    <caption className="sr-only">Your documents</caption>
                    <thead className="hidden bg-surface text-left text-sm text-muted-foreground sm:table-header-group">
                      <tr>
                        <th scope="col" className="px-4 py-2 font-medium">
                          Name
                        </th>
                        <th scope="col" className="px-4 py-2 font-medium">
                          Status
                        </th>
                        <th scope="col" className="hidden px-4 py-2 text-right font-medium md:table-cell">
                          Size
                        </th>
                        <th scope="col" className="hidden px-4 py-2 font-medium lg:table-cell">
                          Added
                        </th>
                        <th scope="col" className="w-28 px-2 py-2">
                          <span className="sr-only">Actions</span>
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {visible.map((doc) => (
                        <tr
                          key={doc.id}
                          className="border-t border-border first:border-t-0 hover:bg-surface/60 sm:first:border-t"
                        >
                          <td className="w-full max-w-0 px-4 py-2.5">
                            <div className="flex items-center gap-3">
                              <FileText aria-hidden className="size-4 shrink-0 text-muted-foreground" />
                              <div className="min-w-0">
                                <p className="truncate font-medium" title={doc.filename}>
                                  {doc.filename}
                                </p>
                                <p className="truncate text-sm text-muted-foreground">
                                  {formatContentType(doc.content_type)}
                                  <span className="md:hidden"> · {formatBytes(doc.file_size)}</span>
                                  {doc.page_count != null && (
                                    <span>
                                      {" "}
                                      · {doc.page_count} {doc.page_count === 1 ? "page" : "pages"}
                                    </span>
                                  )}
                                  <span className="sm:hidden"> · {STATUS_META[doc.status].label}</span>
                                </p>
                                {doc.error_message && (
                                  <p className="text-sm text-destructive">{doc.error_message}</p>
                                )}
                              </div>
                            </div>
                          </td>
                          <td className="hidden px-4 py-2.5 whitespace-nowrap sm:table-cell">
                            <StatusBadge status={doc.status} />
                          </td>
                          <td className="hidden px-4 py-2.5 text-right whitespace-nowrap text-muted-foreground tabular-nums md:table-cell">
                            {formatBytes(doc.file_size)}
                          </td>
                          <td className="hidden px-4 py-2.5 whitespace-nowrap text-muted-foreground lg:table-cell">
                            <time dateTime={doc.created_at} title={formatFullDate(doc.created_at)}>
                              {dateFormat.format(new Date(doc.created_at))}
                            </time>
                          </td>
                          <td className="px-2 py-2.5 text-right whitespace-nowrap">
                            <DocumentActions document={doc} onDelete={() => setToDelete(doc)} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="mt-3 flex items-center justify-between gap-3 text-sm text-muted-foreground">
                <p aria-live="polite">
                  {filtering
                    ? `${visible.length} of ${documents.length} loaded documents`
                    : `${documents.length} document${documents.length === 1 ? "" : "s"}`}
                </p>
                {query.hasNextPage && (
                  <Button
                    variant="ghost"
                    size="sm"
                    loading={query.isFetchingNextPage}
                    onClick={() => void query.fetchNextPage()}
                  >
                    Load more
                  </Button>
                )}
              </div>
            </>
          )}
        </div>
      </div>

      {toDelete && <DeleteDocumentDialog document={toDelete} onClose={() => setToDelete(null)} />}
    </div>
  );
}

/** Announce documents that finish processing while the page is open. */
function useFinishedNotices(documents: Document[]) {
  const previous = React.useRef(new Map<string, DocumentStatus>());
  React.useEffect(() => {
    for (const doc of documents) {
      const before = previous.current.get(doc.id);
      if (before === "pending" || before === "processing") {
        if (doc.status === "ready") toast.success(`${doc.filename} is ready to ask about`);
        if (doc.status === "failed") toast.error(`${doc.filename} couldn't be processed`);
      }
    }
    previous.current = new Map(documents.map((doc) => [doc.id, doc.status]));
  }, [documents]);
}

function DocumentActions({ document, onDelete }: { document: Document; onDelete: () => void }) {
  const navigate = useNavigate();
  const reprocess = useReprocessDocument();
  const [downloading, setDownloading] = React.useState(false);

  const download = async () => {
    setDownloading(true);
    try {
      await downloadDocument(document);
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setDownloading(false);
    }
  };

  return (
    <>
      {document.status === "ready" && (
        <Tooltip content="Ask about this document">
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label={`Ask about ${document.filename}`}
            onClick={() => {
              startDraftAbout(document.filename);
              void navigate("/");
            }}
          >
            <MessageSquare />
          </Button>
        </Tooltip>
      )}
      {document.status === "failed" && (
        <Tooltip content="Try again">
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label={`Process ${document.filename} again`}
            disabled={reprocess.isPending}
            onClick={() =>
              reprocess.mutate(document.id, { onError: (error) => toast.error(errorMessage(error)) })
            }
          >
            <RotateCw />
          </Button>
        </Tooltip>
      )}
      <Tooltip content="Download">
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label={`Download ${document.filename}`}
          disabled={downloading}
          onClick={() => void download()}
        >
          <Download />
        </Button>
      </Tooltip>
      <Tooltip content="Delete">
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label={`Delete ${document.filename}`}
          onClick={onDelete}
          className="text-muted-foreground hover:text-destructive"
        >
          <Trash2 />
        </Button>
      </Tooltip>
    </>
  );
}

function DeleteDocumentDialog({ document, onClose }: { document: Document; onClose: () => void }) {
  const remove = useDeleteDocument();
  return (
    <ConfirmDialog
      open
      onOpenChange={(open) => !open && onClose()}
      title="Delete document?"
      description={
        <>
          <span className="font-medium break-all text-foreground">{document.filename}</span> and its file will
          be permanently deleted. Replies that cite it stay, without the quoted passages.
        </>
      }
      confirmLabel="Delete"
      destructive
      loading={remove.isPending}
      onConfirm={() =>
        remove.mutate(document.id, {
          onSuccess: () => {
            onClose();
            toast.success("Document deleted");
          },
          onError: (error) => toast.error(errorMessage(error)),
        })
      }
    />
  );
}

function DocumentsSkeleton() {
  return (
    <div
      role="status"
      aria-label="Loading documents"
      className="overflow-hidden rounded-lg border border-border"
    >
      {[0, 1, 2, 3].map((row) => (
        <div
          key={row}
          className="flex items-center gap-3 border-t border-border px-4 py-3.5 first:border-t-0"
        >
          <Skeleton className="size-4" />
          <div className="flex-1 space-y-1.5">
            <Skeleton className="h-3.5 w-2/5" />
            <Skeleton className="h-3 w-1/5" />
          </div>
          <Skeleton className="hidden h-3.5 w-16 sm:block" />
        </div>
      ))}
    </div>
  );
}
