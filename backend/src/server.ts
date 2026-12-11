import Fastify from 'fastify';
import cors from '@fastify/cors';
import { config } from './config.js';
import { FileSaveStore } from './storage/file-save-store.js';
import { healthRoutes } from './routes/health.js';
import { saveRoutes } from './routes/saves.js';

const app = Fastify({ logger: { level: 'info' } });

await app.register(cors, { origin: config.corsOrigin });
await app.register(healthRoutes, { prefix: '/api' });
await app.register(saveRoutes, { prefix: '/api', store: new FileSaveStore(config.dataDir) });

try {
  await app.listen({ port: config.port, host: config.host });
} catch (err) {
  app.log.error(err);
  process.exit(1);
}
