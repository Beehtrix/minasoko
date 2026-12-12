import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

/** O nome de um slot: o mesmo que as rotas aceitam (nada de "/" ou ".." chegando ao disco). */
const SLOT = /^[a-zA-Z0-9_-]{1,32}$/;

/**
 * Armazena saves como arquivos JSON em disco.
 * Bom para desenvolvimento; trocar por banco de dados quando houver contas de usuário.
 */
export class FileSaveStore {
  private writes = 0;

  constructor(private readonly dir: string) {}

  private path(slot: string): string {
    if (!SLOT.test(slot)) throw new Error(`slot inválido: ${JSON.stringify(slot)}`);
    return join(this.dir, `save_${slot}.json`);
  }

  /** O save do slot, ou null se não há (ou se o arquivo está estragado). */
  async get(slot: string): Promise<unknown | null> {
    let text: string;
    try {
      text = await readFile(this.path(slot), 'utf8');
    } catch (err) {
      if ((err as NodeJS.ErrnoException).code === 'ENOENT') return null;
      throw err;
    }
    try {
      return JSON.parse(text);
    } catch {
      return null;
    }
  }

  /** Grava num arquivo à parte e troca de uma vez: um crash no meio não deixa o save pela metade. */
  async put(slot: string, data: unknown): Promise<void> {
    const path = this.path(slot);
    await mkdir(this.dir, { recursive: true });
    const temp = `${path}.${process.pid}.${this.writes++}.tmp`;
    try {
      await writeFile(temp, JSON.stringify(data, null, 2));
      await rename(temp, path);
    } catch (err) {
      await rm(temp, { force: true });
      throw err;
    }
  }

  async delete(slot: string): Promise<void> {
    await rm(this.path(slot), { force: true });
  }
}
