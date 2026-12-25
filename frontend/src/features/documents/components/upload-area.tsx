import { CircleAlert, Upload as UploadIcon, X } from "lucide-react";
import * as React from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

import { ACCEPTED_EXTENSIONS } from "../upload";
import type { Upload } from "../use-uploads";

/** Drop target plus a normal button, so it works with mouse, touch and keyboard. */
export function UploadArea({ onFiles, large }: { onFiles: (files: File[]) => void; large: boolean }) {
  const input = React.useRef<HTMLInputElement>(null);
  const [over, setOver] = React.useState(false);
  return (
    <div
      onDragOver={(event) => {
        event.preventDefault();
        setOver(true);
      }}
      onDragLeave={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setOver(false);
      }}
      onDrop={(event) => {
        event.preventDefault();
        setOver(false);
        const files = [...event.dataTransfer.files];
        if (files.length) onFiles(files);
      }}
      className={cn(
        "flex flex-col items-center gap-3 rounded-lg border border-dashed px-6 text-center transition-colors",
        large ? "py-14" : "py-5 sm:flex-row sm:text-left",
        over ? "border-ring bg-accent" : "border-border-strong",
      )}
    >
      <div className="flex-1">
        <p className="font-medium">{large ? "No documents yet" : "Add documents"}</p>
        <p className="mt-0.5 text-sm text-muted-foreground">
          <span className="hidden sm:inline">Drop files here or choose them. </span>
          PDF, Word (.docx), text or Markdown, up to 25 MB each.
        </p>
      </div>
      <Button onClick={() => input.current?.click()} variant={large ? "primary" : "secondary"}>
        <UploadIcon />
        Upload files
      </Button>
      <input
        ref={input}
        type="file"
        multiple
        hidden
        accept={ACCEPTED_EXTENSIONS.join(",")}
        aria-label="Choose files to upload"
        onChange={(event) => {
          const files = [...(event.target.files ?? [])];
          event.target.value = ""; // so the same file can be chosen again
          if (files.length) onFiles(files);
        }}
      />
    </div>
  );
}

export function UploadList({ uploads, onDismiss }: { uploads: Upload[]; onDismiss: (id: number) => void }) {
  if (uploads.length === 0) return null;
  return (
    <ul className="mt-3 space-y-2" aria-label="Uploads">
      {uploads.map((upload) => {
        const percent = Math.round(upload.progress * 100);
        return (
          <li key={upload.id} className="rounded-md border border-border px-3 py-2">
            <div className="flex items-center gap-2">
              {upload.error && <CircleAlert aria-hidden className="size-4 shrink-0 text-destructive" />}
              <span className="min-w-0 flex-1 truncate text-sm font-medium">{upload.name}</span>
              {upload.error ? (
                <Button
                  variant="ghost"
                  size="icon-sm"
                  aria-label={`Dismiss ${upload.name}`}
                  onClick={() => onDismiss(upload.id)}
                >
                  <X />
                </Button>
              ) : (
                <span className="text-sm text-muted-foreground tabular-nums">
                  {percent === 0 ? "Waiting…" : percent === 100 ? "Finishing…" : `${percent}%`}
                </span>
              )}
            </div>
            {upload.error ? (
              <p role="alert" className="mt-0.5 text-sm text-destructive">
                {upload.error}
              </p>
            ) : (
              <progress
                value={percent}
                max={100}
                aria-label={`Uploading ${upload.name}`}
                className="upload-progress mt-1.5 block h-1 w-full"
              />
            )}
          </li>
        );
      })}
    </ul>
  );
}
