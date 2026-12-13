import * as THREE from 'three';
import { cellRandom } from '../core/random';
import type { Lantern } from '../world/lanterns';
import type { VillagerAct } from './villager-acts';
import type { RoutePoint } from './villager-plan';
import { BREAK_GESTURES, HAND_AT, KINDLE_AT, POUR_AT, SHOO_AT, STOOP_AT, type VillagerGesture } from './villager-gestures';
import { HEALING_GIFTS, VILLAGER_GIFTS } from './villager-gifts';
import type { Villager, Villagers } from './villagers';
import { Witnesses, type WitnessInput } from './witnesses';
import { witnessConfig } from '../data/config';
import type { ShoutVoiceKind } from './village-sounds';
import type { NoiseEvent } from '../enemies/enemy-ai';

export { GIFT_LINES, VILLAGER_GIFTS, type VillagerGift } from './villager-gifts';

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
/** O que cada um aceita da Nagi (e agradece com uma reverência funda). Os outros recusam com a cabeça. */
export const VILLAGER_WANTS: Partial<Record<VillagerAct, readonly string[]>> = {
  sit: ['cucumber', 'onigiri'],
  hoe: ['onigiri'],
  sweep: ['onigiri'],
  'draw-water': ['onigiri'],
  'mend-net': ['onigiri'],
  'tend-rack': ['cucumber'],
};
/**
 * Quem é cada um, pelo ofício, como aparece nas missões: `name` sozinho, `to` depois de "levar algo".
 * (Dois aldeões com o mesmo ofício contam como um só pedido.)
 */
export const VILLAGER_TITLES: Record<VillagerAct, { name: string; to: string }> = {
  sweep: { name: 'Quem varre o quintal', to: 'a quem varre o quintal' },
  'draw-water': { name: 'A aldeã do poço', to: 'à aldeã do poço' },
  'tend-rack': { name: 'A aldeã do varal de arroz', to: 'à aldeã do varal de arroz' },
  hoe: { name: 'O lavrador', to: 'ao lavrador' },
  'mend-net': { name: 'O pescador', to: 'ao pescador' },
  sit: { name: 'O velho da casa de chá', to: 'ao velho da casa de chá' },
  carry: { name: 'O carregador do armazém', to: 'ao carregador do armazém' },
  stroll: { name: 'Quem passeia pela vila', to: 'a quem passeia pela vila' },
};
/** O que ela diz ao dar, por item. */
export const GIVE_LINES: Record<string, readonly string[]> = {
  cucumber: ['Para o seu chá.', 'Fresquinho, da horta.', 'Um pepino. O Mogu que não veja.'],
  onigiri: ['Para o intervalo.', 'Come alguma coisa. Trabalho pesado.', 'Sobrou um. Fica com você.'],
};
/** Quando alguém devolve o que ela deixou cair. */
export const RETURN_LINES = ['Ah, caiu? Obrigada.', 'Não precisava. Mas obrigada.', 'Nem vi que tinha deixado.'];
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
  /** Quem dá algo espera isto (s) para dar de novo; com a Nagi ferida, o que cura vem mais cedo. */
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
  /** Quem a vê treinar: de `watchFrom` a `watchTo` m, de frente para ela; alguns aplaudem o golpe final. */
  watchFrom: 3,
  watchTo: 12,
  clapChance: 0.5,
  clapWait: 25,
  /** O giro e o mergulho assustam a até isto (m). */
  bigScare: 5.5,
  /** Golpe ou queda dela a até isto (m): mão na boca. */
  gaspReach: 10,
  gaspWait: 12,
  /** Ela num telhado (pés acima do chão de terra mais que `roof` m) a até `roofReach` m: "desce daí". */
  roof: 1.5,
  roofReach: 12,
  roofWait: 25,
  /** Ela na beira da água funda, a até isto (m): "não, não". */
  warnReach: 10,
  warnWait: 30,
  /** Comendo o onigiri que alguém deu há menos disto (s), a até `thanksReach` m dele: ele acena contente. */
  thanksWithin: 180,
  thanksReach: 12,
  /** Pausas do trabalho: de quanto em quanto (s) quem descansa faz uma. */
  breakWait: [26, 50] as [number, number],
  /** O sino: quem está livre a até isto (m) do santuário (ou do sino) se curva para lá. */
  bellReach: 120,
  /** Corvos pousados a até isto (m) de quem cuida do varal: ele espanta. */
  crowReach: 8,
  shooWait: 20,
  /** Um cervo a até isto (m): quem vê olha; um aponta. */
  deerReach: 14,
  deerWait: 60,
  /** Quem carrega o fardo ajeita o ombro de vez em quando. */
  hitchWait: [35, 70] as [number, number],
  /** O Mogu fazendo graça a até isto (m): quem vê ri de mão na boca. */
  funnyReach: 10,
  funnyWait: 40,
  /** Quem desconfia do Mogu: depois de tantos encontros acena; depois de tantos, se curva. */
  trustNod: 3,
  trustBow: 5,
  /** A aldeã do poço acena quando ele passa de prato cheio, a até isto (m). */
  wellWave: 6,
  /** Quem recebe um presente dela dá o dele de novo em tanto menos tempo (fração da espera). */
  thankfulWait: 0.25,
  /** Item largado a até isto (m) de alguém livre: ele pega e devolve, se ela estiver a até `returnReach` m quando ele chega. */
  fetchReach: 6,
  returnReach: 3.5,
  /** Ninguém livre agora: tenta de novo a cada `fetchRetry` s, até `fetchTries` vezes. */
  fetchRetry: 1.5,
  fetchTries: 5,
  /** Mais perto que isto (m), quem busca ou devolve um item vai em linha reta. */
  directWalk: 3,
  /** Lanterna apagada a até `lanternHint` m de alguém livre, com ela a até `lanternNear` m: ele aponta. */
  lanternHint: 8,
  lanternNear: 10,
  lanternHintWait: 30,
  /** Ela acende uma lanterna: quem está a até isto (m) acena aprovando. */
  approveReach: 12,
};

