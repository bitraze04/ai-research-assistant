import { createBrowserRouter, type RouteObject } from "react-router";

import { AppShell } from "@/components/layout/app-shell";
import { FullPageStatus } from "@/components/layout/full-page-status";
import { PageError } from "@/components/layout/page-error";
import { Spinner } from "@/components/ui/spinner";
import { PublicOnly, RequireAuth } from "@/features/auth/route-guards";
import { NotFoundPage } from "@/pages/not-found-page";
import { RouteErrorPage } from "@/pages/route-error-page";

import { RootLayout } from "./root-layout";

/*
 * Pages load on demand: each becomes its own small download, fetched the
 * first time it's opened. While a page loads, the current one stays on
 * screen (no blank flash). The shell, auth guards and error pages stay in
 * the main bundle so they're always available.
 */
export const routes: RouteObject[] = [
  {
    element: <RootLayout />,
    errorElement: <RouteErrorPage />,
    hydrateFallbackElement: (
      <FullPageStatus>
        <Spinner className="size-5 text-muted-foreground" />
      </FullPageStatus>
    ),
    children: [
      {
        element: <PublicOnly />,
        children: [
          {
            path: "/login",
            lazy: async () => ({ Component: (await import("@/features/auth/pages/login-page")).LoginPage }),
          },
          {
            path: "/register",
            lazy: async () => ({
              Component: (await import("@/features/auth/pages/register-page")).RegisterPage,
            }),
          },
        ],
      },
      {
        element: <RequireAuth />,
        children: [
          {
            element: <AppShell />,
            children: [
              {
                // Errors in a page stay inside the shell; the sidebar keeps working.
                errorElement: <PageError />,
                children: [
                  {
                    path: "/",
                    lazy: async () => ({
                      Component: (await import("@/features/chat/pages/new-chat-page")).NewChatPage,
                    }),
                  },
                  {
                    path: "/c/:sessionId",
                    lazy: async () => ({
                      Component: (await import("@/features/chat/pages/chat-page")).ChatPage,
                    }),
                  },
                  {
                    path: "/documents",
                    lazy: async () => ({
                      Component: (await import("@/features/documents/pages/documents-page")).DocumentsPage,
                    }),
                  },
                  {
                    path: "/settings",
                    lazy: async () => ({
                      Component: (await import("@/features/settings/pages/settings-page")).SettingsPage,
                    }),
                  },
                ],
              },
            ],
          },
        ],
      },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];

export function createAppRouter() {
  return createBrowserRouter(routes);
}
