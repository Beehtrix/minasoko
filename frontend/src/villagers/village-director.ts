import * as THREE from 'three';
import { cellRandom } from '../core/random';
import type { Lantern } from '../world/lanterns';
import type { VillagerAct } from './villager-acts';
import { KINDLE_AT, POUR_AT } from './villager-gestures';
import type { Villager, Villagers } from './villagers';

/** As falas da Nagi para os aldeões, pelo trabalho de cada um. Eles não falam: respondem com gestos. */
export const GREET_LINES: Record<VillagerAct, readonly string[]> = {
  sweep: ['Bom dia. O quintal está um brinco.', 'Não pare por minha causa.', 'O vento não ajuda, né?'],
  'draw-water': ['A água do poço ainda está boa?', 'Pesado, esse balde.', 'Água limpa é sorte, hoje em dia.'],
  'tend-rack': ['A colheita foi boa?', 'Esse arroz seca até amanhã.', 'Cheira a palha nova.'],
  hoe: ['A terra está dura?', 'Bom trabalho.', 'Que não chova antes da colheita.'],
  'mend-net': ['A rede ainda aguenta?', 'Peixe hoje?', 'O mar está calmo.'],
  sit: ['Descansando?', 'Belo lugar para ver a estrada.', 'Boa tarde.'],
  carry: ['Quer ajuda com isso?', 'Cuidado com as costas.', 'Mais um fardo?'],
  stroll: ['Bom dia.', 'Indo longe?', 'Passe bem.'],
};

/** A Nagi, quando alguém se curva para o Mogu e ele se curva de volta (e derrama o prato). */
export const MOGU_BOW_LINES = ['Ele não resiste a uma reverência.', 'Lá se foi a água de novo, Mogu.', 'Aqui ainda respeitam os kappas.'];
/** Quando alguém se assusta com o Mogu. */
export const MOGU_WARY_LINES = ['Calma, ele é comigo.', 'Ele não morde.', 'É só um kappa. Um educado.'];
/** Quando a aldeã do poço enche o prato dele. */
export const MOGU_WATER_LINES = ['Obrigada pela água.', 'Ela sempre guarda um balde para você, Mogu.'];
/**
 * O que cada aldeão dá à Nagi quando ela o cumprimenta: o lavrador, pepino da horta (para o Mogu);
 * quem seca o arroz e o velho sentado, um onigiri.
 */
export const VILLAGER_GIFTS: Partial<Record<VillagerAct, { item: string; count: number }>> = {
  hoe: { item: 'cucumber', count: 2 },
  'tend-rack': { item: 'onigiri', count: 1 },
  sit: { item: 'onigiri', count: 1 },
};
/** O agradecimento da Nagi, por item. */
export const GIFT_LINES: Record<string, readonly string[]> = {
  onigiri: ['Para mim? Obrigada.', 'Ainda está quentinho. Obrigada!', 'Vou guardar para a estrada.'],
  cucumber: ['Pepino! O Mogu vai adorar.', 'Obrigada. Ele merece.', 'Da horta? Ele agradece.'],
};
/** Quando não cabe mais nada na mochila. */
export const FULL_LINES = ['Não tenho onde levar. Obrigada mesmo assim.', 'A mochila está cheia.'];
/** Quando a Nagi assusta alguém correndo ou rolando por perto. */
export const SORRY_LINES = ['Perdão!', 'Com licença!', 'Desculpe, desculpe.'];

export const villageConfig = {
  /** Até onde (m) a Nagi cumprimenta alguém com Interagir. */
  greetReach: 2.6,
  /** A resposta do aldeão vem depois de a Nagi começar a se curvar (s). */
  replyDelay: 0.6,
  /** O Mogu a menos disto (m) de um aldeão: ele reage. A aldeã do poço o vê de mais perto. */
  moguNotice: 4.5,
  wellReach: 3.5,
  /** Prato abaixo disto: a aldeã do poço oferece água. */
  wellDish: 0.6,
  /** Correndo (m/s) ou rolando a menos de `startle` m de alguém, ela o assusta; golpe a menos de `cower` m, ele se encolhe. */
  runSpeed: 5.2,
  startle: 3.2,
  cower: 3.5,
  /** Quem vê uma lanterna apagar a até isto (m) olha para ela; alguém reacende depois de `relight` s. */
  witness: 14,
  relight: [25, 40] as [number, number],
  relightReach: 25,
  /** Dois aldeões a menos disto (m) se cumprimentam; um que anda para perto de outro conversa. */
  passBy: 2.6,
  chatReach: 4.5,
  /** Esperas (s): por aldeão, para cada tipo de reação; e entre duas reações ao Mogu, no geral. */
  greetWait: 4,
  /** Quem dá algo espera isto (s) para dar de novo; com a Nagi ferida, o onigiri vem mais cedo. */
  giftWait: 240,
  giftWaitHurt: 90,
  /** O presente chega depois de a reverência começar (s). */
  giftAt: 1.2,
  /** O Mogu se curva de volta e derrama o prato: espaçado, para a vila não secá-lo. */
  moguWait: 90,
  moguGap: 25,
  scareWait: 8,
  nodWait: 30,
  chatWait: [60, 90] as [number, number],
  wipeWait: [40, 80] as [number, number],
};
const cfg = villageConfig;

