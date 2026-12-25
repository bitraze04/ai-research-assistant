import * as React from "react";
import { useNavigate } from "react-router";

import { Alert } from "@/components/ui/alert";
import { useAuth } from "@/features/auth/auth-context";
import { errorMessage } from "@/lib/api/errors";
import { useDocumentTitle } from "@/lib/use-document-title";
import { useOnline } from "@/lib/use-online";

import { ChatHeader } from "../components/chat-header";
import { Composer, type ComposerHandle } from "../components/composer";
import { NEW_CHAT_DRAFT, useDraft } from "../drafts";
import { useCreateSession } from "../queries";
import { useSendMessage } from "../send-message";

/** Starters that only use what the backend can actually do (see app/application/tools). */
const STARTERS = [
  { label: "Which documents do I have?", text: "Which documents do I have, and what state are they in?" },
  { label: "Ask about my documents", text: "According to my documents, " },
  { label: "Search my past conversations", text: "Search my past conversations for " },
  { label: "Explain a concept", text: "Explain, step by step and with an example: " },
];

/**
 * Empty workspace. The session is created on first send (not on visit), so
 * opening "New chat" never leaves empty conversations behind.
 */
export function NewChatPage() {
  useDocumentTitle("New chat");
  const { user } = useAuth();
  const navigate = useNavigate();
  const online = useOnline();
  const [draft, setDraft] = useDraft(NEW_CHAT_DRAFT);
  const composer = React.useRef<ComposerHandle>(null);
  const create = useCreateSession();
  const send = useSendMessage();

  const start = (content: string) => {
    create.mutate(undefined, {
      onSuccess: (session) => {
        send.mutate({ sessionId: session.id, content });
        setDraft("");
        void navigate(`/c/${session.id}`);
      },
    });
  };

  const name = user?.email.split("@")[0];

  return (
    <div className="flex h-full flex-col">
      <ChatHeader />
      <div className="flex flex-1 flex-col items-center justify-center overflow-y-auto px-4 pb-[12vh]">
        <div className="w-full max-w-[760px] animate-fade-in">
          <h1 className="mb-6 text-center text-2xl font-semibold tracking-tight text-balance">
            What would you like to explore{name ? `, ${name}` : ""}?
          </h1>
          {create.isError && (
            <Alert className="mb-3">Couldn't start a conversation. {errorMessage(create.error)}</Alert>
          )}
          <Composer
            ref={composer}
            value={draft}
            onChange={setDraft}
            onSubmit={start}
            busy={create.isPending}
            blockedReason={online ? undefined : "You're offline"}
            autoFocus
          />
          <ul className="mt-4 flex flex-wrap justify-center gap-2" aria-label="Suggestions">
            {STARTERS.map((starter) => (
              <li key={starter.label}>
                <button
                  type="button"
                  onClick={() => {
                    setDraft(starter.text);
                    composer.current?.focus();
                  }}
                  className="h-8 rounded-full border border-border bg-background px-3 text-sm text-muted-foreground transition-colors hover:border-border-strong hover:text-foreground"
                >
                  {starter.label}
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
