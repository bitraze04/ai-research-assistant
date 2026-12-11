import { QueryClientProvider } from "@tanstack/react-query";
import * as React from "react";
import { RouterProvider } from "react-router/dom";

import { createQueryClient } from "@/lib/query-client";
import { ThemeProvider } from "@/lib/theme/theme-provider";

import { createAppRouter } from "./router";

export function App() {
  const [queryClient] = React.useState(createQueryClient);
  const [router] = React.useState(createAppRouter);
  return (
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </ThemeProvider>
  );
}
