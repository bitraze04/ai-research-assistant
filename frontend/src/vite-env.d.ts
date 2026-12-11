/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Optional API origin. Defaults to the page's own origin (via the dev proxy). */
  readonly VITE_API_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
