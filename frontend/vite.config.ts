import { defineConfig } from 'vite';

export default defineConfig({
  server: {
    port: 5173,
    // Em dev, /api vai para o backend (npm run dev:back)
    proxy: { '/api': 'http://localhost:3001' },
  },
  // O rapier3d-compat embute o WASM em base64 (~5 MB), por isso o limite maior
  build: { target: 'es2022', sourcemap: true, chunkSizeWarningLimit: 6000 },
  optimizeDeps: { exclude: ['@dimforge/rapier3d-compat'] },
});
