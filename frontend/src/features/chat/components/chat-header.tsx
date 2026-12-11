import { Ellipsis, Pencil, Trash2 } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";

import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Tooltip } from "@/components/ui/tooltip";
import { errorMessage } from "@/lib/api/errors";
import type { ChatSession } from "@/lib/api/types";

import { useRenameSession } from "../queries";
import { DeleteSessionDialog, RenameInput } from "./session-actions";

export function ChatHeader({ session }: { session?: ChatSession }) {
  const [renaming, setRenaming] = React.useState(false);
  const [confirmDelete, setConfirmDelete] = React.useState(false);
  const rename = useRenameSession();
  const title = rename.isPending && rename.variables ? rename.variables.title : session?.title;

  const actions = session && (
    <>
      <DropdownMenu>
        <Tooltip content="Conversation options" side="bottom">
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" aria-label="Conversation options">
              <Ellipsis />
            </Button>
          </DropdownMenuTrigger>
        </Tooltip>
        <DropdownMenuContent align="end" className="w-44">
          <DropdownMenuItem onSelect={() => setRenaming(true)}>
            <Pencil />
            Rename
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem destructive onSelect={() => setConfirmDelete(true)}>
            <Trash2 />
            Delete
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <DeleteSessionDialog session={session} open={confirmDelete} onOpenChange={setConfirmDelete} />
    </>
  );

  return (
    <PageHeader actions={actions}>
      {session && renaming ? (
        <RenameInput
          initial={session.title}
          onCancel={() => setRenaming(false)}
          onSubmit={(next) => {
            setRenaming(false);
            rename.mutate(
              { id: session.id, title: next },
              { onError: (error) => toast.error(`Couldn't rename: ${errorMessage(error)}`) },
            );
          }}
          className="h-8 w-full max-w-md rounded-md border border-ring bg-background px-2 text-base font-medium outline-none"
        />
      ) : (
        title && <h1 className="truncate text-base font-medium">{title}</h1>
      )}
    </PageHeader>
  );
}
