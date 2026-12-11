import { Menu, PanelLeft, SquarePen } from "lucide-react";
import type * as React from "react";
import { Link } from "react-router";

import { Button } from "@/components/ui/button";
import { Tooltip } from "@/components/ui/tooltip";

import { useShell } from "./shell-context";

/**
 * Top bar for every signed-in page: navigation controls (mobile menu, or
 * re-open sidebar when collapsed), then the page's own title and actions.
 */
export function PageHeader({ children, actions }: { children?: React.ReactNode; actions?: React.ReactNode }) {
  const { sidebarCollapsed, setSidebarCollapsed, openMobileNav } = useShell();
  return (
    <header className="flex h-14 shrink-0 items-center gap-1 px-3">
      <Button
        variant="ghost"
        size="icon"
        className="md:hidden"
        onClick={openMobileNav}
        aria-label="Open navigation"
      >
        <Menu />
      </Button>
      {sidebarCollapsed && (
        <>
          <Tooltip content="Open sidebar" side="bottom">
            <Button
              variant="ghost"
              size="icon"
              className="hidden md:inline-flex"
              onClick={() => setSidebarCollapsed(false)}
              aria-label="Open sidebar"
            >
              <PanelLeft />
            </Button>
          </Tooltip>
          <Tooltip content="New chat" side="bottom">
            <Button asChild variant="ghost" size="icon" className="hidden md:inline-flex">
              <Link to="/" aria-label="New chat">
                <SquarePen />
              </Link>
            </Button>
          </Tooltip>
        </>
      )}
      <div className="flex min-w-0 flex-1 items-center gap-1 px-1">{children}</div>
      {actions}
    </header>
  );
}