/** O que o diretor lê do jogo a cada quadro. */
export interface VillageSense {
  nagi: { feet: THREE.Vector3; speed: number; state: string };
  mogu: { feet: THREE.Vector3; dish: number; swimming: boolean; visible: boolean } | null;
  lanterns: readonly Lantern[];
}

/** Uma deixa para o jogo executar (legenda, gesto da Nagi, o Mogu, som). */
export type VillageCue =
  | { kind: 'line'; text: string }
  | { kind: 'nagiBow' }
  | { kind: 'moguBow'; at: THREE.Vector3 }
  | { kind: 'moguWater'; at: THREE.Vector3 }
  | { kind: 'kindled'; lantern: Lantern }
  /** Um aldeão deu um item à Nagi. */
  | { kind: 'gift'; item: string; count: number; at: THREE.Vector3 };

type Later = { at: number; run: () => void };

/**
 * A vida da vila: decide como os aldeões reagem à Nagi (cumprimento, susto, golpe por perto), ao
 * Mogu (reverência ou desconfiança; a aldeã do poço enche o prato dele), às lanternas que apagam
 * (olham, apontam, e alguém vai reacender) e uns aos outros (acenos, conversas, enxugar a testa).
 * Mexe nos aldeões direto; o que é da Nagi e do Mogu sai como deixa (`VillageCue`).
 */
export class VillageDirector {
  private clock = 0;
  private draws = 0;
  private moguGap = 0;
  private readonly later: Later[] = [];
  private readonly cues: VillageCue[] = [];
  /** Até quando (relógio do diretor) cada aldeão espera para cada tipo de reação. */
  private readonly waits = new Map<string, number>();
  private readonly lines = new Map<string, number>();
  /** Quando (relógio do diretor) cada aldeão deu algo pela última vez. */
  private readonly gifts = new Map<number, number>();
  /** Lanternas que alguém já vai reacender. */
  private readonly pending = new Set<Lantern>();

  constructor(private readonly village: Villagers) {
    // Os primeiros passeios e enxugadas de testa ficam espalhados no tempo
    village.villagers.forEach((v) => {
      this.waits.set(`chat:${v.index}`, this.span(cfg.chatWait) * 0.5);
      this.waits.set(`wipe:${v.index}`, this.span(cfg.wipeWait) * 0.5);
    });
  }

  get villagers(): readonly Villager[] {
    return this.village.villagers;
  }

  /** O aldeão que a Nagi cumprimentaria agora: o mais perto, a até `greetReach`, e mais perto que o Mogu. */
  greetable(feet: THREE.Vector3, mogu: THREE.Vector3 | null): Villager | null {
    let best: Villager | null = null;
    let bestD = cfg.greetReach;
    for (const v of this.village.villagers) {
      if (!v.object.visible || v.state === 'errand') continue;
      const d = Math.hypot(v.position.x - feet.x, v.position.z - feet.z);
      if (d <= bestD) [best, bestD] = [v, d];
    }
    if (best && mogu && Math.hypot(mogu.x - feet.x, mogu.z - feet.z) < bestD) return null;
    return best;
  }

  /**
   * A Nagi cumprimentou `v` (Interagir): ela se curva e fala; ele responde com um gesto. Quem tem o
   * que dar (VILLAGER_GIFTS) às vezes se curva oferecendo e dá: de tempos em tempos, e o onigiri mais
   * cedo se ela estiver ferida.
   */
  greet(v: Villager, hurt = false): VillageCue[] {
    const cues: VillageCue[] = [{ kind: 'nagiBow' }, { kind: 'line', text: this.pick(`greet:${v.job}`, GREET_LINES[v.job]) }];
    if (!this.ready(`greet:${v.index}`, cfg.greetWait)) return cues;
    const gift = VILLAGER_GIFTS[v.job];
    const wait = hurt && gift?.item === 'onigiri' ? cfg.giftWaitHurt : cfg.giftWait;
    if (gift && this.clock - (this.gifts.get(v.index) ?? -Infinity) >= wait) {
      this.gifts.set(v.index, this.clock);
      this.after(cfg.replyDelay, () => v.play('bowDeep'));
      this.after(cfg.replyDelay + cfg.giftAt, () => this.cues.push({ kind: 'gift', item: gift.item, count: gift.count, at: v.position.clone() }));
      return cues;
    }
    // Quem está de mãos livres faz a reverência inteira; quem carrega ou trabalha acena; às vezes, um adeus
    const busy = v.job === 'carry' || v.job === 'hoe' || v.job === 'sweep';
    const reply = busy ? 'nod' : this.random() < 0.25 ? 'wave' : 'bowDeep';
    this.after(cfg.replyDelay, () => v.play(reply));
    return cues;
  }

