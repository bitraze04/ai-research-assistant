import { CircleAlert, Pencil, RotateCw } from "lucide-react";
import * as React from "react";

import { Button } from "@/components/ui/button";
import { type ApiError, errorMessage } from "@/lib/api/errors";

import { UserBubble } from "./message";

function useSecondsSince(start: number, active = true): number {
  const [now, setNow] = React.useState(() => Date.now());
  React.useEffect(() => {
    if (!active) return;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [active]);
  return Math.max(0, Math.floor((now - start) / 1000));
}

/** The question being answered, plus a quiet progress indicator. */
export function PendingTurn({ content, submittedAt }: { content: string; submittedAt: number }) {
  const seconds = useSecondsSince(submittedAt);
  return (
    <>
      <UserBubble content={content} />
      <div
        role="status"
        aria-live="polite"
        className="flex items-center gap-2.5 text-base text-muted-foreground"
      >
        <span className="flex gap-1" aria-hidden>
          {[0, 150, 300].map((delay) => (
            <span
              key={delay}
              className="size-1.5 animate-pulse rounded-full bg-muted-foreground/70"
              style={{ animationDelay: `${delay}ms` }}
            />
          ))}
        </span>
        <span>
          {seconds < 12 ? "Thinking…" : "Still working. Answers that use tools can take a little longer."}
        </span>
      </div>
    </>
  );
}

/**
 * The backend stored nothing for a failed request, so the question is shown
 * here (not in the history) with options to retry or edit it.
 */
export function FailedTurn({
  content,
  error,
  onRetry,
  onEdit,
}: {
  content: string;
  error: ApiError;
  onRetry: () => void;
  onEdit: () => void;
}) {
  // Give this component a key per attempt so the countdown restarts.
  const [failedAt] = React.useState(() => Date.now());
  const waitFor = error.retryAfterSeconds ?? 0;
  const elapsed = useSecondsSince(failedAt, waitFor > 0);
  const remaining = Math.max(0, waitFor - elapsed);
  const canRetry = error.code !== "llm_not_configured";

  return (
    <>
      <UserBubble content={content} className="opacity-70" />
      <div
        role="alert"
        className="flex flex-col gap-3 rounded-lg border border-destructive/25 bg-destructive-soft px-4 py-3 sm:flex-row sm:items-center"
      >
        <div className="flex min-w-0 flex-1 gap-2.5 text-base">
          <CircleAlert className="mt-0.5 size-4 shrink-0 text-destructive" />
          <div className="min-w-0">
            <p className="font-medium text-foreground">This message wasn't sent</p>
            <p className="text-muted-foreground">{errorMessage(error)}</p>
          </div>
        </div>
        <div className="flex shrink-0 gap-2">
          <Button variant="ghost" size="sm" onClick={onEdit}>
            <Pencil />
            Edit
          </Button>
          {canRetry && (
            <Button variant="secondary" size="sm" onClick={onRetry} disabled={remaining > 0}>
              <RotateCw />
              {remaining > 0 ? `Retry in ${remaining}s` : "Retry"}
            </Button>
          )}
        </div>
      </div>
    </>
  );
}
