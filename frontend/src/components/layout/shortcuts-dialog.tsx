import { Dialog } from "radix-ui";

import { Kbd } from "@/components/ui/kbd";

import { SHORTCUTS } from "./shortcuts";

export function ShortcutsDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/40 data-[state=open]:animate-fade-in" />
        <Dialog.Content className="fixed top-1/2 left-1/2 z-50 w-[calc(100%-2rem)] max-w-[420px] -translate-x-1/2 -translate-y-1/2 rounded-xl border border-border bg-surface-raised p-5 shadow-lg data-[state=open]:animate-slide-up">
          <Dialog.Title className="text-lg font-semibold tracking-tight">Keyboard shortcuts</Dialog.Title>
          <Dialog.Description className="mt-1 text-base text-muted-foreground">
            Single-key shortcuts work when you're not typing in a field.
          </Dialog.Description>
          <dl className="mt-4 divide-y divide-border">
            {Object.values(SHORTCUTS).map((shortcut) => (
              <div key={shortcut.label} className="flex items-center justify-between gap-4 py-2 text-base">
                <dt>{shortcut.label}</dt>
                <dd>
                  <Kbd keys={[...shortcut.keys]} />
                </dd>
              </div>
            ))}
          </dl>
          <Dialog.Close className="mt-4 h-9 w-full rounded-md border border-border text-base font-medium hover:bg-accent">
            Close
          </Dialog.Close>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
