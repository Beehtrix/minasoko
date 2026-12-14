import type { NagiClipName } from './nagi-clips';

/** Os golpes da Nagi. Um botão só: o contexto (parada, correndo, agachada, no ar...) escolhe qual. */
export type AttackId = 'slash1' | 'slash2' | 'slash3' | 'dash' | 'spin' | 'rising' | 'sweep' | 'sweep2' | 'air1' | 'air2' | 'plunge' | 'riposte';

export interface AttackDef {
  /** O clipe do golpe (duração 1: o tempo é o progresso do golpe). */
  clip: NagiClipName;
  /** Quanto dura (s). */
  time: number;
  /** O passo no combo (0, 1, 2): o som do golpe varia por ele. */
  step: number;
  /** Instantes (fração do golpe) em que a lâmina acerta. */
  hits: number[];
  /** A partir daqui (fração) o aperto guardado emenda no próximo. */
  chainAt: number;
  /** O golpe que emenda, se houver. */
  next?: AttackId;
  /** O passo à frente: m/s no pico, e entre que frações ele acontece (sobe e desce como um arco). */
  lunge: number;
  lungeAt: [number, number];
  /**
   * 'carry': o golpe sai na velocidade do passo (`lunge`) e freia até parar em `lungeAt[1]` (o corte
   * correndo aproveita o embalo). Sem isto, o passo sobe e desce como um arco.
   */
  lungeShape?: 'arc' | 'carry';
  /** O acerto é em volta dela (o giro): a esfera fica no centro do corpo e empurra para fora. */
  around?: boolean;
  /** Golpe agachada: ela não levanta (a cápsula continua baixa). */
  crouched?: boolean;
  /** Golpe no ar: segura a queda enquanto dura e não termina por estar no ar. */
  air?: boolean;
  /** O mergulho: sobe um instante, desce rápido e acerta em volta ao tocar o chão. */
  plunge?: boolean;
  /** A esfera do acerto: quanto à frente do corpo (m), o raio e a altura acima do centro do corpo. */
  reach: number;
  radius: number;
  height: number;
  /** Pontos de dano em quem leva o golpe (cada instante de acerto conta: o giro tira duas vezes). */
  damage: number;
  /** O empurrão no que for empurrável (m/s) e quanto dele vai para cima (fração). */
  knockback: number;
  lift: number;
  /** O último golpe do combo: som mais longo, pausa e tranco maiores no acerto. */
  finisher?: boolean;
  /**
   * Puxa até o alvo (o contra-golpe): o passo vai até a trava de mira, ou o alvo mais perto à frente,
   * a até isto (m) de distância; o pico do passo sai da distância. Sem alvo, o passo é o `lunge`.
   */
  pull?: number;
}

