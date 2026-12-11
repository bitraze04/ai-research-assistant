import * as React from "react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { errorMessage } from "@/lib/api/errors";
import { groupByDate } from "@/lib/dates";

import { useSessions } from "../queries";
import { SessionItem } from "./session-item";

export function SessionList({ onNavigate }: { onNavigate?: () => void }) {
  const query = useSessions();
  const sessions = React.useMemo(() => query.data?.pages.flat() ?? [], [query.data]);
  const groups = React.useMemo(() => groupByDate(sessions, (s) => s.updated_at), [sessions]);

  if (query.isPending) {
    return (
      <div className="space-y-1 px-1 pt-3" aria-label="Loading conversations" role="status">
        <Skeleton className="mb-3 h-3 w-16" />
        {[72, 56, 84, 64, 48].map((width) => (
          <Skeleton key={width} className="h-7" style={{ width: `${width}%` }} />
        ))}
      </div>
    );
  }

  if (query.isError) {
    return (
      <div className="px-2 pt-4 text-sm text-muted-foreground">
        <p>{errorMessage(query.error)}</p>
        <Button variant="link" size="sm" className="mt-1" onClick={() => void query.refetch()}>
          Try again
        </Button>
      </div>
    );
  }

  if (sessions.length === 0) {
    return (
      <p className="px-3 pt-4 text-sm text-muted-foreground">
        No conversations yet. Your chats will appear here.
      </p>
    );
  }

  return (
    <div className="space-y-4 pt-2">
      {groups.map((group) => (
        <section key={group.label} aria-labelledby={`group-${group.label}`}>
          <h2
            id={`group-${group.label}`}
            className="px-2 pb-1 text-2xs font-medium tracking-wide text-subtle-foreground uppercase"
          >
            {group.label}
          </h2>
          <ul className="space-y-px">
            {group.items.map((session) => (
              <li key={session.id}>
                <SessionItem session={session} onNavigate={onNavigate} />
              </li>
            ))}
          </ul>
        </section>
      ))}
      {query.hasNextPage && (
        <Button
          variant="ghost"
          size="sm"
          className="w-full"
          loading={query.isFetchingNextPage}
          onClick={() => void query.fetchNextPage()}
        >
          Load older conversations
        </Button>
      )}
    </div>
  );
}
