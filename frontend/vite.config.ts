/// <reference types="vitest/config" />
import { readFileSync } from "node:fs";
import path from "node:path";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

/** Production security headers (also applied by nginx; see nginx.conf). */
const { _comment: _, ...securityHeaders } = JSON.parse(
  readFileSync(new URL("./security-headers.json", import.meta.url), "utf8"),
) as Record<string, string>;

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  // In development the browser talks only to Vite; Vite forwards API calls to
  // FastAPI, so both share one origin and no CORS configuration is needed.
  const backend = env.BACKEND_URL ?? "http://127.0.0.1:8000";

  return {
    plugins: [react(), tailwindcss()],
    resolve: {
      alias: { "@": path.resolve(import.meta.dirname, "src") },
    },
    build: {
      // Never inline fonts as data: URLs; the Content-Security-Policy blocks them.
      assetsInlineLimit: (file) => (/\.(woff2?|ttf)$/.test(file) ? false : undefined),
      rolldownOptions: {
        output: {
          // Framework code changes rarely: a separate file stays cached in the
          // browser across app updates. Pages are split by the router (lazy).
          codeSplitting: {
            groups: [
              {
                name: "framework",
                test: /node_modules[\\/](react|react-dom|scheduler|react-router|@tanstack)[\\/]/,
                priority: 2,
              },
              {
                name: "ui",
                test: /node_modules[\\/](@radix-ui|radix-ui|@floating-ui|cmdk|sonner)[\\/]/,
                priority: 1,
              },
            ],
          },
        },
      },
    },
    // `vite preview` serves the production build with production headers, so
    // end-to-end tests catch anything the Content-Security-Policy would block.
    preview: {
      headers: securityHeaders,
      proxy: {
        "/api": { target: backend, changeOrigin: true },
        "/health": { target: backend, changeOrigin: true },
      },
    },
    server: {
      port: 5173,
      proxy: {
        "/api": { target: backend, changeOrigin: true },
        "/health": { target: backend, changeOrigin: true },
      },
    },
    test: {
      environment: "jsdom",
      globals: false,
      setupFiles: ["./src/test/setup.ts"],
      include: ["src/**/*.test.{ts,tsx}"], // e2e/ belongs to Playwright
      css: false,
      restoreMocks: true,
    },
  };
});
