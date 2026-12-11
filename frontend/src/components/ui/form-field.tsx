import * as React from "react";

import { cn } from "@/lib/utils";

import { Label } from "./label";

interface FormFieldProps {
  id: string;
  label: string;
  error?: string;
  hint?: string;
  /** Rendered to the right of the label (e.g. a "Show password" toggle). */
  labelAction?: React.ReactNode;
  className?: string;
  /** The control. It receives id, aria-invalid and aria-describedby. */
  children: React.ReactElement<React.InputHTMLAttributes<HTMLInputElement>>;
}

/** Label + control + hint/error, wired for screen readers. */
export function FormField({ id, label, error, hint, labelAction, className, children }: FormFieldProps) {
  const errorId = `${id}-error`;
  const hintId = `${id}-hint`;
  const describedBy = [error ? errorId : null, hint && !error ? hintId : null].filter(Boolean).join(" ");
  return (
    <div className={cn("grid gap-1.5", className)}>
      <div className="flex items-center justify-between">
        <Label htmlFor={id}>{label}</Label>
        {labelAction}
      </div>
      {React.cloneElement(children, {
        id,
        "aria-invalid": error ? true : undefined,
        "aria-describedby": describedBy || undefined,
      })}
      {error ? (
        <p id={errorId} className="animate-fade-in text-sm text-destructive">
          {error}
        </p>
      ) : hint ? (
        <p id={hintId} className="text-sm text-muted-foreground">
          {hint}
        </p>
      ) : null}
    </div>
  );
}
