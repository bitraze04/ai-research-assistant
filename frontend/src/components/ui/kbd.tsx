import { cn } from "@/lib/utils";

/**
 * A key cap, e.g. <Kbd keys={["⌘", "K"]} />. Pass `decorative` when it sits
 * beside a label (then describe the shortcut with aria-keyshortcuts), so the
 * control's accessible name stays its visible label.
 */
export function Kbd({
  keys,
  className,
  decorative = false,
}: {
  keys: string[];
  className?: string;
  decorative?: boolean;
}) {
  return (
    <span aria-hidden={decorative || undefined} className={cn("inline-flex items-center gap-0.5", className)}>
      {keys.map((key) => (
        <kbd
          key={key}
          className="inline-flex h-5 min-w-5 items-center justify-center rounded border border-border bg-surface px-1 font-sans text-2xs font-medium text-muted-foreground"
        >
          {key}
        </kbd>
      ))}
    </span>
  );
}
