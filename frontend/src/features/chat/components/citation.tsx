import { FileText } from "lucide-react";
import * as React from "react";

import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import type { Citation } from "@/lib/api/types";

import { citationLocation } from "../citations";

function CitationDetails({ citation }: { citation: Citation }) {
  const location = citationLocation(citation);
  return (
    <>
      <div className="border-b border-border px-4 py-2.5">
        <p className="text-sm font-medium break-words">{citation.filename}</p>
        {location && <p className="text-sm text-muted-foreground">{location}</p>}
      </div>
      {citation.document_id ? (
        <p
          tabIndex={0}
          role="region"
          aria-label="Cited passage"
          className="max-h-64 overflow-y-auto px-4 py-3 text-sm break-words whitespace-pre-wrap"
        >
          {citation.snippet}
        </p>
      ) : (
        <p className="px-4 py-3 text-sm text-muted-foreground">
          This document was deleted, so the passage is no longer available.
        </p>
      )}
    </>
  );
}

/** The small number after a cited statement. Opens the passage it refers to. */
export function CitationChip({ citation }: { citation: Citation }) {
  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          type="button"
          aria-label={`Source ${citation.marker}: ${citation.filename}`}
          className="mx-0.5 inline-flex h-[1.35em] min-w-[1.35em] items-center justify-center rounded bg-muted px-1 align-[0.1em] text-xs font-medium text-muted-foreground tabular-nums hover:bg-accent hover:text-foreground focus-visible:outline-2 focus-visible:outline-ring data-[state=open]:bg-primary data-[state=open]:text-primary-foreground"
        >
          {citation.marker}
        </button>
      </PopoverTrigger>
      <PopoverContent aria-label={`Source ${citation.marker}`}>
        <CitationDetails citation={citation} />
      </PopoverContent>
    </Popover>
  );
}

export function SourcesList({ citations }: { citations: Citation[] }) {
  const id = React.useId();
  if (citations.length === 0) return null;
  return (
    <section aria-labelledby={id} className="mt-4 border-t border-border pt-3">
      <h3 id={id} className="mb-1.5 text-sm font-medium text-muted-foreground">
        Sources
      </h3>
      <ol className="space-y-0.5">
        {citations.map((citation) => {
          const location = citationLocation(citation);
          return (
            <li key={citation.marker}>
              <Popover>
                <PopoverTrigger asChild>
                  <button
                    type="button"
                    className="-ml-1.5 flex max-w-full items-center gap-2 rounded-md px-1.5 py-1 text-left text-sm hover:bg-accent focus-visible:outline-2 focus-visible:outline-ring"
                  >
                    <span className="w-4 shrink-0 text-right text-muted-foreground tabular-nums">
                      {citation.marker}
                    </span>
                    <FileText aria-hidden className="size-3.5 shrink-0 text-muted-foreground" />
                    <span className="truncate">{citation.filename}</span>
                    {location && <span className="truncate text-muted-foreground">{location}</span>}
                  </button>
                </PopoverTrigger>
                <PopoverContent align="start" aria-label={`Source ${citation.marker}`}>
                  <CitationDetails citation={citation} />
                </PopoverContent>
              </Popover>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
