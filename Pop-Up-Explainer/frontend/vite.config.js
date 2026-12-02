import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5260,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://localhost:8080',
        // Designing a detailed scene with the model can take a couple of minutes.
        timeout: 600000,
        proxyTimeout: 600000,
      },
    },
  },
})
