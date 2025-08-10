import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    host: true, // or '0.0.0.0'
    port: 5173,
    strictPort: true, // optional
    allowedHosts: [
    'localhost',
    '127.0.0.1',
    'whatsapp-frontend-latest.onrender.com', // your Render domain
    ],
  },

  preview: {
    host: true, // or '0.0.0.0'
    port: 3000, // or whatever you use for preview
    allowedHosts: [
    'localhost',
    '127.0.0.1',
    'whatsapp-frontend-latest.onrender.com',
    ],
  },
})
