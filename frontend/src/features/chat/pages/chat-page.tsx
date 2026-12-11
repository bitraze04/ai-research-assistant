import { ArrowDown, Info } from "lucide-react";
import * as React from "react";
import { Link, useParams } from "react-router";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { errorMessage, isApiError } from "@/lib/api/errors";
import { useDocumentTitle } from "@/lib/use-document-title";
import { useOnline } from "@/lib/use-online";

import { ChatHeader } from "../components/chat-header";
import { Composer, type ComposerHandle } from "../components/composer";
import { MessageView } from "../components/message";
import { FailedTurn, PendingTurn } from "../components/turn-status";
import { useDraft } from "../drafts";
import { useSession } from "../queries";
import { useLatestAsk, useSendMessage } from "../send-message";

const NEAR_BOTTOM_PX = 120;

export function ChatPage() {
  const { sessionId = "" } = useParams();
  // Remount per conversation so scroll position and local state reset cleanly.
  return <Conversation key={sessionId} sessionId={sessionId} />;
}

function Conversation({ sessionId }: { sessionId: string }) {
  const query = useSession(sessionId);
  const online = useOnline();
  useDocumentTitle(query.isError ? "Conversation not found" : query.data?.title);
  const send = useSendMessage();
  const ask = useLatestAsk(sessionId);
  const [draft, setDraft] = useDraft(sessionId);
  const composer = React.useRef<ComposerHandle>(null);
  const [dismissedAttempt, setDismissedAttempt] = React.useState<number | null>(null);

  const pending = ask?.status === "pending" ? ask : undefined;
  const failed =
    ask?.status === "error" && ask.error && ask.submittedAt !== dismissedAttempt ? ask : undefined;
  const truncated = ask?.status === "success" && ask.data?.truncated;

  const submit = (content: string) => {
    send.mutate({ sessionId, content });
    setDraft("");
  };

  // ── Scrolling: follow new content only while the reader is at the bottom.
  const scroller = React.useRef<HTMLDivElement>(null);
  const atBottom = React.useRef(true);
  const [showJump, setShowJump] = React.useState(false);
  const messageCount = query.data?.messages.length ?? 0;

  const scrollToBottom = React.useCallback((smooth = false) => {
    const el = scroller.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: smooth ? "smooth" : "auto" });
  }, []);

  React.useLayoutEffect(() => {
    if (atBottom.current) scrollToBottom();
  }, [messageCount, pending?.submittedAt, failed?.submittedAt, scrollToBottom]);

  // A new question always brings the reader down to it.
  React.useLayoutEffect(() => {
    if (pending) {
      atBottom.current = true;
      scrollToBottom();
    }
  }, [pending, scrollToBottom]);

  const onScroll = () => {
    const el = scroller.current;
    if (!el) return;
    const near = el.scrollHeight - el.scrollTop - el.clientHeight < NEAR_BOTTOM_PX;
    atBottom.current = near;
    setShowJump(!near);
  };

  if (query.isError) {
    const notFound = isApiError(query.error) && (query.error.status === 404 || query.error.status === 422);
    return (
      <div className="flex h-full flex-col">
        <ChatHeader />
        <div className="flex flex-1 flex-col items-center justify-center gap-3 px-6 pb-[12vh] text-center">
          <h1 className="text-lg font-semibold tracking-tight">
            {notFound ? "Conversation not found" : "Couldn't load this conversation"}
          </h1>
          <p className="max-w-sm text-base text-muted-foreground">
            {notFound ? "It may have been deleted, or the link is wrong." : errorMessage(query.error)}
          </p>
          {notFound ? (
            <Button asChild className="mt-1">
              <Link to="/">Start a new chat</Link>
            </Button>
          ) : (
            <Button className="mt-1" onClick={() => void query.refetch()} loading={query.isRefetching}>
              Try again
            </Button>
          )}
        </div>
      </div>
    );
  }

  const session = query.data;
  const empty = session && session.messages.length === 0 && !pending && !failed;

  return (
    <div className="flex h-full min-h-0 flex-col">
      <ChatHeader session={session} />

      <div className="relative min-h-0 flex-1">
        <div ref={scroller} onScroll={onScroll} className="h-full overflow-y-auto" aria-busy={!!pending}>
          <div className="mx-auto flex w-full max-w-[760px] flex-col gap-7 px-4 pt-4 pb-8 sm:px-6">
            {!session ? (
              <ConversationSkeleton />
            ) : (
              <>
                <h2 className="sr-only">Messages</h2>
                {session.messages.map((message) => (
                  <MessageView key={message.id} message={message} />
                ))}
                {truncated && (
                  <p className="flex items-center gap-2 text-xs text-subtle-foreground">
                    <Info className="size-3.5" />
                    This reply was cut short because it reached the maximum length. Ask it to continue.
                  </p>
                )}
                {pending?.variables && (
                  <PendingTurn content={pending.variables.content} submittedAt={pending.submittedAt} />
                )}
                {failed?.variables && failed.error && (
                  <FailedTurn
                    key={failed.submittedAt}
                    content={failed.variables.content}
                    error={failed.error}
                    onRetry={() => send.mutate(failed.variables!)}
                    onEdit={() => {
                      setDismissedAttempt(failed.submittedAt);
                      setDraft(failed.variables!.content);
                      composer.current?.focus();
                    }}
                  />
                )}
                {empty && (
                  <p className="py-16 text-center text-base text-muted-foreground">
                    No messages yet. Ask something to get started.
                  </p>
                )}
              </>
            )}
          </div>
        </div>
        {showJump && (
          <Button
            variant="secondary"
            size="icon"
            className="absolute bottom-3 left-1/2 -translate-x-1/2 rounded-full shadow-md"
            onClick={() => scrollToBottom(true)}
            aria-label="Scroll to latest message"
          >
            <ArrowDown />
          </Button>
        )}
      </div>

      <div className="shrink-0 px-4 pb-4 sm:px-6">
        <div className="mx-auto w-full max-w-[760px]">
          <Composer
            ref={composer}
            value={draft}
            onChange={setDraft}
            onSubmit={submit}
            placeholder="Reply…"
            blockedReason={
              !online
                ? "You're offline"
                : pending
                  ? "Waiting for the reply…"
                  : !session
                    ? "Loading…"
                    : undefined
            }
            autoFocus
          />
          <p className="mt-2 text-center text-2xs text-subtle-foreground">
            Answers are generated by AI and can be wrong. Check important facts.
          </p>
        </div>
      </div>
    </div>
  );
}

function ConversationSkeleton() {
  return (
    <div role="status" aria-label="Loading conversation" className="flex flex-col gap-7">
      <Skeleton className="ml-auto h-10 w-2/5 rounded-2xl" />
      <div className="space-y-2.5">
        <Skeleton className="h-4 w-11/12" />
        <Skeleton className="h-4 w-4/5" />
        <Skeleton className="h-4 w-3/5" />
      </div>
      <Skeleton className="ml-auto h-10 w-1/3 rounded-2xl" />
      <div className="space-y-2.5">
        <Skeleton className="h-4 w-5/6" />
        <Skeleton className="h-4 w-2/3" />
      </div>
    </div>
  );
}