/** A tabela dos golpes (o painel de debug e os testes leem daqui). */
export const ATTACKS: Record<AttackId, AttackDef> = {
  // 1: corte horizontal da direita para a esquerda
  slash1: {
    clip: 'attack1',
    time: 0.36,
    step: 0,
    hits: [0.4],
    chainAt: 0.55,
    next: 'slash2',
    lunge: 1.6,
    lungeAt: [0.1, 0.6],
    reach: 1,
    radius: 0.8,
    height: 0.1,
    damage: 1,
    knockback: 4.5,
    lift: 0.35,
  },
  // 2: volta de revés, da esquerda para a direita
  slash2: {
    clip: 'attack2',
    time: 0.36,
    step: 1,
    hits: [0.4],
    chainAt: 0.55,
    next: 'slash3',
    lunge: 1.8,
    lungeAt: [0.1, 0.6],
    reach: 1,
    radius: 0.8,
    height: 0.1,
    damage: 1,
    knockback: 4.5,
    lift: 0.35,
  },
  // 3: kesa-giri, de cima do ombro direito até o quadril esquerdo, com o passo mais longo
  slash3: {
    clip: 'attack3',
    time: 0.5,
    step: 2,
    hits: [0.42],
    chainAt: 1,
    lunge: 3.4,
    lungeAt: [0.18, 0.62],
    reach: 1.15,
    radius: 0.9,
    height: 0.05,
    damage: 2,
    knockback: 6.5,
    lift: 0.45,
    finisher: true,
  },
  // Correndo: corte em avanço longo que aproveita o embalo e freia no fim
  dash: {
    clip: 'attackDash',
    time: 0.5,
    step: 0,
    hits: [0.32],
    chainAt: 0.6,
    next: 'slash2',
    lunge: 8,
    lungeAt: [0, 0.75],
    lungeShape: 'carry',
    reach: 1.2,
    radius: 0.9,
    height: 0.1,
    damage: 2,
    knockback: 6,
    lift: 0.3,
  },
  // 1, 2, pausa e atacar: giro com a lâmina na horizontal, acerta em volta duas vezes
  spin: {
    clip: 'attackSpin',
    time: 0.7,
    step: 2,
    hits: [0.4, 0.66],
    chainAt: 1,
    lunge: 0.8,
    lungeAt: [0.1, 0.8],
    reach: 0,
    radius: 1.75,
    height: 0.1,
    damage: 1,
    knockback: 5,
    lift: 0.4,
    around: true,
    finisher: true,
  },
  // Saindo do rolamento: corte de baixo para cima, levantando
  rising: {
    clip: 'attackRise',
    time: 0.5,
    step: 1,
    hits: [0.45],
    chainAt: 0.62,
    next: 'slash2',
    lunge: 2.2,
    lungeAt: [0, 0.5],
    reach: 1,
    radius: 0.85,
    height: 0.2,
    damage: 1,
    knockback: 4,
    lift: 1.1,
  },
  // Agachada: rasteira baixa, sem levantar
  sweep: {
    clip: 'attackSweep',
    time: 0.44,
    step: 0,
    hits: [0.45],
    chainAt: 0.7,
    next: 'sweep2',
    lunge: 1,
    lungeAt: [0.15, 0.6],
    reach: 1,
    radius: 0.75,
    height: -0.35,
    damage: 1,
    knockback: 4,
    lift: 0.6,
    crouched: true,
  },
  // No ar: corte horizontal, a queda segurada um instante
  air1: {
    clip: 'attackAir1',
    time: 0.34,
    step: 0,
    hits: [0.4],
    chainAt: 0.55,
    next: 'air2',
    lunge: 2,
    lungeAt: [0.05, 0.6],
    reach: 1,
    radius: 0.85,
    height: 0,
    damage: 1,
    knockback: 4.5,
    lift: 0.3,
    air: true,
  },
  // No ar, o segundo: revés com o corpo girando junto
  air2: {
    clip: 'attackAir2',
    time: 0.38,
    step: 1,
    hits: [0.42],
    chainAt: 1,
    lunge: 2,
    lungeAt: [0.05, 0.6],
    reach: 1,
    radius: 0.9,
    height: 0,
    damage: 1,
    knockback: 5,
    lift: 0.35,
    air: true,
  },
  // Mergulho (agachar no ar): a lâmina para baixo; ao tocar o chão, acerta em volta
  plunge: {
    clip: 'attackPlunge',
    time: 0.5, // o impacto e o levantar, depois de tocar o chão
    step: 2,
    hits: [],
    chainAt: 1,
    lunge: 0,
    lungeAt: [0, 1],
    reach: 0,
    radius: 2.2,
    height: -0.5,
    damage: 2,
    knockback: 6,
    lift: 0.6,
    around: true,
    plunge: true,
    finisher: true,
  },
  // A segunda rasteira volta de revés, da esquerda para a direita, e emenda na primeira de novo
  sweep2: {
    clip: 'attackSweep2',
    time: 0.44,
    step: 1,
    hits: [0.45],
    chainAt: 0.7,
    next: 'sweep',
    lunge: 1,
    lungeAt: [0.15, 0.6],
    reach: 1,
    radius: 0.75,
    height: -0.35,
    damage: 1,
    knockback: 4,
    lift: 0.6,
    crouched: true,
  },
  // O contra-golpe (depois de aparar ou da esquiva perfeita): passo largo até o alvo e estocada de
  // baixo para cima. Rápido e pesado; sai do movimento, da guarda e do fim do rolamento
  riposte: {
    clip: 'attackRiposte',
    time: 0.45,
    step: 2,
    hits: [0.42],
    chainAt: 1,
    lunge: 6,
    lungeAt: [0, 0.42],
    reach: 1.1,
    radius: 0.9,
    height: 0.15,
    damage: 3,
    knockback: 7,
    lift: 0.8,
    finisher: true,
    pull: 3.5,
  },
};

export const attackConfig = {
  /** Depois do último acerto, mais isto (fração), pular solta o golpe. */
  jumpCancelAfter: 0.08,
  /** A partir daqui (fração), mexer o direcional solta o golpe (sem emenda guardada). */
  moveCancelAt: 0.8,
  /** No começo do golpe (fração) ainda dá para mirar com o direcional. */
  aimUntil: 0.3,
  /** Depois do 2º golpe terminar, por quanto tempo (s) atacar dá o giro em vez de recomeçar. */
  pauseWindow: 0.6,
  /** Correndo acima disto (m/s), atacar dá o corte em avanço. */
  dashFrom: 5.5,
  /** Do rolamento a partir desta fração sai o corte subindo (o aperto antes fica guardado). */
  rollAttackAt: 0.84,
  /** No ar: golpes por pulo, depois de quanto tempo no ar (s) já valem, e a gravidade durante eles. */
  airAttacks: 2,
  airAfter: 0.1,
  airGravity: 0.15,
  /** Mergulho: quanto tempo (s) suspensa erguendo a lâmina, e a velocidade (m/s) da descida. */
  plungeWindup: 0.22,
  plungeSpeed: 20,
};
