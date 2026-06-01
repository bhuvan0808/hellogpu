import { defineConfig, devices } from "@playwright/test";
import os from "node:os";
import path from "node:path";

/**
 * E2E config. Playwright boots both servers automatically:
 *   - backend  : uvicorn on :8000  (uses the backend venv if present)
 *   - frontend : vite dev on :5173 (proxies /api -> :8000)
 *
 * reuseExistingServer lets you keep your own dev servers running while
 * iterating. Run with:  npm run test:e2e   (after: npm run test:e2e:install)
 */
// Path to the backend venv python, relative to the backend cwd used below.
const PY = process.env.HELLOGPU_PYTHON ||
  (process.platform === "win32"
    ? ".venv\\Scripts\\python.exe"
    : ".venv/bin/python");

export default defineConfig({
  testDir: "./e2e",
  // Keep artifacts out of the (OneDrive-synced) repo tree to avoid file locks.
  outputDir: path.join(os.tmpdir(), "hellogpu-pw-results"),
  timeout: 30_000,
  expect: { timeout: 7_000 },
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: "http://localhost:5173",
    trace: "on-first-retry",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      command: `${PY} -m uvicorn app.main:app --host 127.0.0.1 --port 8000`,
      cwd: "../backend",
      url: "http://127.0.0.1:8000/api/health",
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
    },
    {
      command: "npm run dev",
      url: "http://localhost:5173",
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
    },
  ],
});
