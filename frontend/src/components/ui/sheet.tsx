import { Dialog as Primitive, VisuallyHidden } from "radix-ui";
import type * as React from "react";

import { cn } from "@/lib/utils";

/** Slide-in panel from the left (mobile navigation). */
export function Sheet({
  open,
  onOpenChange,
  title,
  children,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <Primitive.Root open={open} onOpenChange={onOpenChange}>
      <Primitive.Portal>
        <Primitive.Overlay className="fixed inset-0 z-40 bg-black/40 data-[state=open]:animate-fade-in" />
        <Primitive.Content
          className={cn(
            "fixed inset-y-0 left-0 z-50 flex w-[280px] max-w-[85vw] flex-col bg-surface shadow-lg outline-none",
            "data-[state=open]:animate-[sheet-in_200ms_cubic-bezier(0.2,0.8,0.2,1)]",
          )}
        >
          <VisuallyHidden.Root>
            <Primitive.Title>{title}</Primitive.Title>
            <Primitive.Description>Navigation and conversation history</Primitive.Description>
          </VisuallyHidden.Root>
          {children}
        </Primitive.Content>
      </Primitive.Portal>
    </Primitive.Root>
  );
}
