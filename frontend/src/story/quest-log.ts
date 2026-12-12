import { VILLAGER_ACTS, type VillagerAct } from '../villagers/villager-acts';
import { VILLAGER_TITLES, VILLAGER_WANTS } from '../villagers/village-director';
import type { Objective } from './objectives';

/**
 * O diário de missões: o rumo da história (a fila de `objectives.ts`) e os pedidos da vila. Cada
 * aldeão que aceita algo (VILLAGER_WANTS) vira um pedido: aparece quando a Nagi o cumprimenta (ou
 * dá algo a ele) pela primeira vez e se cumpre quando ele recebe o que queria. Só a conta: quem
 * desenha é a aba Missões do inventário.
 */

/** Como uma linha do diário aparece: feita, a da vez, aberta (pedido) ou ainda escondida. */
export type QuestState = 'done' | 'current' | 'open' | 'unknown';

export interface QuestEntry {
  id: string;
  kind: 'story' | 'village';
  state: QuestState;
  /** O que fazer (ou "???", escondida). */
  title: string;
  /** Uma linha a mais: onde fica, ou quem pediu. */
  detail: string;
}

/** O que vai no save. */
export interface QuestData {
  met: string[];
  done: string[];
}

export interface VillageRequest {
  id: string;
  job: VillagerAct;
  items: readonly string[];
}

/** Os pedidos, na ordem dos ofícios. */
export const VILLAGE_REQUESTS: readonly VillageRequest[] = VILLAGER_ACTS.flatMap((job) => {
  const items = VILLAGER_WANTS[job];
  return items ? [{ id: `pedido:${job}`, job, items }] : [];
});

export const HIDDEN_TITLE = '???';

const isJob = (v: unknown): v is VillagerAct => typeof v === 'string' && (VILLAGER_ACTS as readonly string[]).includes(v);

/** "onigiri", "onigiri ou pepino", "onigiri, pepino ou peixe". */
function either(names: string[]): string {
  if (names.length <= 1) return names[0] ?? '';
  return `${names.slice(0, -1).join(', ')} ou ${names[names.length - 1]}`;
}

export class QuestLog {
  private readonly metJobs = new Set<VillagerAct>();
  private readonly doneJobs = new Set<VillagerAct>();

  /** `itemName`: o nome de um item pelo id (o catálogo). */
  constructor(private readonly itemName: (id: string) => string = (id) => id) {}

  /** Ofícios já cumprimentados (para as conquistas). */
  get metCount(): number {
    return this.metJobs.size;
  }

  /** Pedidos já cumpridos. */
  get doneCount(): number {
    return VILLAGE_REQUESTS.filter((r) => this.doneJobs.has(r.job)).length;
  }

  /** A Nagi cumprimentou alguém deste ofício. True se é a primeira vez (um pedido pode ter aparecido). */
  met(job: VillagerAct): boolean {
    if (this.metJobs.has(job)) return false;
    this.metJobs.add(job);
    return true;
  }

  /** Alguém deste ofício recebeu `item`. True se isso cumpriu o pedido dele agora. */
  delivered(job: VillagerAct, item: string): boolean {
    this.met(job);
    const request = VILLAGE_REQUESTS.find((r) => r.job === job);
    if (!request || !request.items.includes(item) || this.doneJobs.has(job)) return false;
    this.doneJobs.add(job);
    return true;
  }

  /**
   * As linhas da história: as cumpridas, a da vez e, das que faltam, só a seguinte (escondida).
   * `reached`: quantas já se cumpriram. `mapName`: o nome do mapa pelo id.
   */
  storyEntries(list: readonly Objective[], reached: number, mapName: (id: string) => string | undefined): QuestEntry[] {
    const out: QuestEntry[] = [];
    list.forEach((o, i) => {
      if (i > reached + 1) return;
      const where = mapName(o.map) ?? '';
      if (i < reached) out.push({ id: o.id, kind: 'story', state: 'done', title: o.text, detail: where });
      else if (i === reached) out.push({ id: o.id, kind: 'story', state: 'current', title: o.text, detail: where });
      else out.push({ id: o.id, kind: 'story', state: 'unknown', title: HIDDEN_TITLE, detail: '' });
    });
    return out;
  }

  /** Os pedidos da vila: os já vistos (abertos ou feitos) e os que faltam conhecer, escondidos. */
  villageEntries(): QuestEntry[] {
    return VILLAGE_REQUESTS.map((r) => {
      const who = VILLAGER_TITLES[r.job];
      if (!this.metJobs.has(r.job)) return { id: r.id, kind: 'village', state: 'unknown', title: HIDDEN_TITLE, detail: '' };
      const what = either(r.items.map((id) => this.itemName(id).toLowerCase()));
      return { id: r.id, kind: 'village', state: this.doneJobs.has(r.job) ? 'done' : 'open', title: `Levar ${what} ${who.to}`, detail: who.name };
    });
  }

  clear(): void {
    this.metJobs.clear();
    this.doneJobs.clear();
  }

  serialize(): QuestData {
    return { met: [...this.metJobs], done: [...this.doneJobs] };
  }

  load(data: QuestData | null | undefined): void {
    this.clear();
    if (!data) return;
    for (const j of data.met) if (isJob(j)) this.metJobs.add(j);
    for (const j of data.done) if (isJob(j)) {
      this.metJobs.add(j);
      this.doneJobs.add(j);
    }
  }
}

/** Lê o diário do save: o que não servir some (o resto do save continua valendo). */
export function sanitizeQuests(raw: unknown): QuestData | null {
  if (typeof raw !== 'object' || raw === null) return null;
  const r = raw as Record<string, unknown>;
  const list = (v: unknown): string[] => (Array.isArray(v) ? [...new Set(v.filter(isJob))] : []);
  const met = list(r.met);
  const done = list(r.done);
  if (met.length === 0 && done.length === 0) return null;
  return { met, done };
}
