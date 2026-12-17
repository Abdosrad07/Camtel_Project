import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import path from 'path';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src'),
    },
  },
  server: {
    port: 5173,
    host: true,
    proxy: {
      // Volet financier : /api/finance/* -> Camtel-Pulse backend (:5000) sous /api/*
      '/api/finance': {
        target: 'http://localhost:5000',
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/finance/, '/api'),
      },
      // Volet technique : /api/tech/* -> POSTrack backend (:8000) sous /api/*
      '/api/tech': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/tech/, '/api'),
      },
    },
  },
});
