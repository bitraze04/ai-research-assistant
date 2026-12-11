import { WifiOff } from "lucide-react";
import * as React from "react";
import { Outlet, useNavigate } from "react-router";

import { Sheet } from "@/components/ui/sheet";
import { TooltipProvider } from "@/components/ui/tooltip";
import { Sidebar } from "@/features/chat/components/sidebar";
import { useOnline } from "@/lib/use-online";
import { usePersistentState } from "@/lib/use-persistent-state";

import { CommandPalette } from "./command-palette";
import { ShellContext } from "./shell-context";
import { ShortcutsDialog } from "./shortcuts-dialog";
import { useGlobalShortcuts } from "./use-global-shortcuts";

const DESKTOP_QUERY = "(min-width: 768px)";

/** Signed-in layout: sidebar (drawer on mobile) + main content. */
export function AppShell() {
  const navigate = useNavigate();
  const online = useOnline();
  const [sidebarCollapsed, setSidebarCollapsed] = usePersistentState("ra.sidebar.collapsed", false);
  const [mobileNavOpen, setMobileNavOpen] = React.useState(false);
  const [paletteOpen, setPaletteOpen] = React.useState(false);
  const [helpOpen, setHelpOpen] = React.useState(false);

  const toggleSidebar = React.useCallback(() => {
    if (window.matchMedia(DESKTOP_QUERY).matches) setSidebarCollapsed(!sidebarCollapsed);
    else setMobileNavOpen((open) => !open);
  }, [sidebarCollapsed, setSidebarCollapsed]);

  useGlobalShortcuts({
    openPalette: () => setPaletteOpen(true),
    newChat: () => void navigate("/"),
    toggleSidebar,
    openHelp: () => setHelpOpen(true),
  });

  const shell = React.useMemo(
    () => ({
      sidebarCollapsed,
      setSidebarCollapsed,
      openMobileNav: () => setMobileNavOpen(true),
      openPalette: () => setPaletteOpen(true),
    }),
    [sidebarCollapsed, setSidebarCollapsed],
  );

  return (
    <TooltipProvider delayDuration={500} skipDelayDuration={200}>
      <ShellContext.Provider value={shell}>
        <a
          href="#main"
          className="sr-only z-50 rounded-md bg-surface-raised px-3 py-2 shadow-md focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
        >
          Skip to content
        </a>
        <div className="flex h-dvh overflow-hidden bg-background">
          {!sidebarCollapsed && (
            <aside className="hidden w-[260px] shrink-0 flex-col border-r border-border bg-surface md:flex">
              <Sidebar onCollapse={() => setSidebarCollapsed(true)} />
            </aside>
          )}
          <Sheet open={mobileNavOpen} onOpenChange={setMobileNavOpen} title="Navigation">
            <Sidebar
              onNavigate={() => setMobileNavOpen(false)}
              onSearch={() => {
                setMobileNavOpen(false);
                setPaletteOpen(true);
              }}
            />
          </Sheet>
          <main id="main" tabIndex={-1} className="flex min-w-0 flex-1 flex-col outline-none">
            {!online && (
              <div
                role="status"
                className="flex shrink-0 items-center justify-center gap-2 border-b border-warning/30 bg-warning-soft px-4 py-1.5 text-sm"
              >
                <WifiOff aria-hidden className="size-3.5 text-warning" />
                You're offline. Messages can't be sent until your connection is back.
              </div>
            )}
            <Outlet />
          </main>
        </div>
        <CommandPalette open={paletteOpen} onOpenChange={setPaletteOpen} onToggleSidebar={toggleSidebar} />
        <ShortcutsDialog open={helpOpen} onOpenChange={setHelpOpen} />
      </ShellContext.Provider>
    </TooltipProvider>
  );
}