  /** Uma lanterna acabou de apagar (o jato do Mogu): quem viu olha, um aponta, e depois alguém reacende. */
  lanternDoused(l: Lantern): void {
    const at = new THREE.Vector3(l.x, l.y, l.z);
    let pointer: Villager | null = null;
    let pointerD = cfg.witness;
    for (const v of this.village.villagers) {
      const d = Math.hypot(v.position.x - l.x, v.position.z - l.z);
      if (d > cfg.witness) continue;
      v.watch(at, 5);
      if (!v.occupied && d < pointerD) [pointer, pointerD] = [v, d];
    }
    const p = pointer as Villager | null;
    if (p) this.after(0.6, () => !p.occupied && p.play('point', at));
    if (this.pending.has(l)) return;
    this.pending.add(l);
    this.after(this.span(cfg.relight), () => this.sendToRelight(l));
  }

  /** A cada quadro, com o jogo rodando. Devolve as deixas do quadro. */
  update(dt: number, s: VillageSense): VillageCue[] {
    this.clock += dt;
    this.moguGap -= dt;
    for (let i = this.later.length - 1; i >= 0; i--) {
      if (this.later[i].at > this.clock) continue;
      const job = this.later.splice(i, 1)[0];
      job.run();
    }
    const villagers = this.village.villagers;
    for (const v of villagers) {
      if (!v.object.visible) continue;
      this.reactToNagi(v, s);
      if (s.mogu?.visible) this.reactToMogu(v, s.mogu);
    }
    this.villageLife(villagers);
    return this.cues.splice(0);
  }

  // ---------- reações ----------

  private reactToNagi(v: Villager, s: VillageSense): void {
    if (v.occupied) return;
    const d = Math.hypot(v.position.x - s.nagi.feet.x, v.position.z - s.nagi.feet.z);
    if (s.nagi.state === 'attack' && d < cfg.cower && this.ready(`scare:${v.index}`, cfg.scareWait)) {
      v.play('cower', null, s.nagi.feet);
      return;
    }
    const rushing = s.nagi.state === 'roll' || s.nagi.speed > cfg.runSpeed;
    if (rushing && d < cfg.startle && this.ready(`scare:${v.index}`, cfg.scareWait)) {
      v.play('startle', null, s.nagi.feet);
      if (this.random() < 0.3) this.after(0.5, () => this.line('sorry', SORRY_LINES));
    }
  }

  private reactToMogu(v: Villager, mogu: NonNullable<VillageSense['mogu']>): void {
    if (v.occupied) return;
    const d = Math.hypot(v.position.x - mogu.feet.x, v.position.z - mogu.feet.z);
    const at = mogu.feet.clone();
    // A aldeã do poço: prato baixo e ele perto, ela verte o balde para ele
    if (v.job === 'draw-water' && !mogu.swimming && mogu.dish < cfg.wellDish && d < cfg.wellReach && this.ready(`well:${v.index}`, 60)) {
      v.play('pour', at);
      // Depois de dar a água ela não se curva para ele (ele derramaria tudo de volta)
      this.waits.set(`mogu:${v.index}`, this.clock + cfg.moguWait);
      this.after(POUR_AT, () => this.cues.push({ kind: 'moguWater', at: v.position.clone() }));
      this.after(POUR_AT + 1.4, () => this.line('water', MOGU_WATER_LINES));
      return;
    }
    if (d > cfg.moguNotice || this.moguGap > 0 || !this.ready(`mogu:${v.index}`, cfg.moguWait)) return;
    this.moguGap = cfg.moguGap;
    if (v.temperament === 'reverent') {
      // Reverência ao guardião do rio; ele se curva de volta (e o prato derrama)
      v.play('bowDeep', at);
      if (!mogu.swimming) this.after(0.8, () => this.cues.push({ kind: 'moguBow', at: v.position.clone() }));
      if (this.random() < 0.5) this.after(2.8, () => this.line('moguBow', MOGU_BOW_LINES));
    } else {
      v.play('startle', at, mogu.feet);
      v.watch(at, 5);
      if (this.random() < 0.35) this.after(0.9, () => this.line('moguWary', MOGU_WARY_LINES));
    }
  }

  // ---------- vida própria ----------

