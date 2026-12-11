import { Command } from "cmdk";
import {
  Check,
  FileText,
  LogOut,
  MessageSquare,
  Monitor,
  Moon,
  PanelLeft,
  Settings,
  SquarePen,
  Sun,
} from "lucide-react";
import { Dialog, VisuallyHidden } from "radix-ui";
import type * as React from "react";
import { useNavigate } from "react-router";

import { Kbd } from "@/components/ui/kbd";
import { useAuth } from "@/features/auth/auth-context";
import { useSessions } from "@/features/chat/queries";
import { type ThemePreference, useTheme } from "@/lib/theme/theme-context";

import { SHORTCUTS } from "./shortcuts";

const THEMES: { value: ThemePreference; label: string; icon: typeof Sun }[] = [
  { value: "system", label: "System theme", icon: Monitor },
  { value: "light", label: "Light theme", icon: Sun },
  { value: "dark", label: "Dark theme", icon: Moon },
];

function Item({
  value,
  keywords,
  onSelect,
  icon: Icon,
  children,
  hint,
}: {
  value: string;
  keywords?: string[];
  onSelect: () => void;
  icon: typeof Sun;
  children: React.ReactNode;
  hint?: React.ReactNode;
}) {
  return (
    <Command.Item
      value={value}
      keywords={keywords}
      onSelect={onSelect}
      className="flex h-9 cursor-default items-center gap-2.5 rounded-md px-2.5 text-base select-none data-[selected=true]:bg-accent"
    >
      <Icon aria-hidden className="size-4 shrink-0 text-muted-foreground" />
      <span className="min-w-0 flex-1 truncate">{children}</span>
      {hint}
    </Command.Item>
  );
}

const group =
  "px-1.5 pb-1.5 [&_[cmdk-group-heading]]:px-2.5 [&_[cmdk-group-heading]]:pt-2 [&_[cmdk-group-heading]]:pb-1 [&_[cmdk-group-heading]]:text-2xs [&_[cmdk-group-heading]]:font-medium [&_[cmdk-group-heading]]:tracking-wide [&_[cmdk-group-heading]]:text-subtle-foreground [&_[cmdk-group-heading]]:uppercase";

export function CommandPalette({
  open,
  onOpenChange,
  onToggleSidebar,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onToggleSidebar: () => void;
}) {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const { preference, setPreference } = useTheme();
  const sessions = useSessions().data?.pages.flat() ?? [];

  const run = (action: () => void) => () => {
    onOpenChange(false);
    action();
  };

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/40 data-[state=open]:animate-fade-in" />
        <Dialog.Content className="fixed top-[12vh] left-1/2 z-50 w-[calc(100%-2rem)] max-w-[560px] -translate-x-1/2 overflow-hidden rounded-xl border border-border bg-surface-raised shadow-lg data-[state=open]:animate-slide-up">
          <VisuallyHidden.Root>
            <Dialog.Title>Command menu</Dialog.Title>
            <Dialog.Description>Search for a page, a conversation or an action.</Dialog.Description>
          </VisuallyHidden.Root>
          <Command label="Command menu" loop>
            <Command.Input
              placeholder="Search conversations and actions…"
              className="h-12 w-full border-b border-border bg-transparent px-4 text-reading outline-none placeholder:text-subtle-foreground"
            />
            <Command.List className="max-h-[min(60vh,420px)] overflow-y-auto overscroll-contain py-1">
              <Command.Empty className="px-4 py-8 text-center text-base text-muted-foreground">
                No results.
              </Command.Empty>

              <Command.Group heading="Go to" className={group}>
                <Item
                  value="New chat"
                  onSelect={run(() => void navigate("/"))}
                  icon={SquarePen}
                  hint={<Kbd decorative keys={[...SHORTCUTS.newChat.keys]} />}
                >
                  New chat
                </Item>
                <Item
                  value="Documents"
                  keywords={["files"]}
                  onSelect={run(() => void navigate("/documents"))}
                  icon={FileText}
                >
                  Documents
                </Item>
                <Item
                  value="Settings"
                  keywords={["usage", "account", "preferences"]}
                  onSelect={run(() => void navigate("/settings"))}
                  icon={Settings}
                >
                  Settings
                </Item>
              </Command.Group>

              {sessions.length > 0 && (
                <Command.Group heading="Recent conversations" className={group}>
                  {sessions.map((session) => (
                    <Item
                      key={session.id}
                      value={`conversation ${session.id}`}
                      keywords={[session.title]}
                      onSelect={run(() => void navigate(`/c/${session.id}`))}
                      icon={MessageSquare}
                    >
                      {session.title}
                    </Item>
                  ))}
                </Command.Group>
              )}

              <Command.Group heading="Actions" className={group}>
                <Item
                  value="Toggle sidebar"
                  keywords={["hide", "show"]}
                  onSelect={run(onToggleSidebar)}
                  icon={PanelLeft}
                  hint={<Kbd decorative keys={[...SHORTCUTS.sidebar.keys]} />}
                >
                  Show or hide sidebar
                </Item>
                {THEMES.map((theme) => (
                  <Item
                    key={theme.value}
                    value={theme.label}
                    keywords={["appearance", "mode"]}
                    onSelect={run(() => setPreference(theme.value))}
                    icon={theme.icon}
                    hint={
                      preference === theme.value ? (
                        <Check aria-label="current" className="size-4 text-muted-foreground" />
                      ) : undefined
                    }
                  >
                    {theme.label}
                  </Item>
                ))}
                <Item value="Sign out" keywords={["log out"]} onSelect={run(() => logout())} icon={LogOut}>
                  Sign out
                </Item>
              </Command.Group>
            </Command.List>
          </Command>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
