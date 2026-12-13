/** Tamanho máximo de uma marca e quantas cabem no save (o resto é lixo). */
const MAX_FLAG = 64;
const MAX_FLAGS = 512;

/**
 * O que o mundo diz às conversas (começa com `@`): não é marca de conversa, é lido do jogo na hora
 * em que ela começa (main.ts) e não vai no save.
 * - `@chave`: a chave do templo já saiu do porão (com ela ou já usada no portão)
 * - `@templo`: o portão do templo afundado está aberto
 * - `@mizugumo`: ela tem os sapatos
 * - `@abade`: o Abade foi vencido
 * - `@mare-baixa` / `@mare-alta`: a maré está parada na baixa / na alta (subindo ou descendo, nenhuma)
 */
export const WORLD_FACTS = ['@chave', '@templo', '@mizugumo', '@abade', '@mare-baixa', '@mare-alta'] as const;
export type WorldFact = (typeof WORLD_FACTS)[number];

/** O nome da marca, sem o `!` da condição. */
export function flagOf(condition: string): string {
  return condition.startsWith('!') ? condition.slice(1) : condition;
}

/**
 * As marcas das conversas: o que já foi dito e escolhido ("tsubame:confia"). Vão no save, e as
 * conversas consultam (`{ if }`) para seguir por um caminho ou outro. As condições também perguntam
 * pelo mundo (`@abade`: WORLD_FACTS), que o jogo põe aqui antes de cada conversa (`setFacts`).
 */
export class DialogueFlags {
  private readonly set = new Set<string>();
  private readonly facts = new Set<string>();

  has(flag: string): boolean {
    return flag.startsWith('@') ? this.facts.has(flag) : this.set.has(flag);
  }

  /** Marca; as do mundo (`@`) não se marcam por conversa. */
  add(flag: string): void {
    if (!flag.startsWith('@') && this.set.size < MAX_FLAGS) this.set.add(flag);
  }

  /** O que vale no mundo agora (troca tudo o que havia). */
  setFacts(facts: Iterable<WorldFact>): void {
    this.facts.clear();
    for (const fact of facts) this.facts.add(fact);
  }

  /** Vale a condição? `'!marca'` é "sem a marca". */
  test(condition: string): boolean {
    return condition.startsWith('!') ? !this.has(condition.slice(1)) : this.has(condition);
  }

  clear(): void {
    this.set.clear();
    this.facts.clear();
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
  const out = [...new Set(raw.filter((f): f is string => typeof f === 'string' && f.length > 0 && f.length <= MAX_FLAG && !f.startsWith('@')))].slice(0, MAX_FLAGS);
  return out.length ? out : null;
}
