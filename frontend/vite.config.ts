import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const defaultProxyTarget =
  process.env.VITE_API_PROXY_TARGET ?? 'http://127.0.0.1:8000';

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api/v1': {
        target: process.env.VITE_API_V1_PROXY_TARGET ?? defaultProxyTarget,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/v[123]/, ''),
      },
      '/api/v2': {
        target: process.env.VITE_API_V2_PROXY_TARGET ?? defaultProxyTarget,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/v[123]/, ''),
      },
      '/api/v3': {
        target: process.env.VITE_API_V3_PROXY_TARGET ?? defaultProxyTarget,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/v[123]/, ''),
      },
      '/chat': {
        target: defaultProxyTarget,
        changeOrigin: true,
      },
    },
  },
});
