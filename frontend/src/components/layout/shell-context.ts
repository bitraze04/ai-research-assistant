import * as React from "react";

export interface ShellContextValue {
  /** Desktop sidebar hidden by the user. */
  sidebarCollapsed: boolean;
  setSidebarCollapsed: (collapsed: boolean) => void;
  /** Opens the navigation drawer on small screens. */
  openMobileNav: () => void;
  /** Opens the command menu (search). */
  openPalette: () => void;
}

export const ShellContext = React.createContext<ShellContextValue | null>(null);

export function useShell(): ShellContextValue {
  const context = React.useContext(ShellContext);
  if (!context) throw new Error("useShell must be used inside <AppShell>");
  return context;
}
