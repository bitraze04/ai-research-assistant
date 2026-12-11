const DAY_MS = 86_400_000;

function startOfDay(date: Date): number {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime();
}

export type DateGroup = "Today" | "Yesterday" | "Previous 7 days" | "Previous 30 days" | "Older";
const ORDER: DateGroup[] = ["Today", "Yesterday", "Previous 7 days", "Previous 30 days", "Older"];

export function dateGroup(iso: string, now = new Date()): DateGroup {
  const days = Math.round((startOfDay(now) - startOfDay(new Date(iso))) / DAY_MS);
  if (days <= 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days < 7) return "Previous 7 days";
  if (days < 30) return "Previous 30 days";
  return "Older";
}

/** Group items (already sorted newest first) under date headings, in order. */
export function groupByDate<T>(items: T[], getDate: (item: T) => string, now = new Date()) {
  const groups = new Map<DateGroup, T[]>();
  for (const item of items) {
    const key = dateGroup(getDate(item), now);
    const list = groups.get(key);
    if (list) list.push(item);
    else groups.set(key, [item]);
  }
  return ORDER.filter((key) => groups.has(key)).map((label) => ({ label, items: groups.get(label)! }));
}

const timeFormat = new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" });
const dateTimeFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });

/** "14:05" today, otherwise "9 Dec 2026, 14:05". */
export function formatMessageTime(iso: string, now = new Date()): string {
  const date = new Date(iso);
  return startOfDay(date) === startOfDay(now) ? timeFormat.format(date) : dateTimeFormat.format(date);
}

export function formatFullDate(iso: string): string {
  return dateTimeFormat.format(new Date(iso));
}
