import type { FastifyInstance } from 'fastify';
import type { FileSaveStore } from '../storage/file-save-store.js';

const slotParams = {
  type: 'object',
  required: ['slot'],
  properties: { slot: { type: 'string', pattern: '^[a-zA-Z0-9_-]{1,32}$' } },
} as const;

/**
 * Save na nuvem (opcional). O jogo salva em localStorage primeiro;
 * estas rotas servem para sincronizar entre dispositivos no futuro.
 * TODO: autenticação antes de expor publicamente.
 */
export async function saveRoutes(app: FastifyInstance, opts: { store: FileSaveStore }): Promise<void> {
  const { store } = opts;

  app.get<{ Params: { slot: string } }>('/saves/:slot', { schema: { params: slotParams } }, async (req, reply) => {
    const data = await store.get(req.params.slot);
    if (data === null) return reply.code(404).send({ error: 'save não encontrado' });
    return data;
  });

  app.put<{ Params: { slot: string }; Body: Record<string, unknown> }>(
    '/saves/:slot',
    { schema: { params: slotParams, body: { type: 'object' } }, bodyLimit: 1024 * 1024 },
    async (req, reply) => {
      // Em milissegundos, como o jogo grava no navegador (sanitizeSave lê número)
      await store.put(req.params.slot, { ...req.body, savedAt: Date.now() });
      return reply.code(204).send();
    },
  );

  app.delete<{ Params: { slot: string } }>('/saves/:slot', { schema: { params: slotParams } }, async (req, reply) => {
    await store.delete(req.params.slot);
    return reply.code(204).send();
  });
}
