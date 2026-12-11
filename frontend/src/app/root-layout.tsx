import { Outlet } from "react-router";
import { Toaster } from "sonner";

import { AuthProvider } from "@/features/auth/auth-provider";
import { useTheme } from "@/lib/theme/theme-context";

import { RouteAnnouncer } from "./route-announcer";

/** Providers that need the router (auth uses navigation-aware children). */
export function RootLayout() {
  const { resolved } = useTheme();
  return (
    <AuthProvider>
      <Outlet />
      <RouteAnnouncer />
      <Toaster
        theme={resolved}
        position="bottom-right"
        toastOptions={{
          classNames: {
            toast: "!rounded-lg !border-border !bg-surface-raised !text-foreground !shadow-lg !font-sans",
            description: "!text-muted-foreground",
          },
        }}
      />
    </AuthProvider>
  );
}
