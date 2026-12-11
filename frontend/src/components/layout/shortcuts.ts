import { modKeyLabel } from "@/lib/keyboard";

/** Every global shortcut, listed once so the help dialog and palette agree. */
export const SHORTCUTS = {
  palette: { keys: [modKeyLabel, "K"], label: "Open command menu" },
  newChat: { keys: [modKeyLabel, "Shift", "O"], label: "New chat" },
  sidebar: { keys: [modKeyLabel, "\\"], label: "Show or hide the sidebar" },
  focusComposer: { keys: ["/"], label: "Focus the message box" },
  help: { keys: ["?"], label: "Show keyboard shortcuts" },
  send: { keys: ["Enter"], label: "Send message" },
  newline: { keys: ["Shift", "Enter"], label: "New line in a message" },
} as const;
