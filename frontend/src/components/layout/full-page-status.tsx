import type * as React from "react";

import { LogoMark } from "@/components/brand/logo";

/** Centered, full-viewport state (loading, server unavailable, errors). */
export function FullPageStatus({
  title,
  description,
  children,
}: {
  title?: string;
  description?: string;
  children?: React.ReactNode;
}) {
  return (
    <main className="flex min-h-dvh flex-col items-center justify-center gap-4 bg-background px-6 text-center">
      {title && <LogoMark className="mb-2 size-9" />}
      {title && <h1 className="text-lg font-semibold tracking-tight">{title}</h1>}
      {description && <p className="max-w-sm text-base text-muted-foreground">{description}</p>}
      {children}
    </main>
  );
}
