import type * as React from "react";

import { LogoMark } from "@/components/brand/logo";
import { useDocumentTitle } from "@/lib/use-document-title";

import { ServerStatusNotice } from "./server-status-notice";

export function AuthLayout({
  title,
  description,
  children,
  footer,
}: {
  title: string;
  description: string;
  children: React.ReactNode;
  footer: React.ReactNode;
}) {
  useDocumentTitle(title);
  return (
    <div className="flex min-h-dvh flex-col bg-surface">
      <main className="flex flex-1 items-center justify-center px-4 py-12">
        <div className="w-full max-w-[380px] animate-slide-up">
          <div className="mb-8 flex flex-col items-center text-center">
            <LogoMark className="mb-5 size-10" />
            <h1 className="text-xl font-semibold tracking-tight text-balance">{title}</h1>
            <p className="mt-1.5 text-base text-muted-foreground">{description}</p>
          </div>
          <div className="rounded-xl border border-border bg-surface-raised p-6 shadow-sm">
            <ServerStatusNotice />
            {children}
          </div>
          <p className="mt-6 text-center text-base text-muted-foreground">{footer}</p>
        </div>
      </main>
    </div>
  );
}
