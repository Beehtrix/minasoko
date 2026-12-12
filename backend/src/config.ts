import { fileURLToPath } from 'node:url';

/** Porta do ambiente; vazia ou inválida cai na padrão (em vez de virar 0, aleatória, ou NaN). */
function portFrom(raw: string | undefined, fallback: number): number {
  const port = Number(raw);
  return raw && Number.isInteger(port) && port > 0 && port < 65536 ? port : fallback;
}

export const config = {
  port: portFrom(process.env.PORT, 3001),
  host: process.env.HOST ?? '127.0.0.1',
  // fileURLToPath, e não .pathname: uma pasta com espaço ou acento viraria "%20" e "%C3%A3"
  dataDir: process.env.DATA_DIR ?? fileURLToPath(new URL('../data/', import.meta.url)),
  corsOrigin: process.env.CORS_ORIGIN ?? 'http://localhost:5173',
};
