import { Ellipsis, Pencil, Trash2 } from "lucide-react";
import * as React from "react";
import { NavLink } from "react-router";
import { toast } from "sonner";

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { errorMessage } from "@/lib/api/errors";
import type { ChatSession } from "@/lib/api/types";
import { cn } from "@/lib/utils";

import { useRenameSession } from "../queries";
import { DeleteSessionDialog, RenameInput } from "./session-actions";

export function SessionItem({ session, onNavigate }: { session: ChatSession; onNavigate?: () => void }) {
  const [renaming, setRenaming] = React.useState(false);
  const [confirmDelete, setConfirmDelete] = React.useState(false);
  const rename = useRenameSession();

  if (renaming) {
    return (
      <RenameInput
        initial={session.title}
        onCancel={() => setRenaming(false)}
        onSubmit={(title) => {
          setRenaming(false);
          rename.mutate(
            { id: session.id, title },
            { onError: (error) => toast.error(`Couldn't rename: ${errorMessage(error)}`) },
          );
        }}
        className="h-8 w-full rounded-md border border-ring bg-background px-2 text-base outline-none"
      />
    );
  }

  const title = rename.isPending && rename.variables ? rename.variables.title : session.title;

  return (
    <div className="group relative">
      <NavLink
        to={`/c/${session.id}`}
        onClick={onNavigate}
        className={({ isActive }) =>
          cn(
            "flex h-8 items-center rounded-md pr-8 pl-2 text-base text-foreground/85 transition-colors hover:bg-accent hover:text-foreground",
            isActive && "bg-accent font-medium text-foreground",
          )
        }
      >
        <span className="truncate">{title}</span>
      </NavLink>
      <DropdownMenu>
        <DropdownMenuTrigger
          aria-label={`Options for ${title}`}
          className={cn(
            "absolute top-1/2 right-1 flex size-6 -translate-y-1/2 items-center justify-center rounded text-muted-foreground",
            "opacity-0 group-focus-within:opacity-100 group-hover:opacity-100 hover:bg-border/60 hover:text-foreground",
            "focus-visible:opacity-100 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none",
            "data-[state=open]:bg-border/60 data-[state=open]:opacity-100",
            "[@media(hover:none)]:opacity-100",
          )}
        >
          <Ellipsis className="size-4" />
        </DropdownMenuTrigger>
        <DropdownMenuContent align="start" className="w-44">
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
    </div>
  );
}
