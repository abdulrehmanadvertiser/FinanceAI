import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

// The dev server forwards /api calls to FastAPI (port 8000), so the browser
// talks to one address and we avoid cross-origin (CORS) problems.
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      manifest: {
        name: 'FinanceAI',
        short_name: 'FinanceAI',
        description: 'AI-Powered Personal Finance & Expense Intelligence',
        theme_color: '#EBEBE9',
        background_color: '#EBEBE9',
        display: 'standalone',
        icons: [
          { src: 'icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: 'icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: 'icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,svg,png,woff2}'],
        // these addresses always go to the server, never to the saved copy of the app
        navigateFallbackDenylist: [/^\/api\//, /^\/health/, /^\/docs/],
      },
    }),
  ],
  build: { chunkSizeWarningLimit: 1000 },   // the chart library is large; that's fine here
  server: {
    host: true,
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/health': 'http://127.0.0.1:8000',
    },
  },
})
