import "@testing-library/jest-dom/vitest";

import { cleanup, configure } from "@testing-library/react";
import { afterAll, afterEach, beforeAll, vi } from "vitest";

import { tokenStore } from "@/lib/auth/token-store";

import { server } from "./server";

// Pages are lazy-loaded; the first import of a page in a test file can take
// over a second, so give async queries more room than the 1s default.
configure({ asyncUtilTimeout: 4000 });

// jsdom lacks matchMedia; the theme provider and toasts query it.
Object.defineProperty(window, "matchMedia", {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    addListener: vi.fn(),
    removeListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
});

// Browser APIs jsdom lacks that Radix menus, dialogs and tooltips rely on.
class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}
globalThis.ResizeObserver ??= ResizeObserverStub as unknown as typeof ResizeObserver;
Element.prototype.hasPointerCapture ??= () => false;
Element.prototype.releasePointerCapture ??= () => {};
Element.prototype.scrollIntoView ??= () => {};
Element.prototype.scrollTo ??= () => {};

// Fail loudly if a test makes a request no handler expects.
// (MSW 3 renamed this option from `onUnhandledRequest`.)
beforeAll(() => server.listen({ onUnhandledFrame: "error" }));
afterEach(() => {
  cleanup();
  server.resetHandlers();
  tokenStore.clear();
  localStorage.clear();
  sessionStorage.clear();
  document.title = "";
});
afterAll(() => server.close());
