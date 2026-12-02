import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5270,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://localhost:8090',
        timeout: 600000,
        proxyTimeout: 600000,
      },
    },
  },
})
