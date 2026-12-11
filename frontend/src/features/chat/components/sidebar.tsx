import { FileText, PanelLeft, Search, Settings, SquarePen } from "lucide-react";
import type * as React from "react";
import { Link, NavLink } from "react-router";

import { Logo } from "@/components/brand/logo";
import { useShell } from "@/components/layout/shell-context";
import { SHORTCUTS } from "@/components/layout/shortcuts";
import { Button } from "@/components/ui/button";
import { Kbd } from "@/components/ui/kbd";
import { Tooltip } from "@/components/ui/tooltip";

import { isMac } from "@/lib/keyboard";
import { cn } from "@/lib/utils";

import { SessionList } from "./session-list";
import { UserMenu } from "./user-menu";

function SidebarLink({
  to,
  icon: Icon,
  onNavigate,
  children,
}: {
  to: string;
  icon: typeof FileText;
  onNavigate?: () => void;
  children: React.ReactNode;
}) {
  return (
    <NavLink
      to={to}
      onClick={onNavigate}
      className={({ isActive }) =>
        cn(
          "flex h-8 items-center gap-2.5 rounded-md px-2 text-base text-foreground/85 transition-colors hover:bg-accent hover:text-foreground",
          isActive && "bg-accent font-medium text-foreground",
        )
      }
    >
      <Icon aria-hidden className="size-4 text-muted-foreground" />
      {children}
    </NavLink>
  );
}

interface SidebarProps {
  /** Desktop only: hide the sidebar. */
  onCollapse?: () => void;
  /** Mobile drawer: close after following a link. */
  onNavigate?: () => void;
  /** Override for the Search button (the drawer closes itself first). */
  onSearch?: () => void;
}

export function Sidebar({ onCollapse, onNavigate, onSearch }: SidebarProps) {
  const { openPalette } = useShell();
  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex h-14 shrink-0 items-center justify-between px-3">
        <Link to="/" onClick={onNavigate} className="rounded-md px-1 py-0.5" aria-label="Research home">
          <Logo />
        </Link>
        {onCollapse && (
          <Tooltip content="Close sidebar" side="right">
            <Button variant="ghost" size="icon" onClick={onCollapse} aria-label="Close sidebar">
              <PanelLeft />
            </Button>
          </Tooltip>
        )}
      </div>

      <div className="space-y-px px-3 pb-2">
        <Button asChild variant="secondary" className="mb-2 w-full justify-start">
          <Link to="/" onClick={onNavigate}>
            <SquarePen />
            New chat
          </Link>
        </Button>
        <button
          type="button"
          onClick={onSearch ?? openPalette}
          aria-keyshortcuts={isMac ? "Meta+K" : "Control+K"}
          className="flex h-8 w-full items-center gap-2.5 rounded-md px-2 text-base text-foreground/85 transition-colors hover:bg-accent hover:text-foreground"
        >
          <Search aria-hidden className="size-4 text-muted-foreground" />
          <span className="flex-1 text-left">Search</span>
          <Kbd decorative keys={[...SHORTCUTS.palette.keys]} className="hidden md:inline-flex" />
        </button>
        <SidebarLink to="/documents" icon={FileText} onNavigate={onNavigate}>
          Documents
        </SidebarLink>
        <SidebarLink to="/settings" icon={Settings} onNavigate={onNavigate}>
          Settings
        </SidebarLink>
      </div>

      <nav aria-label="Conversations" className="min-h-0 flex-1 overflow-y-auto px-2 pb-3">
        <SessionList onNavigate={onNavigate} />
      </nav>

      <div className="shrink-0 border-t border-border p-2">
        <UserMenu />
      </div>
    </div>
  );
}
