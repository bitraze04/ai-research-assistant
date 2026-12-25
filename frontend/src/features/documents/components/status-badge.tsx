import type { DocumentStatus } from "@/lib/api/types";
import { cn } from "@/lib/utils";

import { STATUS_META } from "../status";

export function StatusBadge({ status }: { status: DocumentStatus }) {
  const meta = STATUS_META[status];
  const Icon = meta.icon;
  return (
    <span className="inline-flex items-center gap-1.5 text-sm text-foreground">
      <Icon
        aria-hidden
        className={cn(
          "size-3.5 shrink-0",
          meta.className,
          status === "processing" && "animate-spin motion-reduce:animate-none",
        )}
      />
      {meta.label}
    </span>
  );
}
