import { CircleAlert, CircleCheck, CircleDashed, LoaderCircle } from "lucide-react";

import type { DocumentStatus } from "@/lib/api/types";

/** Status always shows an icon and a word, never color alone. */
export const STATUS_META: Record<
  DocumentStatus,
  { label: string; icon: typeof CircleCheck; className: string }
> = {
  ready: { label: "Ready", icon: CircleCheck, className: "text-success" },
  processing: { label: "Processing", icon: LoaderCircle, className: "text-primary" },
  pending: { label: "Waiting", icon: CircleDashed, className: "text-muted-foreground" },
  failed: { label: "Failed", icon: CircleAlert, className: "text-destructive" },
};
