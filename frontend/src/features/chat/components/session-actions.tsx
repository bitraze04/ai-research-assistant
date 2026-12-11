import * as React from "react";
import { useMatch, useNavigate } from "react-router";
import { toast } from "sonner";

import { ConfirmDialog } from "@/components/ui/alert-dialog";
import { errorMessage } from "@/lib/api/errors";
import type { ChatSession } from "@/lib/api/types";

import { useDeleteSession } from "../queries";

/** Delete confirmation for a session; navigates home if it was open. */
export function DeleteSessionDialog({
  session,
  open,
  onOpenChange,
}: {
  session: Pick<ChatSession, "id" | "title">;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const remove = useDeleteSession();
  const navigate = useNavigate();
  const viewing = useMatch("/c/:sessionId")?.params.sessionId === session.id;

  return (
    <ConfirmDialog
      open={open}
      onOpenChange={onOpenChange}
      title="Delete conversation?"
      description={
        <>
          <span className="font-medium text-foreground">“{session.title}”</span> and all its messages will be
          permanently deleted.
        </>
      }
      confirmLabel="Delete"
      destructive
      loading={remove.isPending}
      onConfirm={() =>
        remove.mutate(session.id, {
          onSuccess: () => {
            onOpenChange(false);
            if (viewing) void navigate("/", { replace: true });
            toast.success("Conversation deleted");
          },
          onError: (error) => toast.error(errorMessage(error)),
        })
      }
    />
  );
}

export const TITLE_MAX_LENGTH = 255;

/** Inline title editor: Enter saves, Esc cancels, blur saves. */
export function RenameInput({
  initial,
  onSubmit,
  onCancel,
  className,
}: {
  initial: string;
  onSubmit: (title: string) => void;
  onCancel: () => void;
  className?: string;
}) {
  const [value, setValue] = React.useState(initial);
  const done = React.useRef(false);

  const finish = (save: boolean) => {
    if (done.current) return;
    done.current = true;
    const title = value.trim();
    if (save && title && title !== initial) onSubmit(title);
    else onCancel();
  };

  return (
    <input
      autoFocus
      aria-label="Conversation title"
      value={value}
      maxLength={TITLE_MAX_LENGTH}
      onChange={(event) => setValue(event.target.value)}
      onFocus={(event) => event.target.select()}
      onBlur={() => finish(true)}
      onKeyDown={(event) => {
        if (event.key === "Enter") {
          event.preventDefault();
          finish(true);
        } else if (event.key === "Escape") {
          event.preventDefault();
          finish(false);
        }
      }}
      className={className}
    />
  );
}
