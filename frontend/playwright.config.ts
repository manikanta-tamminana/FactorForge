import { defineConfig, devices } from "@playwright/test";
import path from "node:path";
const repositoryRoot = path.resolve(process.cwd(), "..");
export default defineConfig({
  testDir: "./tests/e2e",
  use: { ...devices["Desktop Chrome"], baseURL: "http://127.0.0.1:5173" },
  webServer: [
    {
      command:
        process.env.FACTORFORGE_API_COMMAND ??
        "python3 -m uvicorn factorforge.api.main:app --app-dir backend --host 127.0.0.1 --port 8000",
      cwd: repositoryRoot,
      url: "http://127.0.0.1:8000/healthz",
      reuseExistingServer: !process.env.CI,
      env: {
        FACTORFORGE_DATA_DIR: "/tmp/factorforge-e2e-data",
        FACTORFORGE_DATABASE_PATH: "/tmp/factorforge-e2e.sqlite3",
      },
    },
    {
      command: "npm run dev",
      cwd: process.cwd(),
      url: "http://127.0.0.1:5173",
      reuseExistingServer: !process.env.CI,
    },
  ],
});
