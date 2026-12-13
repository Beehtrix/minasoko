/** Tamanho máximo de uma marca e quantas cabem no save (o resto é lixo). */
const MAX_FLAG = 64;
const MAX_FLAGS = 512;

/**
 * As marcas das conversas: o que já foi dito e escolhido ("tsubame:confia"). Vão no save, e as
 * conversas consultam (`{ if }`) para seguir por um caminho ou outro.
 */
export class DialogueFlags {
  private readonly set = new Set<string>();

  has(flag: string): boolean {
    return this.set.has(flag);
  }

  add(flag: string): void {
    if (this.set.size < MAX_FLAGS) this.set.add(flag);
  }

  /** Vale a condição? `'!marca'` é "sem a marca". */
  test(condition: string): boolean {
    return condition.startsWith('!') ? !this.set.has(condition.slice(1)) : this.set.has(condition);
  }

  clear(): void {
    this.set.clear();
  }

  serialize(): string[] {
    return [...this.set];
  }

  load(list: readonly string[] | undefined): void {
    this.set.clear();
    for (const flag of list ?? []) this.add(flag);
  }
}

/** Lê as marcas de fora (o save): só textos curtos, sem repetição. Null se não sobrar nada. */
export function sanitizeFlags(raw: unknown): string[] | null {
  if (!Array.isArray(raw)) return null;
  const out = [...new Set(raw.filter((f): f is string => typeof f === 'string' && f.length > 0 && f.length <= MAX_FLAG))].slice(0, MAX_FLAGS);
  return out.length ? out : null;
}
