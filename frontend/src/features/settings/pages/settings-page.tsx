import { LogOut, Monitor, Moon, Sun } from "lucide-react";
import type * as React from "react";

import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/features/auth/auth-context";
import { type ThemePreference, useTheme } from "@/lib/theme/theme-context";
import { useDocumentTitle } from "@/lib/use-document-title";
import { cn } from "@/lib/utils";

import { McpSection } from "../components/mcp-section";
import { UsageSection } from "../components/usage-section";

const memberSince = new Intl.DateTimeFormat(undefined, { dateStyle: "long" });

const THEMES: { value: ThemePreference; label: string; icon: typeof Sun }[] = [
  { value: "system", label: "System", icon: Monitor },
  { value: "light", label: "Light", icon: Sun },
  { value: "dark", label: "Dark", icon: Moon },
];

function Section({
  id,
  title,
  description,
  children,
}: {
  id: string;
  title: string;
  description?: string;
  children: React.ReactNode;
}) {
  return (
    <section aria-labelledby={id} className="border-t border-border py-8 first:border-t-0 first:pt-2">
      <h2 id={id} className="text-lg font-semibold tracking-tight">
        {title}
      </h2>
      {description && <p className="mt-1 text-base text-muted-foreground">{description}</p>}
      <div className="mt-5">{children}</div>
    </section>
  );
}

export function SettingsPage() {
  useDocumentTitle("Settings");
  const { user, logout } = useAuth();
  const { preference, setPreference } = useTheme();
  if (!user) return null;

  return (
    <div className="flex h-full min-h-0 flex-col">
      <PageHeader>
        <h1 className="text-base font-medium">Settings</h1>
      </PageHeader>
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-[760px] px-4 pb-12 sm:px-6">
          <Section id="account" title="Account">
            <dl className="grid gap-4 text-base sm:grid-cols-2">
              <div>
                <dt className="text-sm text-muted-foreground">Email</dt>
                <dd className="mt-0.5 font-medium break-all">{user.email}</dd>
              </div>
              <div>
                <dt className="text-sm text-muted-foreground">Member since</dt>
                <dd className="mt-0.5 font-medium">{memberSince.format(new Date(user.created_at))}</dd>
              </div>
            </dl>
          </Section>

          <Section id="appearance" title="Appearance" description="Choose how the app looks on this device.">
            <fieldset>
              <legend className="sr-only">Theme</legend>
              <div className="grid grid-cols-3 gap-2 sm:max-w-md">
                {THEMES.map(({ value, label, icon: Icon }) => (
                  <label
                    key={value}
                    className={cn(
                      "flex cursor-pointer flex-col items-center gap-2 rounded-lg border px-3 py-3 text-base transition-colors",
                      "has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring",
                      preference === value
                        ? "border-primary bg-primary-soft text-primary-soft-foreground"
                        : "border-border hover:border-border-strong",
                    )}
                  >
                    <input
                      type="radio"
                      name="theme"
                      value={value}
                      checked={preference === value}
                      onChange={() => setPreference(value)}
                      className="sr-only"
                    />
                    <Icon aria-hidden className="size-5" />
                    {label}
                  </label>
                ))}
              </div>
            </fieldset>
          </Section>

          <Section
            id="usage"
            title="Usage"
            description="Your AI model requests and tokens across all conversations. One message can use several requests: for tools and for naming a new conversation."
          >
            <UsageSection />
          </Section>

          <Section
            id="mcp"
            title="Connect AI apps"
            description="Let AI apps that support MCP, such as Claude, search your documents and past conversations here. They can read, but not change anything."
          >
            <McpSection />
          </Section>

          <Section id="session" title="Session">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-base text-muted-foreground">Sign out of this browser.</p>
              <Button variant="secondary" onClick={() => logout()}>
                <LogOut />
                Sign out
              </Button>
            </div>
          </Section>
        </div>
      </div>
    </div>
  );
}
