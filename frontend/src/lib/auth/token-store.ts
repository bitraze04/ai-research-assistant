/**
 * Holds the access token (memory + localStorage) and notifies subscribers.
 *
 * Security note: localStorage is readable by any script on the page, so the
 * app never renders untrusted HTML (enforced by lint) and should be served with
 * a strict Content-Security-Policy. Moving to an httpOnly cookie needs backend
 * support and is a planned improvement.
 */

const STORAGE_KEY = "ra.auth";
/** Treat tokens as expired slightly early to avoid racing the server clock. */
const EXPIRY_SKEW_MS = 30_000;

export interface StoredToken {
  token: string;
  /** Epoch milliseconds. */
  expiresAt: number;
}

type Listener = () => void;

function readStorage(): StoredToken | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed: unknown = JSON.parse(raw);
    if (
      typeof parsed === "object" &&
      parsed !== null &&
      typeof (parsed as StoredToken).token === "string" &&
      typeof (parsed as StoredToken).expiresAt === "number"
    ) {
      return parsed as StoredToken;
    }
  } catch {
    /* corrupt or unavailable storage */
  }
  return null;
}

function isExpired(stored: StoredToken): boolean {
  return Date.now() >= stored.expiresAt - EXPIRY_SKEW_MS;
}

class TokenStore {
  private current: StoredToken | null = null;
  private listeners = new Set<Listener>();

  constructor() {
    const stored = readStorage();
    this.current = stored && !isExpired(stored) ? stored : null;
    if (typeof window !== "undefined") {
      // Keep tabs in sync: signing out in one tab signs out the others.
      window.addEventListener("storage", (event) => {
        if (event.key !== STORAGE_KEY) return;
        const next = readStorage();
        this.current = next && !isExpired(next) ? next : null;
        this.emit();
      });
    }
  }

  /** The token, or null if absent or expired. */
  getToken(): string | null {
    if (this.current && isExpired(this.current)) {
      this.clear();
    }
    return this.current?.token ?? null;
  }

  getExpiresAt(): number | null {
    return this.current?.expiresAt ?? null;
  }

  set(token: string, expiresInSeconds: number): void {
    this.current = { token, expiresAt: Date.now() + expiresInSeconds * 1000 };
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(this.current));
    } catch {
      /* private mode: keep it in memory only */
    }
    this.emit();
  }

  clear(): void {
    const had = this.current !== null;
    this.current = null;
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch {
      /* ignore */
    }
    if (had) this.emit();
  }

  subscribe = (listener: Listener): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  /** Snapshot for useSyncExternalStore. */
  snapshot = (): string | null => this.current?.token ?? null;

  private emit(): void {
    for (const listener of this.listeners) listener();
  }
}

export const tokenStore = new TokenStore();