/** Os gestos do Mogu que fazem graça para a vila. */
const FUNNY_ACTS: ReadonlySet<string> = new Set(['floatBack', 'spout', 'sit', 'yawn', 'snap', 'shake', 'stretch', 'tapFoot']);
const cfg = villageConfig;
/** Os gestos à toa, que qualquer reação interrompe. */
const LIGHT_GESTURES: ReadonlySet<VillagerGesture> = new Set<VillagerGesture>([...BREAK_GESTURES, 'hitch']);

/** O que o diretor lê do jogo a cada quadro. */
export interface VillageSense {
  nagi: {
    feet: THREE.Vector3;
    speed: number;
    state: string;
    /** Quanto os pés dela estão acima do chão de terra (m): num telhado, bem acima. */
    aloft?: number;
    /** Hesitando na beira da água funda. */
    wary?: boolean;
    /** O que ela fez desde o último quadro. */
    events?: readonly VillageEvent[];
  };
  /** Os corvos pousados e os cervos calmos do mapa, para quem trabalha reagir. */
  crows?: readonly THREE.Vector3[];
  deer?: readonly THREE.Vector3[];
  mogu: {
    feet: THREE.Vector3;
    dish: number;
    swimming: boolean;
    visible: boolean;
    /** O gesto que ele está fazendo (boiar de costas, esguichar, sentar...), se algum. */
    act?: string | null;
  } | null;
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
  | { kind: 'gift'; item: string; count: number; at: THREE.Vector3 }
  /** Alguém abanou os braços para os corvos pousados ali: eles levantam voo. */
  | { kind: 'shoo'; at: THREE.Vector3 }
  /** Alguém devolveu o que ela deixou cair (ela recebe, como um presente). */
  | { kind: 'returned'; item: string; count: number; at: THREE.Vector3 }
  /** Ela já tinha ido embora: ele deixa o item no chão onde está. */
  | { kind: 'redrop'; item: string; count: number; at: THREE.Vector3 }
  /** Uma testemunha gritou ali (o som: villagers/village-sounds.ts, `ShoutVoice`; o ruído sai por `takeShouts`). */
  | { kind: 'shout'; at: THREE.Vector3; voice: ShoutVoiceKind };

/** O que a Nagi fez, para a vila reagir: um golpe que começou (qual), golpe sofrido, comer. */
export type VillageEvent = { kind: 'strike'; finisher: boolean; around: boolean } | { kind: 'hurt' } | { kind: 'eat'; item: string };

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
  /** Quem foi pegar um item que ela largou (e, pego, vai levar até ela). */
  private readonly fetching: { v: Villager; item: string; count: number; home: { x: number; z: number }; got: boolean }[] = [];
  /** Onde ela estava no último quadro (para quem vai devolver algo a ela). */
  private readonly nagiAt = new THREE.Vector3(500, 0, 500);
  /** Quantas vezes quem desconfia do Mogu já o encontrou (vai se acostumando). */
  private readonly trust = new Map<number, number>();
  /** A última pausa de cada um (para não repetir). */
  private readonly lastBreak = new Map<number, VillagerGesture>();
  /** Quem deu o último presente, o quê e quando (relógio do diretor). */
  private lastGift: { v: Villager; item: string; at: number } | null = null;

