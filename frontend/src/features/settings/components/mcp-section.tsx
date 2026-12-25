import { Check, Copy, KeyRound } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { errorMessage } from "@/lib/api/errors";
import { useCopy } from "@/lib/use-copy";

import { useCreateMcpKey, useDeleteMcpKey, useMcpKey } from "../api";

const createdOn = new Intl.DateTimeFormat(undefined, { dateStyle: "long" });

function CopyRow({ label, value }: { label: string; value: string }) {
  const { copied, copy } = useCopy();
  return (
    <div>
      <p className="text-sm text-muted-foreground">{label}</p>
      <div className="mt-1 flex items-start gap-2">
        <code className="min-w-0 flex-1 rounded-lg border border-border bg-surface px-3 py-2 font-mono text-sm break-all">
          {value}
        </code>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => void copy(value)}
          aria-label={copied ? "Copied" : `Copy ${label.toLowerCase()}`}
        >
          {copied ? <Check /> : <Copy />}
        </Button>
      </div>
    </div>
  );
}

export function McpSection() {
  const status = useMcpKey();
  const create = useCreateMcpKey();
  const remove = useDeleteMcpKey();
  const url = `${window.location.origin}/api/v1/mcp`;

  if (status.isPending) return <Skeleton className="h-20 rounded-lg" />;
  if (status.isError) {
    return (
      <div className="rounded-lg border border-border px-4 py-6 text-center">
        <p className="text-base text-muted-foreground">{errorMessage(status.error)}</p>
        <Button className="mt-3" variant="secondary" size="sm" onClick={() => void status.refetch()}>
          Try again
        </Button>
      </div>
    );
  }

  const createdAt = status.data.created_at;
  const newKey = createdAt ? create.data?.key : undefined;
  const error = create.error ?? remove.error;

  return (
    <div className="space-y-4">
      <CopyRow label="Server address" value={url} />
      {newKey && (
        <div role="status" className="space-y-4 rounded-lg border border-primary bg-surface-raised p-4">
          <p className="text-base font-medium">Copy your key now. You won't be able to see it again.</p>
          <CopyRow label="Key" value={newKey} />
          <CopyRow
            label="Command for Claude Code"
            value={`claude mcp add --transport http research ${url} --header "Authorization: Bearer ${newKey}"`}
          />
          <p className="text-sm text-muted-foreground">
            Anyone with this key can read your documents and conversations. The AI app you connect receives
            what it searches for.
          </p>
        </div>
      )}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-base text-muted-foreground">
          {createdAt
            ? `Key created on ${createdOn.format(new Date(createdAt))}. Replacing it disconnects apps that use it.`
            : "You don't have a key yet."}
        </p>
        <div className="flex gap-2">
          {createdAt && (
            <Button
              variant="secondary"
              loading={remove.isPending}
              disabled={create.isPending}
              onClick={() => remove.mutate()}
            >
              Remove key
            </Button>
          )}
          <Button
            variant="secondary"
            loading={create.isPending}
            disabled={remove.isPending}
            onClick={() => create.mutate()}
          >
            {!create.isPending && <KeyRound />}
            {createdAt ? "Replace key" : "Create key"}
          </Button>
        </div>
      </div>
      {error && (
        <p role="alert" className="text-base text-destructive">
          {errorMessage(error)}
        </p>
      )}
    </div>
  );
}
