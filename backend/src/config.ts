export const config = {
  port: Number(process.env.PORT ?? 3001),
  host: process.env.HOST ?? '127.0.0.1',
  dataDir: process.env.DATA_DIR ?? new URL('../data/', import.meta.url).pathname,
  corsOrigin: process.env.CORS_ORIGIN ?? 'http://localhost:5173',
};
