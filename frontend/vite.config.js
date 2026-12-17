import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  test: {
    // fake browser so components can render in tests
    environment: 'jsdom',
    setupFiles: './src/testdata/setup.js',
    // lets testing library clean up the page after each test
    globals: true,
    // ms, for slow computers
    testTimeout: 30000,
    // west of utc, where a date can be read as the day before. ci runs in utc,
    // where that mistake wouldn't show
    env: { TZ: 'America/New_York' },
  },
})
