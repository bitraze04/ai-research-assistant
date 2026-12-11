// Regenerate typed API contracts from the FastAPI backend:
//   1. export the OpenAPI schema (no server or database needed)
//   2. generate src/lib/api/schema.d.ts from it
// Run after any backend schema change: `npm run api:generate`.
import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const frontend = path.resolve(here, "..");
const root = path.resolve(frontend, "..");

const candidates = [
  path.join(root, ".venv", "Scripts", "python.exe"), // Windows venv
  path.join(root, ".venv", "bin", "python"), // macOS / Linux venv
];
const python = candidates.find(existsSync) ?? "python";

const schemaFile = path.join(frontend, "openapi.json");
execFileSync(python, [path.join(root, "scripts", "export_openapi.py"), schemaFile], {
  cwd: root,
  stdio: "inherit",
});
execFileSync(
  process.execPath,
  [
    path.join(frontend, "node_modules", "openapi-typescript", "bin", "cli.js"),
    schemaFile,
    "-o",
    path.join(frontend, "src", "lib", "api", "schema.d.ts"),
  ],
  { cwd: frontend, stdio: "inherit" },
);