  private villageLife(villagers: readonly Villager[]): void {
    for (const a of villagers) {
      if (!a.object.visible || a.occupied) continue;
      // Quem anda e passa perto de alguém: os dois se cumprimentam com a cabeça
      if (a.state === 'walk') {
        for (const b of villagers) {
          if (b === a || b.occupied || !b.object.visible) continue;
          if (Math.hypot(a.position.x - b.position.x, a.position.z - b.position.z) > cfg.passBy) continue;
          const pair = a.index < b.index ? `${a.index}-${b.index}` : `${b.index}-${a.index}`;
          if (!this.ready(`nod:${pair}`, cfg.nodWait)) continue;
          a.play('nod', b.position);
          this.after(0.3, () => !b.occupied && b.play('nod', a.position));
        }
      }
      // Quem passeia e parou perto de alguém trabalhando: conversam um pouco
      if (a.state === 'pause' && a.job === 'stroll') {
        const b = villagers.find((x) => x !== a && !x.occupied && x.object.visible && !['stroll', 'carry'].includes(x.job) && Math.hypot(a.position.x - x.position.x, a.position.z - x.position.z) < cfg.chatReach);
        if (b && this.ready(`chat:${a.index}`, this.span(cfg.chatWait))) {
          a.play('chat', b.position);
          b.play('chat', a.position);
        }
      }
      // Quem descansa do trabalho pesado enxuga a testa de vez em quando
      if (a.state === 'rest' && (a.job === 'hoe' || a.job === 'sweep' || a.job === 'draw-water') && this.ready(`wipe:${a.index}`, this.span(cfg.wipeWait))) {
        a.play('wipe');
      }
    }
  }

  /** Manda o aldeão livre mais perto reacender a lanterna (se ninguém o fez antes). */
  private sendToRelight(l: Lantern): void {
    if (l.lit) return void this.pending.delete(l);
    const ground = this.village.ground;
    let best: Villager | null = null;
    let bestD = cfg.relightReach;
    for (const v of this.village.villagers) {
      if (v.occupied || v.job === 'sit') continue;
      const d = Math.hypot(v.position.x - l.x, v.position.z - l.z);
      if (d < bestD) [best, bestD] = [v, d];
    }
    const v = best as Villager | null;
    if (!v) {
      // Ninguém por perto agora: tenta de novo daqui a pouco
      this.after(15, () => this.sendToRelight(l));
      return;
    }
    // Para de frente para a lanterna, a um passo dela, no lado de quem vem. As lanternas ficam
    // dentro de terrenos (torii, santuário) e quem trabalha fica dentro do quintal: o caminho liga os
    // pontos livres mais próximos, e as pontas vão em linha reta até o posto e até a lanterna
    const dx = v.position.x - l.x;
    const dz = v.position.z - l.z;
    const len = Math.hypot(dx, dz) || 1;
    const stand = { x: l.x + (dx / len) * 0.9, z: l.z + (dz / len) * 0.9 };
    const home = { x: v.position.x, z: v.position.z };
    const a = ground.nearestClear(home.x, home.z, 4);
    const b = ground.nearestClear(stand.x, stand.z, 5);
    const middle = a && b ? ground.path(a, b) : null;
    if (!a || !b || !middle) {
      this.after(15, () => this.sendToRelight(l));
      return;
    }
    const there = [a, ...middle, stand];
    const back = [...there].reverse().slice(1).concat([home]);
    const target = new THREE.Vector3(l.x, l.y, l.z);
    v.sendOnErrand(
      there.map((p) => ({ ...p, stop: false })),
      back.map((p) => ({ ...p, stop: false })),
      target,
      'kindle',
      KINDLE_AT,
      () => {
        this.pending.delete(l);
        if (l.lit) return;
        l.lit = true;
        this.cues.push({ kind: 'kindled', lantern: l });
      },
    );
  }

  // ---------- miúdos ----------

  private line(key: string, pool: readonly string[]): void {
    this.cues.push({ kind: 'line', text: this.pick(key, pool) });
  }

  private after(seconds: number, run: () => void): void {
    this.later.push({ at: this.clock + seconds, run });
  }

  /** Pode reagir de novo com esta chave? Se sim, marca a próxima vez daqui a `wait` s. */
  private ready(key: string, wait: number): boolean {
    if ((this.waits.get(key) ?? -Infinity) > this.clock) return false;
    this.waits.set(key, this.clock + wait);
    return true;
  }

  /** Uma das variações, nunca a mesma de antes. */
  private pick(key: string, pool: readonly string[]): string {
    const last = this.lines.get(key) ?? -1;
    let i = Math.floor(this.random() * pool.length);
    if (i === last) i = (i + 1) % pool.length;
    this.lines.set(key, i);
    return pool[i];
  }

  private span([min, max]: [number, number]): number {
    return min + (max - min) * this.random();
  }

  private random(): number {
    return cellRandom(this.draws++, Math.floor(this.clock * 10), 4421);
  }
}
