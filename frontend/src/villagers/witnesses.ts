import { witnessConfig } from '../data/config';

/** Um ponto no mundo. */
export interface WitnessPoint {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/** O que os aldeões podem ver a cada passo (o main.ts monta). */
export interface WitnessInput {
  /** Os pés da Nagi. */
  readonly nagi: WitnessPoint;
  /** Golpes neste passo: dela num inimigo, ou de um inimigo nela (onde). */
  readonly strikes: readonly WitnessPoint[];
  /** Inimigos caídos ou dormindo. */
  readonly fallen: readonly WitnessPoint[];
  /** Nuvens de fumaça que estouraram neste passo. */
  readonly smoke: readonly WitnessPoint[];
  /** A linha de visão (a da furtividade). */
  lineOfSight(ax: number, ay: number, az: number, bx: number, by: number, bz: number): boolean;
}

/** Quem pode ver: os pés e para onde está virado (rad, 0 = +z). O índice é o do aldeão no mapa. */
export interface WitnessViewer {
  readonly index: number;
  readonly position: WitnessPoint;
  readonly facing: number;
}

/** O que ele viu: um golpe, um caído ou a fumaça estourando. */
export type SightingKind = 'strike' | 'fallen' | 'smoke';

/** Alguém viu algo novo neste passo (e pode reagir). */
export interface Sighting<V extends WitnessViewer = WitnessViewer> {
  readonly viewer: V;
  readonly kind: SightingKind;
  readonly at: WitnessPoint;
}

type Config = typeof witnessConfig;
type Known = { x: number; y: number; z: number };

/** Dentro do alcance e na frente dele (sem olhar paredes). */
export function inFront(v: WitnessViewer, at: { x: number; z: number }, cfg: Config = witnessConfig): boolean {
  const dx = at.x - v.position.x;
  const dz = at.z - v.position.z;
  if (Math.hypot(dx, dz) > cfg.range) return false;
  const off = Math.atan2(dx, dz) - v.facing;
  return Math.abs(Math.atan2(Math.sin(off), Math.cos(off))) < cfg.sightHalfAngle;
}

/**
 * Os aldeões como testemunhas (docs/design/mechanics.md, Furtividade): quem vê a Nagi lutando, um
 * guarda caído ou a fumaça estourar grita (um ruído que os guardas ouvem) e foge para longe dela;
 * fica escondido um tempo e volta. Aqui fica só o ver: alcance, frente, linha de visão dos olhos dele
 * até o ponto, e a memória dos caídos (um caído continua "visto" a cada passo, mas é um incidente
 * só por aldeão). Quem grita e foge é o VillageDirector.
 */
export class Witnesses {
  /** Os caídos que cada aldeão (pelo índice) já viu e que continuam no chão. */
  private readonly known = new Map<number, Known[]>();

  constructor(private readonly cfg: Config = witnessConfig) {}

  /**
   * A cada passo: quem viu algo novo e pode reagir (`canReact`; quem já foge ou se esconde não grita
   * de novo). Um golpe e a fumaça valem no passo em que acontecem; um caído vale uma vez por aldeão,
   * enquanto continuar no chão: quem o vê sem poder reagir também guarda, e não grita depois por ele.
   */
  see<V extends WitnessViewer>(input: WitnessInput, viewers: readonly V[], canReact: (v: V) => boolean): Sighting<V>[] {
    this.forgetRisen(input.fallen);
    const out: Sighting<V>[] = [];
    for (const v of viewers) {
      const free = canReact(v);
      const seen = this.firstNew(v, input, free);
      if (seen && free) out.push({ viewer: v, ...seen });
    }
    return out;
  }

  /** Esquece tudo (troca de mapa). */
  clear(): void {
    this.known.clear();
  }

  /** O primeiro acontecimento novo que `v` vê; se só guarda (não pode reagir), olha só os caídos. */
  private firstNew(v: WitnessViewer, input: WitnessInput, free: boolean): { kind: SightingKind; at: WitnessPoint } | null {
    const { cfg } = this;
    const eye = { x: v.position.x, y: v.position.y + cfg.eyeHeight, z: v.position.z };
    const clear = (x: number, y: number, z: number): boolean => input.lineOfSight(eye.x, eye.y, eye.z, x, y, z);
    let found: { kind: SightingKind; at: WitnessPoint } | null = null;
    if (free) {
      for (const s of input.strikes) {
        if (inFront(v, s, cfg) && clear(s.x, s.y, s.z)) return { kind: 'strike', at: s };
      }
      for (const s of input.smoke) {
        if (!inFront(v, s, cfg)) continue;
        // A nuvem tapa o próprio meio: olha a borda do lado dele (ou o meio, se ele está dentro)
        const dx = v.position.x - s.x;
        const dz = v.position.z - s.z;
        const d = Math.hypot(dx, dz);
        const edge = Math.min(cfg.smokeEdge, d * 0.9) / (d || 1);
        if (clear(s.x + dx * edge, s.y + cfg.smokeHeight, s.z + dz * edge)) return { kind: 'smoke', at: s };
      }
    }
    // Os caídos: cada um vale uma vez; todos os que ele vê agora ficam guardados
    let known = this.known.get(v.index);
    for (const f of input.fallen) {
      if (!inFront(v, f, cfg) || !clear(f.x, f.y + cfg.fallenHeight, f.z)) continue;
      if (known?.some((k) => Math.hypot(k.x - f.x, k.z - f.z) < cfg.sameBody)) continue;
      if (!known) this.known.set(v.index, (known = []));
      known.push({ x: f.x, y: f.y, z: f.z });
      found ??= { kind: 'fallen', at: f };
    }
    return found;
  }

  /** O caído que levantou (ou sumiu) sai da memória; o que se mexeu um pouco (arrastado na água) acompanha. */
  private forgetRisen(fallen: readonly WitnessPoint[]): void {
    for (const [index, list] of this.known) {
      for (let i = list.length - 1; i >= 0; i--) {
        const k = list[i];
        let best: WitnessPoint | null = null;
        let bestD = this.cfg.sameBody;
        for (const f of fallen) {
          const d = Math.hypot(f.x - k.x, f.z - k.z);
          if (d < bestD) [best, bestD] = [f, d];
        }
        if (best) Object.assign(k, { x: best.x, y: best.y, z: best.z });
        else list.splice(i, 1);
      }
      if (list.length === 0) this.known.delete(index);
    }
  }
}
