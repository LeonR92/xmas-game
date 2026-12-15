// @ts-check
import withNuxt from './.nuxt/eslint.config.mjs'

export default withNuxt(
  {
    ignores: ['.output/**', 'node_modules/**', 'e2e/.tmp/**', 'playwright-report/**', 'test-results/**'],
  },
  {
    // Test doubles for the browser (WebSocket, YouTube player) are loosely typed on purpose.
    files: ['tests/**', 'e2e/**'],
    rules: { '@typescript-eslint/no-explicit-any': 'off' },
  },
)
