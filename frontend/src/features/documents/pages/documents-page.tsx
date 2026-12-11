import { FileText, Search, Trash2 } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";

import { PageHeader } from "@/components/layout/page-header";
import { ConfirmDialog } from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Tooltip } from "@/components/ui/tooltip";
import { errorMessage } from "@/lib/api/errors";
import type { Document, DocumentStatus } from "@/lib/api/types";
import { formatFullDate } from "@/lib/dates";
import { useDocumentTitle } from "@/lib/use-document-title";
import { formatBytes, formatContentType } from "@/lib/format";
import { cn } from "@/lib/utils";

import { useDeleteDocument, useDocuments } from "../api";
import { StatusBadge } from "../components/status-badge";
import { STATUS_META } from "../status";

type StatusFilter = DocumentStatus | "all";
const FILTERS: StatusFilter[] = ["all", "ready", "processing", "pending", "failed"];
const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });

export function DocumentsPage() {
  useDocumentTitle("Documents");
  const query = useDocuments();
  const documents = React.useMemo(() => query.data?.pages.flat() ?? [], [query.data]);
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
            Files registered to your account. The assistant can look these up when you ask about your
            documents.
          </p>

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
          ) : documents.length === 0 ? (
            <div className="flex flex-col items-center rounded-lg border border-dashed border-border-strong px-6 py-16 text-center">
              <span className="mb-3 flex size-10 items-center justify-center rounded-full bg-muted">
                <FileText className="size-5 text-muted-foreground" />
              </span>
              <p className="font-medium">No documents yet</p>
              <p className="mt-1 max-w-sm text-base text-muted-foreground">
                Uploading files from the app isn't available yet. Documents added to your account will be
                listed here.
              </p>
            </div>
          ) : (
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
                        <th scope="col" className="w-12 px-2 py-2">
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
                          <td className="max-w-0 px-4 py-2.5">
                            <div className="flex items-center gap-3">
                              <FileText aria-hidden className="size-4 shrink-0 text-muted-foreground" />
                              <div className="min-w-0">
                                <p className="truncate font-medium" title={doc.filename}>
                                  {doc.filename}
                                </p>
                                <p className="truncate text-sm text-muted-foreground">
                                  {formatContentType(doc.content_type)}
                                  <span className="md:hidden"> · {formatBytes(doc.file_size)}</span>
                                  <span className="sm:hidden"> · {STATUS_META[doc.status].label}</span>
                                </p>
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
                          <td className="px-2 py-2.5 text-right">
                            <Tooltip content="Delete">
                              <Button
                                variant="ghost"
                                size="icon-sm"
                                aria-label={`Delete ${doc.filename}`}
                                onClick={() => setToDelete(doc)}
                                className="text-muted-foreground hover:text-destructive"
                              >
                                <Trash2 />
                              </Button>
                            </Tooltip>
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

function DeleteDocumentDialog({ document, onClose }: { document: Document; onClose: () => void }) {
  const remove = useDeleteDocument();
  return (
    <ConfirmDialog
      open
      onOpenChange={(open) => !open && onClose()}
      title="Delete document?"
      description={
        <>
          <span className="font-medium break-all text-foreground">{document.filename}</span> will be
          permanently removed from your account.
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
