import * as React from "react";

import { hasModKey, isTypingTarget } from "@/lib/keyboard";

interface Handlers {
  openPalette: () => void;
  newChat: () => void;
  toggleSidebar: () => void;
  openHelp: () => void;
}

/** App-wide shortcuts. Single-key ones never fire while typing in a field. */
export function useGlobalShortcuts(handlers: Handlers): void {
  const ref = React.useRef(handlers);
  React.useEffect(() => {
    ref.current = handlers;
  });

  React.useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.defaultPrevented || event.isComposing) return;
      const h = ref.current;
      const key = event.key.toLowerCase();

      if (hasModKey(event) && !event.altKey) {
        if (key === "k" && !event.shiftKey) {
          event.preventDefault();
          h.openPalette();
        } else if (key === "o" && event.shiftKey) {
          event.preventDefault();
          h.newChat();
        } else if (event.key === "\\" && !event.shiftKey) {
          event.preventDefault();
          h.toggleSidebar();
        }
        return;
      }

      if (event.ctrlKey || event.metaKey || event.altKey || isTypingTarget(event.target)) return;
      // Ignore keys pressed inside an open dialog or menu.
      if (
        event.target instanceof Element &&
        event.target.closest("[role=dialog],[role=alertdialog],[role=menu]")
      )
        return;

      if (event.key === "/") {
        const composer = document.getElementById("composer");
        if (composer) {
          event.preventDefault();
          composer.focus();
        }
      } else if (event.key === "?") {
        event.preventDefault();
        h.openHelp();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);
}