  /**
   * `giftsAgo`: há quantos segundos cada aldeão (pelo índice) deu algo, de quando ela esteve neste
   * mapa antes (`giftMemory()`); sem isso, sair e voltar pelo portão renderia presentes sem fim.
   */
  constructor(
    private readonly village: Villagers,
    giftsAgo?: ReadonlyMap<number, number>,
  ) {
    giftsAgo?.forEach((ago, index) => this.gifts.set(index, -ago));
    // Os primeiros passeios e enxugadas de testa ficam espalhados no tempo
    village.villagers.forEach((v) => {
      this.waits.set(`chat:${v.index}`, this.span(cfg.chatWait) * 0.5);
      this.waits.set(`wipe:${v.index}`, this.span(cfg.wipeWait) * 0.5);
      this.waits.set(`break:${v.index}`, this.span(cfg.breakWait) * 0.6);
      this.waits.set(`hitch:${v.index}`, this.span(cfg.hitchWait) * 0.5);
    });
  }

  /** Há quantos segundos cada aldeão deu algo pela última vez (para o próximo diretor deste mapa). */
  giftMemory(): Map<number, number> {
    return new Map([...this.gifts].map(([index, at]) => [index, this.clock - at]));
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

  // --- testemunhas (agente "Testemunhas") ---
  /** O ver das testemunhas: alcance, frente, linha de visão e a memória dos caídos (villagers/witnesses.ts). */
  private readonly witnesses = new Witnesses();
  /** Os gritos ainda não lidos pelo jogo (`takeShouts`). */
  private readonly shouts: NoiseEvent[] = [];
  /** Até quando (relógio do diretor) cada aldeão, pelo índice, está assustado demais para gritar de novo. */
  private readonly scared = new Map<number, number>();

  /**
   * A cada passo fixo: o que os aldeões podem ver (villagers/witnesses.ts). Quem vê a luta, um caído
   * ou a fumaça estourar leva um susto, grita (um ruído que os guardas ouvem, `takeShouts`) e foge
   * para longe da Nagi, correndo, até um ponto livre; lá fica agachado e escondido um tempo e volta ao
   * que fazia. Quem já foge ou se esconde não grita de novo. Ninguém dedura: só o grito.
   */
  witness(input: WitnessInput): void {
    const viewers = this.village.villagers.filter((v) => v.object.visible);
    for (const { viewer: v, at } of this.witnesses.see(input, viewers, (x) => this.calm(x))) {
      const her = new THREE.Vector3(input.nagi.x, input.nagi.y, input.nagi.z);
      this.shout(v);
      v.watch(at, 3);
      // Numa tarefa (reacender, devolver algo): grita e segue, para não largar a lanterna apagada
      if (v.state === 'errand') {
        this.scared.set(v.index, this.clock + witnessConfig.hide);
        continue;
      }
      // O velho no banco não sai correndo: encolhe-se ali mesmo
      if (v.job === 'sit') {
        this.hideHere(v, her);
        continue;
      }
      v.play('startle', null, her);
      this.scared.set(v.index, this.clock + witnessConfig.startle + 0.5);
      this.after(witnessConfig.startle, () => this.flee(v, her));
    }
  }

  /** Os gritos de quem viu, desde a última leitura: ruídos que os guardas ouvem. */
  takeShouts(): NoiseEvent[] {
    return this.shouts.splice(0);
  }

  /** Pode gritar e fugir: nem fugindo, nem escondido, nem no susto de agora há pouco. */
  private calm(v: Villager): boolean {
    return !v.hiding && (this.scared.get(v.index) ?? -Infinity) <= this.clock;
  }

  /** O grito: um ruído forte no lugar dele, à altura da cabeça, e o som (uma deixa para o jogo). */
  private shout(v: Villager): void {
    const p = v.position;
    this.cues.push({ kind: 'shout', at: p.clone().setY(p.y + witnessConfig.eyeHeight), voice: v.kind.id === 'villager-man' || v.kind.id === 'masu' ? 'man' : 'woman' });
    this.shouts.push({ x: p.x, y: p.y + witnessConfig.eyeHeight, z: p.z, radius: witnessConfig.shoutRadius, strength: witnessConfig.shoutStrength, source: 'shout' });
  }

  /**
   * Corre para longe de `from` (a Nagi) até um ponto livre a `fleeDistance` m, pelo caminho livre:
   * tenta direto para longe dela e vai abrindo o ângulo (na beira da água ou contra um muro, o único
   * jeito pode ser de lado). Lá se agacha e fica `hide` s; depois volta pelo mesmo caminho e retoma o
   * que fazia. Sem para onde correr (um canto fechado), esconde-se onde está.
   */
  private flee(v: Villager, from: THREE.Vector3): void {
    if (v.hiding || v.state === 'errand') return;
    const wc = witnessConfig;
    const home = { x: v.position.x, z: v.position.z };
    const away = Math.hypot(home.x - from.x, home.z - from.z);
    const base = away > 0.1 ? Math.atan2(home.x - from.x, home.z - from.z) : v.facing + Math.PI;
    const ground = this.village.ground;
    // Quem trabalha dentro de um quintal sai em linha reta até o ponto livre mais perto, um pouco mais longe se preciso
    const start = ground.nearestClear(home.x, home.z, 4) ?? ground.nearestClear(home.x, home.z, 8);
    if (start) {
      for (const turn of [0, 0.5, -0.5, 1, -1, 1.5, -1.5, 2, -2, 2.5, -2.5]) {
        const a = base + turn;
        const spot = ground.nearestClear(home.x + Math.sin(a) * wc.fleeDistance, home.z + Math.cos(a) * wc.fleeDistance, 3);
        // O esconderijo tem de ficar mais longe dela do que ele está agora
        if (!spot || Math.hypot(spot.x - from.x, spot.z - from.z) < away + wc.fleeDistance * 0.3) continue;
        const middle = ground.path(start, spot);
        if (!middle) continue;
        const there = [start, ...middle];
        const back = [...there].reverse().slice(1).concat([home]);
        const run = (list: { x: number; z: number }[]): RoutePoint[] => list.map((p) => ({ x: p.x, z: p.z, stop: false }));
        v.sendOnErrand(run(there), run(back), from.clone().setY(from.y + 1.2), 'cower', 0, () => {}, { pace: wc.pace, hold: wc.hide });
        return;
      }
    }
    this.hideHere(v, from);
  }

  /** Agacha-se ali mesmo, de mãos sobre a cabeça, pelo mesmo tempo de quem fugiu (uma tarefa sem ida). */
  private hideHere(v: Villager, from: THREE.Vector3): void {
    const here: RoutePoint[] = [{ x: v.position.x, z: v.position.z, stop: false }];
    v.sendOnErrand(here, here, from.clone().setY(from.y + 1.2), 'cower', 0, () => {}, { hold: witnessConfig.hide });
  }
  // --- fim das testemunhas ---

  /**
   * A Nagi cumprimentou `v` (Interagir): ela se curva e fala; ele responde com um gesto. Quem tem o
   * que dar (VILLAGER_GIFTS) às vezes se curva oferecendo e dá: de tempos em tempos, e o que cura mais
   * cedo se ela estiver ferida. `has` diz se ela já leva um item (quem dá a cabaça não dá outra).
   */
  greet(v: Villager, hurt = false, has: (item: string) => boolean = () => false): VillageCue[] {
    const cues: VillageCue[] = [{ kind: 'nagiBow' }, { kind: 'line', text: this.pick(`greet:${v.job}`, GREET_LINES[v.job]) }];
    if (!this.ready(`greet:${v.index}`, cfg.greetWait)) return cues;
    const offer = VILLAGER_GIFTS[v.job];
    const gift = offer?.unlessHas?.some(has) ? undefined : offer;
    const wait = hurt && gift && HEALING_GIFTS.includes(gift.item) ? cfg.giftWaitHurt : cfg.giftWait;
    if (gift && this.clock - (this.gifts.get(v.index) ?? -Infinity) >= wait) {
      this.gifts.set(v.index, this.clock);
      this.after(cfg.replyDelay, () => v.play('bowDeep'));
      this.after(cfg.replyDelay + cfg.giftAt, () => {
        this.cues.push({ kind: 'gift', item: gift.item, count: gift.count, at: v.position.clone() });
        this.lastGift = { v, item: gift.item, at: this.clock };
      });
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
      if (!this.busy(v) && d < pointerD) [pointer, pointerD] = [v, d];
    }
    const p = pointer as Villager | null;
    if (p) this.after(0.6, () => !this.busy(p) && p.play('point', at));
    if (this.pending.has(l)) return;
    this.pending.add(l);
    this.after(this.span(cfg.relight), () => this.sendToRelight(l));
  }

  /** Ele aceita `item` da Nagi? */
  wants(v: Villager, item: string): boolean {
    return VILLAGER_WANTS[v.job]?.includes(item) ?? false;
  }

  /**
   * A Nagi deu `item` a `v` (o item já saiu do inventário): ele recebe com as duas mãos e se curva
   * fundo; o presente dele vem mais cedo da próxima vez. Devolve a fala dela.
   */
  receive(v: Villager, item: string): VillageCue[] {
    v.play('accept');
    const last = this.gifts.get(v.index);
    if (last !== undefined) this.gifts.set(v.index, last - cfg.giftWait * (1 - cfg.thankfulWait));
    else this.gifts.set(v.index, this.clock - cfg.giftWait * (1 - cfg.thankfulWait));
    return [{ kind: 'line', text: this.pick(`give:${item}`, GIVE_LINES[item] ?? ['Para você.']) }];
  }

  /**
   * Ela largou um item em `at`: o aldeão livre mais perto (a até `fetchReach`) vai até ele, pega
   * (`take` tira do chão e diz quantos pegou: a pilha pode ter crescido com outro largado em cima,
   * ou ter sumido, 0, se ela já pegou de volta) e leva até onde ela estiver. Perto dela, entrega; se
   * ela já foi, deixa no chão ali mesmo. Devolve se alguém foi.
   */
  itemDropped(item: string, count: number, at: THREE.Vector3, take: () => number, tries = cfg.fetchTries): boolean {
    // Quem está perto pode estar ocupado agora (recebendo, aplaudindo): tenta de novo daqui a pouco
    const later = (): void => {
      if (tries > 1) this.after(cfg.fetchRetry, () => void this.itemDropped(item, count, at, take, tries - 1));
    };
    let best: Villager | null = null;
    let bestD = cfg.fetchReach;
    for (const v of this.village.villagers) {
      if (!v.object.visible || this.busy(v) || v.job === 'sit' || v.job === 'carry') continue;
      const d = Math.hypot(v.position.x - at.x, v.position.z - at.z);
      if (d < bestD) [best, bestD] = [v, d];
    }
    const v = best as Villager | null;
    if (!v) {
      if (this.village.villagers.some((x) => x.object.visible && Math.hypot(x.position.x - at.x, x.position.z - at.z) < cfg.fetchReach)) later();
      return false;
    }
    const home = { x: v.position.x, z: v.position.z };
    // Do lado de quem vem; se não houver caminho até ali, tenta pelos outros lados do item
    let stand = this.standNear(v.position, at, 0.6);
    let there = this.route(home, stand);
    for (let k = 0; k < 8 && !there; k++) {
      const a = (k / 8) * Math.PI * 2;
      stand = { x: at.x + Math.sin(a) * 0.7, z: at.z + Math.cos(a) * 0.7 };
      there = this.route(home, stand);
    }
    if (!there) return false;
    const fetch = { v, item, count, home, got: false };
    v.sendOnErrand(there, [{ ...stand, stop: false }], at.clone(), 'stoop', STOOP_AT, () => {
      fetch.count = take();
      fetch.got = fetch.count > 0;
    });
    // Quando terminar de pegar, leva até ela (onde ela estiver nessa hora)
    this.fetching.push(fetch);
    return true;
  }

  /** A Nagi acendeu uma lanterna: quem está perto acena aprovando. */
  kindledByNagi(l: Lantern, feet: THREE.Vector3): void {
    const head = feet.clone().setY(feet.y + 1.4);
    for (const v of this.village.villagers) {
      if (!v.object.visible || this.busy(v)) continue;
      if (Math.hypot(v.position.x - l.x, v.position.z - l.z) > cfg.approveReach || !this.sees(v, feet)) continue;
      this.after(0.5 + 0.8 * this.random(), () => !this.busy(v) && v.play('nod', head));
    }
  }

  /** O sino do templo tocou em `at`: quem está livre para, vira para lá e se curva, cada um num instante. */
  bell(at: THREE.Vector3): void {
    for (const v of this.village.villagers) {
      if (!v.object.visible || v.state === 'errand' || this.busy(v)) continue;
      if (Math.hypot(v.position.x - at.x, v.position.z - at.z) > cfg.bellReach) continue;
      this.after(0.3 + 1.6 * this.random(), () => !this.busy(v) && v.play('bowDeep', at));
    }
  }

  /** A vida dela acabou ali: quem está perto leva a mão à boca (a tela escurece logo depois). */
  nagiDown(feet: THREE.Vector3): void {
    this.gaspAround(feet, true);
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
    this.nagiAt.copy(s.nagi.feet);
    // Quem terminou de pegar o item do chão leva até ela
    for (let i = this.fetching.length - 1; i >= 0; i--) {
      const f = this.fetching[i];
      if (f.v.occupied) continue;
      this.fetching.splice(i, 1);
      if (f.got) this.bringBack(f.v, f.item, f.count, f.home);
    }
    for (const e of s.nagi.events ?? []) this.nagiDid(e, s);
    this.lanternHints(s);
    for (const v of villagers) {
      if (!v.object.visible) continue;
      this.reactToNagi(v, s);
      if (s.mogu?.visible) this.reactToMogu(v, s.mogu);
    }
    this.villageLife(villagers);
    this.wildlife(villagers, s);
    return this.cues.splice(0);
  }

  // ---------- reações ----------

  /** Um acontecimento dela: o golpe (quem vê fica olhando, alguns aplaudem o final), o golpe sofrido, comer. */
  private nagiDid(e: VillageEvent, s: VillageSense): void {
    const feet = s.nagi.feet;
    const head = feet.clone().setY(feet.y + 1.4);
    if (e.kind === 'hurt') return this.gaspAround(feet, false);
    if (e.kind === 'eat') {
      // Quem deu o onigiri e a vê comendo acena contente
      const g = this.lastGift;
      if (!g || g.item !== e.item || this.clock - g.at > cfg.thanksWithin || this.busy(g.v)) return;
      if (Math.hypot(g.v.position.x - feet.x, g.v.position.z - feet.z) > cfg.thanksReach) return;
      this.lastGift = null;
      this.after(0.8, () => !this.busy(g.v) && g.v.play('wave', head));
      return;
    }
    for (const v of this.village.villagers) {
      if (!v.object.visible || this.busy(v)) continue;
      const d = Math.hypot(v.position.x - feet.x, v.position.z - feet.z);
      // O giro e o mergulho assustam de mais longe
      if (e.around && d < cfg.bigScare) {
        if (this.ready(`scare:${v.index}`, cfg.scareWait)) v.play('startle', null, feet);
        continue;
      }
      if (d < cfg.watchFrom || d > cfg.watchTo || !this.sees(v, feet)) continue;
      v.watch(head, 3);
      if (e.finisher && this.random() < cfg.clapChance && this.ready(`clap:${v.index}`, cfg.clapWait)) {
        this.after(0.35 + 0.4 * this.random(), () => !this.busy(v) && v.play('clap', head));
      }
    }
  }

  /** Ela de frente para ele (dentro do que ele enxerga). */
  private sees(v: Villager, at: { x: number; z: number }): boolean {
    const bearing = Math.atan2(at.x - v.position.x, at.z - v.position.z);
    return Math.abs(Math.atan2(Math.sin(bearing - v.facing), Math.cos(bearing - v.facing))) < 1.9;
  }

  /** Golpe sofrido ou queda: quem está perto leva a mão à boca e fica olhando, cada um num instante. */
  private gaspAround(feet: THREE.Vector3, always: boolean): void {
    const head = feet.clone().setY(feet.y + 1.2);
    for (const v of this.village.villagers) {
      if (!v.object.visible || v.state === 'errand') continue;
      if (Math.hypot(v.position.x - feet.x, v.position.z - feet.z) > cfg.gaspReach) continue;
      if (!always && (this.busy(v) || !this.ready(`gasp:${v.index}`, cfg.gaspWait))) continue;
      v.watch(head, 4);
      const delay = always ? 0.1 * this.random() : 0.15 + 0.35 * this.random();
      if (always) v.play('gasp', head);
      else this.after(delay, () => !this.busy(v) && v.play('gasp', head));
    }
  }

  private reactToNagi(v: Villager, s: VillageSense): void {
    if (this.busy(v)) return;
    const d = Math.hypot(v.position.x - s.nagi.feet.x, v.position.z - s.nagi.feet.z);
    const head = s.nagi.feet.clone().setY(s.nagi.feet.y + 1.4);
    // Num telhado: olha para cima e abana "desce daí"
    if ((s.nagi.aloft ?? 0) > cfg.roof && d < cfg.roofReach && this.sees(v, s.nagi.feet) && this.ready(`roof:${v.index}`, cfg.roofWait)) {
      v.play('callDown', head);
      return;
    }
    // Na beira da água funda: "não, não"
    if (s.nagi.wary && d < cfg.warnReach && this.sees(v, s.nagi.feet) && this.ready(`warn:${v.index}`, cfg.warnWait)) {
      v.play('warn', head);
      return;
    }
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
    if (this.busy(v)) return;
    const d = Math.hypot(v.position.x - mogu.feet.x, v.position.z - mogu.feet.z);
    const at = mogu.feet.clone();
    // Ele fazendo graça (boiando de costas, esguichando, sentado...): quem vê ri de mão na boca
    if (mogu.act && FUNNY_ACTS.has(mogu.act) && d < cfg.funnyReach && this.sees(v, mogu.feet) && this.ready(`funny:${v.index}`, cfg.funnyWait)) {
      v.watch(at, 4);
      this.after(0.4 + 0.6 * this.random(), () => !this.busy(v) && v.play('chuckle', at));
      return;
    }
    // A aldeã do poço: ele passa de prato cheio, ela acena
    if (v.job === 'draw-water' && !mogu.swimming && mogu.dish > 0.9 && d < cfg.wellWave && this.ready(`wellWave:${v.index}`, 60)) {
      v.play('wave', at);
      return;
    }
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
      // Quem desconfia vai se acostumando: recua cada vez menos, depois acena, depois se curva
      const met = (this.trust.get(v.index) ?? 0) + 1;
      this.trust.set(v.index, met);
      if (met >= cfg.trustBow) {
        v.play('bowDeep', at);
        if (!mogu.swimming) this.after(0.8, () => this.cues.push({ kind: 'moguBow', at: v.position.clone() }));
      } else if (met >= cfg.trustNod) {
        v.play('nod', at);
      } else {
        v.play('startle', at, mogu.feet, 1 - (met - 1) / cfg.trustNod);
        v.watch(at, 5);
        if (this.random() < 0.35) this.after(0.9, () => this.line('moguWary', MOGU_WARY_LINES));
      }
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
        continue;
      }
      // As outras pausas: alongar as costas, olhar o céu, beber do cantil, bocejar (nunca a mesma em seguida)
      const resting = (a.state === 'rest' && !a.info.walks) || (a.state === 'pause' && a.job === 'stroll');
      if (resting && this.ready(`break:${a.index}`, this.span(cfg.breakWait))) {
        const last = this.lastBreak.get(a.index);
        const pool = BREAK_GESTURES.filter((g) => g !== last && g !== 'wipe' && (a.job !== 'sit' || g === 'lookSky' || g === 'yawn'));
        const g = pool[Math.floor(this.random() * pool.length)];
        this.lastBreak.set(a.index, g);
        a.play(g);
        continue;
      }
      // Quem carrega o fardo ajeita o ombro de vez em quando
      if (a.state === 'walk' && a.carrying && this.ready(`hitch:${a.index}`, this.span(cfg.hitchWait))) a.play('hitch');
    }
  }

  /** Os bichos: quem cuida do varal espanta os corvos pousados perto; um cervo perto, olham e um aponta. */
  private wildlife(villagers: readonly Villager[], s: VillageSense): void {
    for (const v of villagers) {
      if (!v.object.visible || this.busy(v)) continue;
      if (v.job === 'tend-rack') {
        const crow = s.crows?.find((c) => Math.hypot(c.x - v.position.x, c.z - v.position.z) < cfg.crowReach);
        if (crow && this.ready(`shoo:${v.index}`, cfg.shooWait)) {
          const at = crow.clone();
          v.play('shoo', at);
          this.after(SHOO_AT, () => this.cues.push({ kind: 'shoo', at }));
          continue;
        }
      }
      const deer = s.deer?.find((d) => Math.hypot(d.x - v.position.x, d.z - v.position.z) < cfg.deerReach);
      if (deer && this.ready(`deer:${v.index}`, cfg.deerWait)) {
        const at = deer.clone().setY(deer.y + 1);
        v.watch(at, 5);
        if (this.ready('deerPoint', cfg.deerWait)) v.play('point', at);
      }
    }
  }

  /** Lanterna apagada perto de alguém livre e dela: ele aponta para a lanterna (ela pode acender). */
  private lanternHints(s: VillageSense): void {
    const feet = s.nagi.feet;
    for (const l of s.lanterns) {
      if (l.lit || this.pending.has(l) || Math.hypot(l.x - feet.x, l.z - feet.z) > cfg.lanternNear) continue;
      for (const v of this.village.villagers) {
        if (!v.object.visible || this.busy(v) || Math.hypot(v.position.x - l.x, v.position.z - l.z) > cfg.lanternHint || !this.sees(v, feet)) continue;
        if (!this.ready(`lanternHint:${l.x.toFixed(1)},${l.z.toFixed(1)}`, 120) || !this.ready('lanternHint', cfg.lanternHintWait)) return;
        const at = new THREE.Vector3(l.x, l.y, l.z);
        v.play('point', at);
        return;
      }
    }
  }

  /** Leva o item até ela; perto, entrega e volta ao posto; se ela foi embora, deixa no chão. */
  private bringBack(v: Villager, item: string, count: number, home: { x: number; z: number }): void {
    const from = { x: v.position.x, z: v.position.z };
    const her = this.nagiAt.clone();
    const stand = this.standNear(v.position, her, 1.1);
    const there = this.route(from, stand);
    const back = there ? this.route(stand, home) : null;
    if (!there || !back || Math.hypot(her.x - from.x, her.z - from.z) > 30) {
      this.cues.push({ kind: 'redrop', item, count, at: v.position.clone() });
      return;
    }
    v.sendOnErrand(there, back, her.clone().setY(her.y + 1.2), 'hand', HAND_AT, () => {
      if (Math.hypot(this.nagiAt.x - v.position.x, this.nagiAt.z - v.position.z) <= cfg.returnReach) {
        this.cues.push({ kind: 'returned', item, count, at: v.position.clone() });
      } else this.cues.push({ kind: 'redrop', item, count, at: v.position.clone() });
    });
  }

  /** Um ponto a `gap` m de `target`, do lado de quem vem de `from`. */
  private standNear(from: { x: number; z: number }, target: { x: number; z: number }, gap: number): { x: number; z: number } {
    const dx = from.x - target.x;
    const dz = from.z - target.z;
    const len = Math.hypot(dx, dz) || 1;
    return { x: target.x + (dx / len) * gap, z: target.z + (dz / len) * gap };
  }

  /**
   * O caminho de `a` até `b` pelos pontos livres (como o de reacender a lanterna): as pontas vão em
   * linha reta até o ponto livre mais próximo. Null se não há caminho.
   */
  private route(a: { x: number; z: number }, b: { x: number; z: number }): RoutePoint[] | null {
    // Pertinho: vai direto (pelo caminho dos pontos livres, ele daria a volta no quintal inteiro)
    if (Math.hypot(b.x - a.x, b.z - a.z) < cfg.directWalk) return [{ x: b.x, z: b.z, stop: false }];
    const ground = this.village.ground;
    const s = ground.nearestClear(a.x, a.z, 4);
    const e = ground.nearestClear(b.x, b.z, 5);
    const middle = s && e ? ground.path(s, e) : null;
    if (!s || !e || !middle) return null;
    return [s, ...middle, b].map((p) => ({ x: p.x, z: p.z, stop: false }));
  }

  /** Manda o aldeão livre mais perto reacender a lanterna (se ninguém o fez antes). */
  private sendToRelight(l: Lantern): void {
    // Acesa de novo, ou cortada (o barril caiu: não há o que reacender)
    if (l.lit || l.cut) return void this.pending.delete(l);
    const ground = this.village.ground;
    let best: Villager | null = null;
    let bestD = cfg.relightReach;
    for (const v of this.village.villagers) {
      if (this.busy(v) || v.job === 'sit') continue;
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

  /**
   * Ocupado para uma reação: num gesto ou numa tarefa. As pausas do trabalho (alongar, beber...) e o
   * ajeitar do fardo não contam: qualquer coisa que aconteça passa na frente delas.
   */
  private busy(v: Villager): boolean {
    return v.occupied && !(v.doing && LIGHT_GESTURES.has(v.doing));
  }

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
