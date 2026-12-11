/// <reference types="vitest/config" />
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
  // Vários testes simulam minutos de jogo com a física real; com todos os arquivos rodando juntos,
  // passam dos 5 s padrão
  test: { testTimeout: 30_000 },
});
