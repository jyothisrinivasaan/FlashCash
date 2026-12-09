import { defineConfig } from 'vitest/config'

// Unit tests run in Node with an in-memory localStorage (see src/test/setup.ts).
export default defineConfig({
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts'],
    setupFiles: ['src/test/setup.ts'],
  },
})
