import type { Lantern } from '../world/lanterns';

/** Onde a Nagi volta quando a vida acaba: o lugar seco em que ela estava junto de uma lanterna. */
export interface Checkpoint {
  map: string;
  x: number;
  y: number;
  z: number;
  facing: number;
}

export const checkpointConfig = {
  /** Passar a até isto (m) de uma lanterna de pedra acesa faz dela o ponto de retorno. */
  touchReach: 3,
};

/** Uma lanterna, como chave: mapa e posição (as lanternas não andam). */
export function lanternKey(map: string, l: Pick<Lantern, 'x' | 'z'>): string {
  return `${map}:${Math.round(l.x * 10)}:${Math.round(l.z * 10)}`;
}

/**
 * O ponto de retorno: a última lanterna de pedra (*tōrō*) acesa que a Nagi acendeu ou por que passou
 * perto. O lugar guardado é onde ela pisava (seco), não a lanterna, então dá sempre para ficar em pé.
 */
export class CheckpointTracker {
  private point: Checkpoint | null = null;
  private key: string | null = null;

  get current(): Checkpoint | null {
    return this.point;
  }

  /**
   * A cada passo, com a Nagi no chão: a lanterna de pedra acesa mais perto, se for outra que não a
   * atual, vira o ponto de retorno. Devolve true quando muda (para a tela dar um sinal).
   */
  update(map: string, lanterns: readonly Lantern[], feet: { x: number; z: number }, stand: { x: number; y: number; z: number }, facing: number): boolean {
    let best: Lantern | null = null;
    let bestD = checkpointConfig.touchReach;
    for (const l of lanterns) {
      if (l.kind !== 'stone' || !l.lit) continue;
      // O seco guardado tem que ser ali do lado: andando na água (mizugumo) perto da lanterna, o último
      // seco ficou para trás (num toco do lago) e não serve de volta; ela marca ao pisar a margem
      if (Math.hypot(l.x - stand.x, l.z - stand.z) > checkpointConfig.touchReach + 0.5) continue;
      const d = Math.hypot(l.x - feet.x, l.z - feet.z);
      if (d <= bestD) [best, bestD] = [l, d];
    }
    return best ? this.mark(map, best, stand, facing) : false;
  }

  /** Acendeu uma lanterna: ela vira o ponto de retorno (de pedra ou não). */
  kindled(map: string, lantern: Lantern, stand: { x: number; y: number; z: number }, facing: number): boolean {
    return this.mark(map, lantern, stand, facing);
  }

  /** Volta a um ponto salvo (ou a nenhum). */
  restore(point: Checkpoint | null): void {
    this.point = point ? { ...point } : null;
    this.key = null;
  }

  /** Jogo novo: sem ponto de retorno (vale a partida do mapa). */
  reset(): void {
    this.restore(null);
  }

  private mark(map: string, lantern: Lantern, stand: { x: number; y: number; z: number }, facing: number): boolean {
    const key = lanternKey(map, lantern);
    if (key === this.key) return false;
    // Voltando de um save: o ponto guardado não diz de que lanterna é. A primeira lanterna tocada que
    // é a dele só é reconhecida, sem o sinal de "novo ponto" (ela continuou o jogo ali do lado)
    const p = this.point;
    if (this.key === null && p && p.map === map && Math.hypot(lantern.x - p.x, lantern.z - p.z) <= checkpointConfig.touchReach + 0.5) {
      this.key = key;
      return false;
    }
    this.key = key;
    this.point = { map, x: stand.x, y: stand.y, z: stand.z, facing };
    return true;
  }
}

/** Coordenadas fora disto são lixo (nenhum mapa chega perto). */
const MAX_COORD = 10_000;

/** Lê um ponto de retorno vindo de fora (save); estragado vira null. */
export function sanitizeCheckpoint(raw: unknown, knownMap: (id: string) => boolean): Checkpoint | null {
  if (typeof raw !== 'object' || raw === null) return null;
  const c = raw as Record<string, unknown>;
  const coord = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) && Math.abs(v) < MAX_COORD;
  if (typeof c.map !== 'string' || !knownMap(c.map) || !coord(c.x) || !coord(c.y) || !coord(c.z)) return null;
  return { map: c.map, x: c.x, y: c.y, z: c.z, facing: coord(c.facing) ? c.facing : 0 };
}

/** Um lugar para pôr a Nagi em pé, virada para `facing`. */
export interface StandSpot {
  x: number;
  y: number;
  z: number;
  facing: number;
}

/**
 * Onde ela aparece ao continuar: o lugar salvo, se estiver seco o bastante com as águas já no nível
 * do save (a água pode ter subido depois que ela pisou ali: o sino tocado antes do autosave); senão,
 * a lanterna do ponto de retorno (se for deste mapa e não estiver funda); senão, a partida do mapa.
 * Cada ponto sobe até o chão (`floorAt` + 5 cm) antes de medir a água.
 */
export function continueSpot(
  map: string,
  saved: StandSpot,
  checkpoint: Checkpoint | null,
  spawn: { x: number; y: number; z: number },
  world: { floorAt(x: number, z: number): number; depthAt(x: number, y: number, z: number): number },
  wadeDepth: number,
): StandSpot {
  const lift = (p: StandSpot): StandSpot => ({ x: p.x, y: Math.max(p.y, world.floorAt(p.x, p.z) + 0.05), z: p.z, facing: p.facing });
  const dry = (p: StandSpot): boolean => world.depthAt(p.x, p.y, p.z) <= wadeDepth;
  const here = lift(saved);
  if (dry(here)) return here;
  if (checkpoint && checkpoint.map === map) {
    const back = lift(checkpoint);
    if (dry(back)) return back;
  }
  return { x: spawn.x, y: spawn.y, z: spawn.z, facing: saved.facing };
}
