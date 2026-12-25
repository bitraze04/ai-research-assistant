import type { ToolCallSummary } from "@/lib/api/types";

/** Human labels for the backend's tool names (app/application/tools/). */
const LABELS: Record<string, string> = {
  get_current_datetime: "Checked the date and time",
  calculate: "Did a calculation",
  list_documents: "Looked up your documents",
  search_documents: "Searched your documents",
  search_conversations: "Searched past conversations",
};

export function toolLabel(call: Pick<ToolCallSummary, "name">): string {
  return LABELS[call.name] ?? `Used ${call.name.replaceAll("_", " ")}`;
}

/**
 * Collapse repeated calls ("Searched past conversations ×2"). A tool counts as
 * failed only if no call to it succeeded; a corrected retry is a success.
 */
export function summarizeTools(calls: ToolCallSummary[]) {
  const byName = new Map<string, { name: string; count: number; ok: boolean }>();
  for (const call of calls) {
    const entry = byName.get(call.name) ?? { name: call.name, count: 0, ok: false };
    entry.count += 1;
    entry.ok ||= call.ok;
    byName.set(call.name, entry);
  }
  return [...byName.values()];
}
