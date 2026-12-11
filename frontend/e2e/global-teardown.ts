import { execFileSync } from "node:child_process";

import { PYTHON, REPO_ROOT } from "../playwright.config";

/** Delete every account this run created. */
export default function globalTeardown() {
  execFileSync(PYTHON, ["scripts/e2e_cleanup.py"], { cwd: REPO_ROOT, stdio: "inherit" });
}
