/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Where the FastAPI backend runs in dev. Override: API_TARGET=http://192.168.1.50:8000 npm run dev
const apiTarget = process.env.API_TARGET ?? 'http://localhost:8000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Dev only: the browser talks to Vite (:5173), Vite forwards these to FastAPI.
    // Same origin for the browser → no CORS needed on the backend.
    proxy: {
      '/api': apiTarget,
      '/health': apiTarget,
    },
  },
  test: {
    environment: 'node',          // our tests only touch plain classes, no DOM
    include: ['src/**/*.test.ts'],
  },
})
