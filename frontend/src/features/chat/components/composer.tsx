import { ArrowUp } from "lucide-react";
import * as React from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export const MESSAGE_MAX_LENGTH = 32_000; // MessageCreate.content in the backend
const MAX_HEIGHT_PX = 240;

export interface ComposerHandle {
  focus: () => void;
}

interface ComposerProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: (content: string) => void;
  /** Sending is blocked (typing is still allowed); the reason is announced. */
  blockedReason?: string;
  busy?: boolean;
  placeholder?: string;
  autoFocus?: boolean;
}

export const Composer = React.forwardRef<ComposerHandle, ComposerProps>(function Composer(
  { value, onChange, onSubmit, blockedReason, busy = false, placeholder = "Ask anything…", autoFocus },
  ref,
) {
  const textarea = React.useRef<HTMLTextAreaElement>(null);
  React.useImperativeHandle(ref, () => ({ focus: () => textarea.current?.focus() }), []);

  // Grow with the content up to a limit, then scroll.
  React.useLayoutEffect(() => {
    const el = textarea.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, MAX_HEIGHT_PX)}px`;
  }, [value]);

  const trimmed = value.trim();
  const tooLong = value.length > MESSAGE_MAX_LENGTH;
  const canSend = trimmed.length > 0 && !tooLong && !blockedReason && !busy;
  const nearLimit = value.length > MESSAGE_MAX_LENGTH * 0.9;

  const submit = () => {
    if (canSend) onSubmit(trimmed);
  };

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
      className={cn(
        "rounded-2xl border border-border-strong bg-surface-raised shadow-sm transition-[border-color,box-shadow]",
        "focus-within:border-ring/60 focus-within:shadow-md",
      )}
    >
      <label htmlFor="composer" className="sr-only">
        Message
      </label>
      <textarea
        id="composer"
        ref={textarea}
        rows={1}
        value={value}
        autoFocus={autoFocus}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={(event) => {
          // Enter sends; Shift+Enter adds a line; never send mid-IME-composition.
          if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault();
            submit();
          }
        }}
        aria-describedby="composer-hint"
        aria-invalid={tooLong || undefined}
        className="block max-h-60 w-full resize-none bg-transparent px-4 pt-3.5 pb-1 text-reading outline-none placeholder:text-subtle-foreground"
      />
      <div className="flex items-center justify-between gap-3 py-2 pr-2 pl-4">
        <p id="composer-hint" className="min-w-0 truncate text-xs text-subtle-foreground" aria-live="polite">
          {tooLong ? (
            <span className="text-destructive">
              {(value.length - MESSAGE_MAX_LENGTH).toLocaleString()} characters over the limit
            </span>
          ) : nearLimit ? (
            `${(MESSAGE_MAX_LENGTH - value.length).toLocaleString()} characters left`
          ) : (
            (blockedReason ?? (
              <span className="hidden sm:inline">Enter to send · Shift+Enter for a new line</span>
            ))
          )}
        </p>
        <Button
          type="submit"
          size="icon"
          className="shrink-0 rounded-full"
          disabled={!canSend}
          loading={busy}
          aria-label="Send message"
        >
          {!busy && <ArrowUp />}
        </Button>
      </div>
    </form>
  );
});
