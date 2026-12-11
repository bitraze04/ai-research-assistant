import { cva, type VariantProps } from "class-variance-authority";
import { CircleAlert, Info, TriangleAlert } from "lucide-react";
import type * as React from "react";

import { cn } from "@/lib/utils";

const alertVariants = cva(
  "flex gap-2.5 rounded-md border px-3 py-2.5 text-sm [&>svg]:mt-0.5 [&>svg]:size-4",
  {
    variants: {
      variant: {
        error: "border-destructive/25 bg-destructive-soft text-destructive",
        warning: "border-warning/30 bg-warning-soft text-foreground [&>svg]:text-warning",
        info: "border-border bg-muted text-foreground [&>svg]:text-muted-foreground",
      },
    },
    defaultVariants: { variant: "error" },
  },
);

const icons = { error: CircleAlert, warning: TriangleAlert, info: Info };

interface AlertProps extends React.HTMLAttributes<HTMLDivElement>, VariantProps<typeof alertVariants> {
  action?: React.ReactNode;
}

export function Alert({ variant = "error", className, children, action, ...props }: AlertProps) {
  const Icon = icons[variant ?? "error"];
  return (
    <div
      role={variant === "error" ? "alert" : "status"}
      className={cn(alertVariants({ variant }), className)}
      {...props}
    >
      <Icon aria-hidden />
      <div className="min-w-0 flex-1">{children}</div>
      {action}
    </div>
  );
}
