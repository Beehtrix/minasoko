import type { MapDefinition } from '../world/maps/map-definition';
import { CELLAR } from '../world/tide-flats';

/**
 * O rumo da história: uma fila de lugares aonde ir. Cada um se cumpre ao chegar perto; aí entra o
 * seguinte. Só a lógica, sem tela: a faixa de rumo e o mapa mostram o atual.
 */
export interface Objective {
  id: string;
  /** O que a Nagi deve fazer, como aparece na tela. */
  text: string;
  /** Em que mapa fica o lugar. */
  map: string;
  /** Onde: um ponto, ou o centro de um terreno (pelo nome, em `MapDefinition.sites`). */
  at: { x: number; z: number } | { site: string };
  /** Chegar a menos disto (m) cumpre. */
  radius: number;
  /**
   * Cumpre-se por um acontecimento, não pela chegada (ter um item, abrir uma porta, vencer o chefe):
   * vale em qualquer mapa, e `at` só serve para a faixa de rumo e o mapa mostrarem aonde ir.
   */
  done?: (ctx: ObjectiveContext) => boolean;
}

/** O que os objetivos por acontecimento podem perguntar ao jogo. */
export interface ObjectiveContext {
  /** A Nagi tem este item (mochila, barra ou itens-chave)? */
  has(item: string): boolean;
  /** Esta chave está no registro de itens pegos (baús, portas, chefes: PickupLedger)? */
  taken(key: string): boolean;
}

/** Rascunho aprovado em 2026-12-11: os primeiros passos, com o que já existe no mundo. */
export const OBJECTIVES: readonly Objective[] = [
  { id: 'vila', text: 'Atravessar a ponte até a vila', map: 'minasoko', at: { site: 'poço' }, radius: 9 },
  { id: 'santuario', text: 'Subir ao santuário do morro', map: 'minasoko', at: { site: 'santuário' }, radius: 12 },
  // Fase 7: o Templo dos Sinos Afundados. Estes se cumprem por acontecimento; `at` só mostra aonde ir
  // (a chave: no baú do porão afundado, CELLAR em world/tide-flats.ts; o portão: na ilhota a leste)
  { id: 'chave', text: 'Achar a chave do templo no porão afundado', map: 'minasoko', at: { x: CELLAR.x, z: CELLAR.z }, radius: 6, done: (c) => c.has('temple-key') },
  { id: 'templo', text: 'Abrir o portão do templo afundado', map: 'minasoko', at: { x: 262, z: -34 }, radius: 6, done: (c) => c.taken('minasoko/templo/porta') },
  { id: 'sapatos', text: 'Recuperar os sapatos mizugumo', map: 'templo', at: { site: 'câmara dos sapatos' }, radius: 8, done: (c) => c.has('mizugumo') },
  { id: 'abade', text: 'Enfrentar o Abade no Salão dos Sinos', map: 'templo', at: { site: 'salão dos sinos' }, radius: 12, done: (c) => c.taken('templo/abade') },
  // Cumpre-se do outro lado: chegando a Iwane pelo portão do sul
  { id: 'iwane', text: 'Seguir pelo portão do norte, rumo a Iwane', map: 'iwane', at: { site: 'portão do sul' }, radius: 14 },
];

/** No save, quando todos já se cumpriram. */
export const OBJECTIVES_DONE = 'fim';

/** O ponto do objetivo no mapa dele (null se o terreno não existir). */
export function objectivePoint(objective: Objective, def: MapDefinition): { x: number; z: number } | null {
  if ('x' in objective.at) return objective.at;
  const name = objective.at.site;
  const site = def.sites.find((s) => s.name === name);
  return site ? { x: site.x, z: site.z } : null;
}

export class ObjectiveTracker {
  private pos = 0;

  constructor(
    private readonly mapOf: (id: string) => MapDefinition | undefined,
    private readonly list: readonly Objective[] = OBJECTIVES,
  ) {}

  /** Quantos já se cumpriram (a posição do atual na fila). */
  get index(): number {
    return this.pos;
  }

  /** O objetivo atual; null quando todos já se cumpriram. */
  get current(): Objective | null {
    return this.list[this.pos] ?? null;
  }

  /** Para o save: o id do atual, ou `OBJECTIVES_DONE`. */
  get saveId(): string {
    return this.current?.id ?? OBJECTIVES_DONE;
  }

  /** Jogo novo: do primeiro. */
  reset(): void {
    this.pos = 0;
  }

  /** Do save. Um id que não existe (save antigo, objetivo removido) recomeça do primeiro. */
  restore(id: string | undefined): void {
    if (id === OBJECTIVES_DONE) {
      this.pos = this.list.length;
      return;
    }
    this.pos = Math.max(0, this.list.findIndex((o) => o.id === id));
  }

  /**
   * A Nagi está em (x, z) do mapa `mapId`. Devolve o objetivo cumprido agora, se algum (um por
   * vez: o seguinte só conta a partir da próxima chamada). `ctx`: para os que se cumprem por
   * acontecimento (`done`); sem isto, eles esperam.
   */
  update(mapId: string, x: number, z: number, ctx?: ObjectiveContext): Objective | null {
    const goal = this.current;
    if (!goal) return null;
    if (goal.done) {
      if (!ctx || !goal.done(ctx)) return null;
      this.pos++;
      return goal;
    }
    if (goal.map !== mapId) return null;
    const def = this.mapOf(goal.map);
    const at = def && objectivePoint(goal, def);
    if (!at || Math.hypot(at.x - x, at.z - z) > goal.radius) return null;
    this.pos++;
    return goal;
  }
}
