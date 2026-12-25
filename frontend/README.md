# Frontend

React + TypeScript web app for the AI Research & Knowledge Assistant.

## Run it

Start the backend first (from the repository root):

```powershell
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Then, in a second terminal:

```powershell
cd frontend
npm install        # first time only
npm run dev        # http://localhost:5173
```

Vite forwards `/api` and `/health` to the backend at `http://127.0.0.1:8000`, so the
browser sees a single origin and no CORS setup is needed. Set `BACKEND_URL` to proxy to
a different backend address.

## Scripts

| Command                | What it does                                                  |
| ---------------------- | ------------------------------------------------------------- |
| `npm run dev`          | Development server with hot reload.                           |
| `npm run build`        | Type-check and build for production into `dist/`.             |
| `npm run typecheck`    | TypeScript only.                                              |
| `npm run lint`         | ESLint.                                                       |
| `npm run format`       | Prettier (also sorts Tailwind classes).                       |
| `npm test`             | Unit and integration tests (Vitest, Testing Library, MSW).    |
| `npm run test:e2e`     | End-to-end tests in a real browser (Playwright), see below.   |
| `npm run api:generate` | Regenerate typed API contracts after a backend schema change. |

## Tests

**Unit and integration** (`npm test`, `src/**/*.test.tsx`): Vitest + Testing Library
render the real app (routes, providers) against MSW request handlers. MSW exists only
in tests; the app never contains mock data. `src/test/chat-backend.ts` is an in-memory
copy of the chat API for full flows.

**End-to-end** (`npm run test:e2e`, `e2e/`): Playwright drives Chromium against the
production build (`vite preview`) and the real FastAPI backend and database. It starts
both servers itself (or reuses ones already running) and covers:

- sign-in, registration, sign-out, wrong password, duplicate email, redirects
- uploading a PDF, asking about it and opening the cited passage,
- a real conversation with the configured model (skip with `E2E_SKIP_LLM=1`),
  auto-title, reload, rename and delete
- command menu, shortcuts, settings, theme persistence, sidebar
- the mobile layout (Pixel 7 viewport, no horizontal scroll)
- **accessibility**: axe-core scans every page in light and dark themes and fails on
  serious or critical WCAG 2.1 A/AA problems
- **security headers**: every test runs under the production Content-Security-Policy
  and fails on any violation or uncaught page error (`e2e/fixtures.ts`)

Set `E2E_API_PORT` to start the test API beside one already running on port 8000.
Test accounts are `e2e-…@example.com`; `scripts/e2e_cleanup.py` deletes them before and
after each run. Install the browser once with `npx playwright install chromium`.

## Docker

`Dockerfile` builds the app with Node and serves it with nginx (`nginx.conf`) on port 8080. nginx serves the app, routes unknown paths to it (client-side routing), caches
fingerprinted `/assets/` forever and revalidates `index.html`, and proxies `/api` and
`/health` to the `api` service. From the repository root, `docker compose up --build`
runs the database, API and frontend together; open `http://localhost:8080`.

## Typed API contracts

`src/lib/api/schema.d.ts` is generated from the backend's OpenAPI schema
(`openapi.json`, exported by `scripts/export_openapi.py` without starting a server).
Every request goes through the typed client in `src/lib/api/client.ts`, so a backend
change that breaks the frontend fails `npm run typecheck`. Don't edit the generated
files by hand; run `npm run api:generate`.

Errors are normalised into one `ApiError` type (`src/lib/api/errors.ts`) that reads the
backend's `{ "error": { "code", "message", "details" } }` format, including field-level
validation messages and `Retry-After`.

## Structure

```text
src/
  app/            providers, router, root layout
  components/
    ui/           shared primitives (shadcn/ui style: Radix + Tailwind + cva)
    layout/       page-level layout pieces
    brand/        logo
  features/
    auth/         API calls, auth provider and context, route guards, pages
    chat/         sessions and messages: queries, cache updates, sidebar, workspace pages
    documents/    upload, processing status, filters, download, delete
    settings/     account, appearance, usage statistics
  lib/
    api/          typed client, generated schema, errors, type aliases
    auth/         token storage
    theme/        light/dark/system theme
  pages/          app-level pages (404, error boundary, landing)
  styles/         design tokens and global CSS
  test/           test setup, MSW server, render helpers
```

## Keyboard shortcuts

| Keys                    | Action                                               |
| ----------------------- | ---------------------------------------------------- |
| `Ctrl/⌘ K`              | Command menu (pages, conversations, theme, sign out) |
| `Ctrl/⌘ Shift O`        | New chat                                             |
| `Ctrl/⌘ \`              | Show or hide the sidebar                             |
| `/`                     | Focus the message box                                |
| `?`                     | List all shortcuts                                   |
| `Enter` / `Shift Enter` | Send / new line                                      |

Single-key shortcuts are ignored while typing in a field. The list lives in
`src/components/layout/shortcuts.ts`.

## Bundles

Each page is loaded on demand (`lazy` routes in `src/app/router.tsx`), so signing in
doesn't download the chat renderer. Framework code (React, React Router, TanStack
Query) and UI primitives are split into their own files (`vite.config.ts`) that stay
cached across app updates. If a deploy removes a page file an open tab still expects,
the page shows "A new version is available" with a reload button.

## Design system

Tokens live in `src/styles/globals.css` (OKLCH colors, light and dark). Surfaces are
neutral; a single indigo accent (`--primary`, `--ring`) marks primary actions, links
and focus. Change those variables (and `--primary-text`, the indigo used for links) to
rebrand. Text colours meet WCAG AA (4.5:1) in both themes; in dark mode the button fill
is darker than the link colour so white labels stay readable.

## Security notes

- The access token is stored in `localStorage`. Model and user content are never
  rendered as raw HTML; ESLint forbids `dangerouslySetInnerHTML`.
- Production responses carry a strict Content-Security-Policy (`script-src 'self'`,
  no inline scripts; `frame-ancestors 'none'`) and other security headers. They're
  defined in `security-headers.json`, applied by `vite preview` so the end-to-end tests
  run under them, and mirrored in `nginx.conf`. Keep those two in sync.
  `style-src` allows inline styles because React and Radix position elements with
  `style` attributes. The pre-paint theme script is a file (`public/theme-init.js`).
- Any request rejected with 401 signs the user out and clears all cached data.

## Toolchain notes

TypeScript is pinned to 5.9 because `openapi-typescript` and `typescript-eslint` don't
support TypeScript 6+ yet.
