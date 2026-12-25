import { Check, CircleAlert, Copy, Wrench } from "lucide-react";
import * as React from "react";

import { Button } from "@/components/ui/button";
import { Tooltip } from "@/components/ui/tooltip";
import { formatFullDate, formatMessageTime } from "@/lib/dates";
import type { Message, ToolCallSummary } from "@/lib/api/types";
import { useCopy } from "@/lib/use-copy";
import { cn } from "@/lib/utils";

import { textWithSources } from "../citations";
import { summarizeTools, toolLabel } from "../tools";
import { SourcesList } from "./citation";
import { Markdown } from "./markdown";

function Time({ iso }: { iso: string }) {
  return (
    <time dateTime={iso} title={formatFullDate(iso)} className="text-xs text-subtle-foreground">
      {formatMessageTime(iso)}
    </time>
  );
}

/** The user's message: plain text (never parsed as Markdown), right-aligned bubble. */
export function UserBubble({
  content,
  footer,
  className,
}: {
  content: string;
  footer?: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("flex flex-col items-end gap-1", className)}>
      <div className="max-w-[85%] rounded-2xl rounded-br-md bg-muted px-4 py-2.5 text-reading break-words whitespace-pre-wrap">
        {content}
      </div>
      {footer}
    </div>
  );
}

export function ToolChips({ calls }: { calls: ToolCallSummary[] }) {
  if (calls.length === 0) return null;
  return (
    <ul className="mb-2 flex flex-wrap gap-1.5" aria-label="Tools used">
      {summarizeTools(calls).map((tool) => (
        <li
          key={tool.name}
          className={cn(
            "inline-flex h-6 items-center gap-1.5 rounded-full border px-2.5 text-xs",
            tool.ok
              ? "border-border bg-surface text-muted-foreground"
              : "border-warning/30 bg-warning-soft text-foreground",
          )}
        >
          {tool.ok ? <Wrench className="size-3" /> : <CircleAlert className="size-3 text-warning" />}
          {toolLabel(tool)}
          {tool.count > 1 && <span className="text-subtle-foreground">×{tool.count}</span>}
          {!tool.ok && <span className="sr-only">(failed)</span>}
        </li>
      ))}
    </ul>
  );
}

function CopyButton({ text }: { text: string }) {
  const { copied, copy } = useCopy();
  return (
    <Tooltip content={copied ? "Copied" : "Copy"}>
      <Button
        variant="ghost"
        size="icon-sm"
        aria-label={copied ? "Copied" : "Copy reply"}
        onClick={() => void copy(text)}
      >
        {copied ? <Check /> : <Copy />}
      </Button>
    </Tooltip>
  );
}

export const MessageView = React.memo(function MessageView({ message }: { message: Message }) {
  if (message.role === "user") {
    return <UserBubble content={message.content} footer={<Time iso={message.created_at} />} />;
  }
  if (message.role !== "assistant") return null; // system/tool messages aren't shown
  return (
    <article className="group/msg" aria-label="Assistant reply">
      <ToolChips calls={message.tool_calls ?? []} />
      <Markdown content={message.content} citations={message.citations} />
      <SourcesList citations={message.citations ?? []} />
      <div className="mt-1.5 -ml-1.5 flex items-center gap-1 opacity-100 transition-opacity md:opacity-0 md:group-focus-within/msg:opacity-100 md:group-hover/msg:opacity-100">
        <CopyButton text={textWithSources(message.content, message.citations ?? [])} />
        <Time iso={message.created_at} />
      </div>
    </article>
  );
});
