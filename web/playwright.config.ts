import { existsSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { defineConfig, devices } from '@playwright/test'

// Use PLAYWRIGHT_CHROMIUM_PATH when set. Otherwise use a Chromium that is already cached on this machine
// if the one Playwright expects is not installed (no download needed).
const cache = join(homedir(), 'Library', 'Caches', 'ms-playwright')
const cachedShell = join(cache, 'chromium_headless_shell-1255', 'chrome-headless-shell-mac-arm64', 'chrome-headless-shell')
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_PATH ?? (existsSync(cachedShell) ? cachedShell : undefined)

const WEB = 'http://localhost:4173'
const BACKEND_PORT = '8765'

export default defineConfig({
  testDir: './e2e',
  testMatch: /.*\.spec\.ts/,
  timeout: 90_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [['list']],
  use: {
    baseURL: WEB,
    trace: 'retain-on-failure',
    ...devices['Pixel 7'],
    launchOptions: { executablePath },
  },
  webServer: [
    {
      command: 'sh e2e/start-backend.sh',
      url: `http://127.0.0.1:${BACKEND_PORT}/api/health`,
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: 'bun e2e/serve.ts',
      url: WEB,
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
})
