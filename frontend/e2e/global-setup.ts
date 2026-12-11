import { execFileSync } from "node:child_process";

import { PYTHON, REPO_ROOT } from "../playwright.config";

/** Remove leftover test accounts from an interrupted earlier run. */
export default function globalSetup() {
  execFileSync(PYTHON, ["scripts/e2e_cleanup.py"], { cwd: REPO_ROOT, stdio: "inherit" });
}
