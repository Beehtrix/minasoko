import type { AmbientShot } from '../core/ambience';
import { BIRD_SPECIES, type BirdSpecies, type BirdSpeciesId } from './bird-species';
import type { BirdState } from './birds';

/** Um canto ou um bater de asas: o quê, onde e a altura (1 = a de sempre). */
export interface BirdCall {
  kind: AmbientShot;
  x: number;
  z: number;
  vary: number;
}

/** O que os cantos leem de uma ave (a `Bird` de wildlife/birds.ts serve). */
export interface CallingBird {
  readonly species: BirdSpecies;
  readonly state: BirdState;
  readonly position: { readonly x: number; readonly z: number };
}

/**
 * De quanto em quanto tempo (s, mínimo e variação) cada espécie canta, e se canta pousada ou em
 * voo. O corvo e o pardal falam pousados; o milhafre só lá no alto; a garça quase nunca.
 * `alarm`: a chance de gritar ao levantar voo de susto.
 */
export const BIRD_CALLS: Record<BirdSpeciesId, { shot: AmbientShot; every: readonly [number, number]; perched: boolean; flying: boolean; alarm: number }> = {
  crow: { shot: 'crow', every: [7, 14], perched: true, flying: true, alarm: 0.6 },
  sparrow: { shot: 'sparrow', every: [2.5, 5], perched: true, flying: false, alarm: 0 },
  kite: { shot: 'kite', every: [16, 22], perched: false, flying: true, alarm: 0 },
  heron: { shot: 'heron', every: [25, 30], perched: true, flying: true, alarm: 0.8 },
};

/** Até onde (m) uma ave é ouvida: mais longe que isto, nem sorteia (core/ambience.ts SHOTS). */
const HEARD = 80;
const SKY_HEARD = 240;

const SPECIES_ID = new Map<BirdSpecies, BirdSpeciesId>((Object.keys(BIRD_SPECIES) as BirdSpeciesId[]).map((id) => [BIRD_SPECIES[id], id]));

/**
 * Os cantos dos pássaros (wildlife/birds.ts), tirados do que cada ave faz: cada uma tem a sua vez
 * de cantar (sorteada no intervalo da espécie), e um bando que levanta voo bate as asas (uma vez
 * por bando, não por ave) e, de susto, o corvo e a garça gritam. Só a conta; quem toca é
 * core/ambience.ts, como os sons do trabalho dos aldeões.
 */
export class BirdCalls {
  // Por ave, sem segurar as de um mapa que já saiu (WeakMap)
  private next = new WeakMap<CallingBird, number>();
  private lastState = new WeakMap<CallingBird, BirdState>();
  /** Quando foi o último bater de asas de cada espécie (s): o bando inteiro soa como um só. */
  private readonly lastFlutter = new Map<BirdSpecies, number>();
  private time = 0;

  constructor(private readonly random: () => number = Math.random) {}

  update(dt: number, birds: readonly CallingBird[], listener: { x: number; z: number }): BirdCall[] {
    this.time += dt;
    const out: BirdCall[] = [];
    for (const b of birds) {
      const id = SPECIES_ID.get(b.species);
      if (!id) continue;
      const spec = BIRD_CALLS[id];
      const before = this.lastState.get(b);
      this.lastState.set(b, b.state);
      const d = Math.hypot(b.position.x - listener.x, b.position.z - listener.z);
      const heard = d < (id === 'kite' ? SKY_HEARD : HEARD);
      const at = (kind: AmbientShot, vary = 1): void => void out.push({ kind, x: b.position.x, z: b.position.z, vary });
      // Levantou voo agora (de um pouso): as asas, uma vez por bando, e às vezes o grito de susto
      if (before !== undefined && before !== 'fly' && b.state === 'fly' && heard) {
        if (this.time - (this.lastFlutter.get(b.species) ?? -Infinity) > 0.4) {
          this.lastFlutter.set(b.species, this.time);
          at('flutter', id === 'sparrow' ? 1.5 : id === 'heron' ? 0.7 : 1);
          if (this.random() < spec.alarm) at(spec.shot, 1.05);
        }
        this.next.set(b, this.time + this.wait(spec.every));
        continue;
      }
      let due = this.next.get(b);
      if (due === undefined) {
        // A primeira vez: cada ave começa num ponto diferente do intervalo, para não cantarem juntas
        due = this.time + this.random() * (spec.every[0] + spec.every[1]);
        this.next.set(b, due);
      }
      if (this.time < due) continue;
      this.next.set(b, this.time + this.wait(spec.every));
      const flying = b.state === 'fly';
      if (!heard || (flying ? !spec.flying : !spec.perched)) continue;
      at(spec.shot, 0.94 + this.random() * 0.12);
    }
    return out;
  }

  /** Esquece as aves de antes (outro mapa). */
  clear(): void {
    this.next = new WeakMap();
    this.lastState = new WeakMap();
    this.lastFlutter.clear();
  }

  private wait(every: readonly [number, number]): number {
    return every[0] + this.random() * every[1];
  }
}
