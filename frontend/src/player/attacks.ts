import type { NagiClipName } from './nagi-clips';

/** Os golpes da Nagi. Um botão só: o contexto (parada, correndo, agachada, no ar...) escolhe qual. */
export type AttackId = 'slash1' | 'slash2' | 'slash3';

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
  /** A esfera do acerto: quanto à frente do corpo (m), o raio e a altura acima do centro do corpo. */
  reach: number;
  radius: number;
  height: number;
  /** O empurrão no que for empurrável (m/s) e quanto dele vai para cima (fração). */
  knockback: number;
  lift: number;
  /** O último golpe do combo: som mais longo, pausa e tranco maiores no acerto. */
  finisher?: boolean;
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
    knockback: 6.5,
    lift: 0.45,
    finisher: true,
  },
};

export const attackConfig = {
  /** Depois do último acerto, mais isto (fração), pular solta o golpe. */
  jumpCancelAfter: 0.08,
  /** A partir daqui (fração), mexer o direcional solta o golpe (sem emenda guardada). */
  moveCancelAt: 0.8,
  /** No começo do golpe (fração) ainda dá para mirar com o direcional. */
  aimUntil: 0.3,
};
