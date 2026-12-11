import { mkdir, readFile, writeFile, rm } from 'node:fs/promises';
import { join } from 'node:path';

/**
 * Armazena saves como arquivos JSON em disco.
 * Bom para desenvolvimento; trocar por banco de dados quando houver contas de usuário.
 */
export class FileSaveStore {
  constructor(private readonly dir: string) {}

  private path(slot: string): string {
    return join(this.dir, `save_${slot}.json`);
  }

  async get(slot: string): Promise<unknown | null> {
    try {
      return JSON.parse(await readFile(this.path(slot), 'utf8'));
    } catch (err) {
      if ((err as NodeJS.ErrnoException).code === 'ENOENT') return null;
      throw err;
    }
  }

  async put(slot: string, data: unknown): Promise<void> {
    await mkdir(this.dir, { recursive: true });
    await writeFile(this.path(slot), JSON.stringify(data, null, 2));
  }

  async delete(slot: string): Promise<void> {
    await rm(this.path(slot), { force: true });
  }
}
