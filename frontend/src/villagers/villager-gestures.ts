import type { Figure } from '../characters/figure';
import { lean } from './villager-acts';

/**
 * Os gestos dos aldeões, por cima da pose de andar ou do trabalho (que larga o serviço enquanto
 * dura). Eles não falam: é com isto que respondem à Nagi, ao Mogu e uns aos outros.
 *   bowDeep  reverência funda (ao Mogu, ou de volta à Nagi)
 *   nod      aceno de cabeça, de quem está ocupado ou só passa
 *   wave     mão erguida, abanando
 *   point    braço esticado para o alvo (uma lanterna que apagou)
 *   startle  susto: um passo atrás, braços meio erguidos
 *   cower    encolhido, mãos sobre a cabeça (um golpe por perto)
 *   chat     conversa: a mão direita acompanha a fala, um aceno de vez em quando
 *   wipe     enxuga a testa com o dorso da mão
 *   pour     ergue o balde com as duas mãos e verte para a frente
 *   kindle   inclina-se e acende a lanterna à frente
 *   clap     aplaude (o golpe final da Nagi)
 *   gasp     mão na boca, aflito (ela levou um golpe ou caiu)
 *   callDown olha para cima e abana "desce daí" (ela num telhado)
 *   warn     "não, não" com as duas mãos (ela na beira da água funda)
 *   stretchBack  as mãos na lombar, o corpo para trás (pausa do trabalho)
 *   lookSky  olha o céu, a mão em pala
 *   drink    bebe do cantil (a mão à boca, a cabeça para trás)
 *   yawn     boceja, braços para cima
 *   shoo     espanta os corvos: os dois braços abanando para a frente
 *   hitch    ajeita o fardo no ombro (um tranco dos ombros)
 *   chuckle  ri de mão na boca, os ombros sacudindo (o Mogu fazendo graça)
 *   accept   recebe com as duas mãos e se curva fundo (a Nagi deu algo)
 *   stoop    abaixa e pega algo do chão
 *   hand     estende as duas mãos devolvendo algo
 */
export type VillagerGesture =
  | 'bowDeep'
  | 'nod'
  | 'wave'
  | 'point'
  | 'startle'
  | 'cower'
  | 'chat'
  | 'wipe'
  | 'pour'
  | 'kindle'
  | 'clap'
  | 'gasp'
  | 'callDown'
  | 'warn'
  | 'stretchBack'
  | 'lookSky'
  | 'drink'
  | 'yawn'
  | 'shoo'
  | 'hitch'
  | 'chuckle'
  | 'accept'
  | 'stoop'
  | 'hand';

/** Duração (s) de cada gesto. */
export const VILLAGER_GESTURE_TIME: Record<VillagerGesture, number> = {
  bowDeep: 2.2,
  nod: 1.2,
  wave: 2,
  point: 2.6,
  startle: 1.3,
  cower: 2,
  chat: 6,
  wipe: 2.2,
  pour: 2.6,
  kindle: 1.8,
  clap: 2.2,
  gasp: 2.4,
  callDown: 2.6,
  warn: 2.4,
  stretchBack: 2.6,
  lookSky: 3,
  drink: 2.6,
  yawn: 2.4,
  shoo: 2.2,
  hitch: 1.2,
  chuckle: 2.4,
  accept: 2.8,
  stoop: 1.6,
  hand: 2.2,
};

/** Instante (s) em que ele pega o item do chão, e em que o entrega. */
export const STOOP_AT = 0.75;
export const HAND_AT = 0.9;

/** As pausas do trabalho (quem trabalha parado as sorteia no descanso). */
export const BREAK_GESTURES: readonly VillagerGesture[] = ['wipe', 'stretchBack', 'lookSky', 'drink', 'yawn'];

/** Instante (s) em que o abano espanta os corvos. */
export const SHOO_AT = 0.7;

/** Gestos em que ele vira o corpo para quem (ou o quê) o gesto se dirige. */
export const FACING_GESTURES: ReadonlySet<VillagerGesture> = new Set<VillagerGesture>(['bowDeep', 'wave', 'point', 'chat', 'pour', 'kindle', 'clap', 'gasp', 'callDown', 'warn', 'shoo', 'chuckle', 'accept', 'stoop', 'hand']);

/** Instante (s) em que a água sai do balde, e em que a lanterna pega fogo. */
export const POUR_AT = 1.3;
export const KINDLE_AT = 1.1;

/** O que o gesto muda na pose comum (o resto ele aplica direto nos ossos). */
export interface GestureEffect {
  /** 0 a 1: reverência. */
  bow: number;
  /** Cabeça para baixo e tombada (graus, somados). */
  headPitch: number;
  headRoll: number;
  /** 0 a 1: quanto a cabeça vira para o alvo do gesto. */
  toTarget: number;
  /** Quanto ele recua (m), para longe de quem o assustou. */
  back: number;
}

function smooth(x: number): number {
  const t = Math.min(1, Math.max(0, x));
  return t * t * (3 - 2 * t);
}

/** Sobe em `rise` segundos, fica, e desce nos últimos `fall` segundos de `total`. */
function envelope(t: number, total: number, rise: number, fall: number): number {
  return smooth(t / rise) * smooth((total - t) / fall);
}

/** Aplica o gesto `g` no instante `t` (s) por cima da pose já montada, e devolve o resto. */
export function poseGesture(g: VillagerGesture, t: number, figure: Figure, out: GestureEffect): GestureEffect {
  Object.assign(out, { bow: 0, headPitch: 0, headRoll: 0, toTarget: 0, back: 0 });
  const total = VILLAGER_GESTURE_TIME[g];
  if (t < 0 || t >= total) return out;
  const b = figure.bones;
  switch (g) {
    case 'bowDeep': {
      out.bow = 0.9 * envelope(t, total, 0.6, 0.7);
      out.toTarget = envelope(t, total, 0.2, 0.3);
      break;
    }
    case 'nod': {
      out.bow = 0.3 * envelope(t, total, 0.35, 0.45);
      out.toTarget = 1;
      break;
    }
    case 'wave': {
      const w = envelope(t, total, 0.3, 0.4);
      lean(b.upperArm_R, w, -150, 0, 12);
      lean(b.forearm_R, w, -25 + 22 * Math.sin(t * 9));
      out.headRoll = -6 * w;
      out.toTarget = w;
      break;
    }
    case 'point': {
      const w = envelope(t, total, 0.35, 0.5);
      lean(b.upperArm_R, w, -84, 0, -6);
      lean(b.forearm_R, w, -8);
      lean(b.spine, w, -3);
      out.toTarget = w;
      break;
    }
    case 'startle': {
      const w = envelope(t, total, 0.12, 0.6);
      lean(b.upperArm_L, w, -48, 0, -18);
      lean(b.forearm_L, w, -70);
      lean(b.upperArm_R, w, -48, 0, 18);
      lean(b.forearm_R, w, -70);
      lean(b.spine, w, -9);
      out.headPitch = -6 * w;
      out.back = 0.45 * smooth(t / 0.35);
      out.toTarget = w;
      break;
    }
    case 'cower': {
      // As mãos na cabeça (pulsos acima das orelhas, dedos no cocuruto) e os cotovelos à frente do rosto
      const w = envelope(t, total, 0.15, 0.6);
      lean(b.upperArm_L, w, -115, 10, 24);
      lean(b.forearm_L, w, -114);
      lean(b.hand_L, w, 20, 0, -10);
      lean(b.upperArm_R, w, -115, -10, -24);
      lean(b.forearm_R, w, -114);
      lean(b.hand_R, w, 20, 0, 10);
      out.bow = 0.34 * w;
      out.headPitch = 18 * w;
      out.back = 0.25 * smooth(t / 0.3);
      break;
    }
    case 'chat': {
      const w = envelope(t, total, 0.5, 0.6);
      const talk = Math.sin(t * 2.3) * Math.sin(t * 0.7 + 1);
      lean(b.upperArm_R, w, -34 - 10 * talk, 0, 8);
      lean(b.forearm_R, w, -70 - 18 * talk);
      out.bow = 0.12 * Math.max(0, Math.sin(t * 1.4)) * w;
      out.headRoll = 5 * Math.sin(t * 0.9) * w;
      out.toTarget = w;
      break;
    }
    case 'wipe': {
      const w = envelope(t, total, 0.4, 0.6);
      const rub = Math.sin(t * 7) * smooth((t - 0.5) / 0.2) * smooth((1.6 - t) / 0.2);
      lean(b.upperArm_R, w, -128, 0, 24 + 8 * rub);
      lean(b.forearm_R, w, -120);
      out.headPitch = -10 * w;
      break;
    }
    case 'pour': {
      const w = envelope(t, total, 0.5, 0.6);
      const tip = smooth((t - POUR_AT + 0.3) / 0.3) * smooth((POUR_AT + 0.7 - t) / 0.3);
      lean(b.upperArm_L, w, -70 - 20 * tip, 0, -10);
      lean(b.forearm_L, w, -40);
      lean(b.upperArm_R, w, -70 - 20 * tip, 0, 10);
      lean(b.forearm_R, w, -40);
      out.bow = (0.15 + 0.2 * tip) * w;
      out.toTarget = w;
      break;
    }
    case 'clap': {
      // As mãos à frente do peito, batendo
      const w = envelope(t, total, 0.3, 0.5);
      const beat = Math.abs(Math.sin(t * Math.PI * 3.2)) * smooth((t - 0.3) / 0.15) * smooth((total - 0.4 - t) / 0.2);
      lean(b.upperArm_L, w, -52, 0, -8 + 14 * beat);
      lean(b.forearm_L, w, -88);
      lean(b.upperArm_R, w, -52, 0, 8 - 14 * beat);
      lean(b.forearm_R, w, -88);
      out.headPitch = -4 * w;
      out.toTarget = w;
      break;
    }
    case 'gasp': {
      // A mão na boca, um meio passo para trás, e fica olhando
      const w = envelope(t, total, 0.18, 0.7);
      lean(b.upperArm_R, w, -40, 0, 22);
      lean(b.forearm_R, w, -138);
      lean(b.upperArm_L, w, -14, 0, 10);
      lean(b.forearm_L, w, -60);
      lean(b.spine, w, -5);
      out.back = 0.12 * smooth(t / 0.3);
      out.toTarget = w;
      break;
    }
    case 'callDown': {
      // Olha para cima e abana a mão de cima para baixo: "desce daí"
      const w = envelope(t, total, 0.4, 0.5);
      const flap = Math.sin(t * Math.PI * 2 * 1.6);
      lean(b.upperArm_R, w, -110 + 26 * flap, 0, 6);
      lean(b.forearm_R, w, -30 - 20 * flap);
      out.headPitch = -26 * w;
      out.toTarget = w;
      break;
    }
    case 'warn': {
      // "Não, não": as duas mãos à frente, abanando de um lado para o outro, a cabeça balançando
      const w = envelope(t, total, 0.3, 0.5);
      const shake = Math.sin(t * Math.PI * 2 * 2.2);
      lean(b.upperArm_L, w, -62, 0, -10 + 16 * shake);
      lean(b.forearm_L, w, -60);
      lean(b.upperArm_R, w, -62, 0, 10 + 16 * shake);
      lean(b.forearm_R, w, -60);
      out.headRoll = 8 * shake * w;
      out.toTarget = w;
      break;
    }
    case 'stretchBack': {
      // As mãos na lombar, o corpo vai para trás e a cabeça junto
      const w = envelope(t, total, 0.6, 0.7);
      lean(b.upperArm_L, w, 30, 0, 20);
      lean(b.forearm_L, w, -90);
      lean(b.upperArm_R, w, 30, 0, -20);
      lean(b.forearm_R, w, -90);
      lean(b.spine, w, -12);
      out.headPitch = -14 * w;
      break;
    }
    case 'lookSky': {
      const w = envelope(t, total, 0.7, 0.7);
      lean(b.upperArm_R, w, -120, 0, 18);
      lean(b.forearm_R, w, -100);
      out.headPitch = -30 * w;
      out.headRoll = 6 * Math.sin(t * 0.9) * w;
      break;
    }
    case 'drink': {
      // O cantil à boca, a cabeça para trás
      const w = envelope(t, total, 0.5, 0.6);
      const sip = smooth((t - 0.6) / 0.3) * smooth((total - 0.6 - t) / 0.3);
      lean(b.upperArm_R, w, -60 - 20 * sip, 0, 18);
      lean(b.forearm_R, w, -120);
      out.headPitch = -20 * sip * w;
      break;
    }
    case 'yawn': {
      const w = envelope(t, total, 0.7, 0.7);
      lean(b.upperArm_L, w, -150, 0, -24);
      lean(b.forearm_L, w, -30);
      lean(b.upperArm_R, w, -150, 0, 24);
      lean(b.forearm_R, w, -30);
      lean(b.spine, w, -6);
      out.headPitch = -18 * w;
      break;
    }
    case 'shoo': {
      // Os dois braços abanando para a frente, um passo na direção dos corvos
      const w = envelope(t, total, 0.25, 0.5);
      const flap = Math.sin(t * Math.PI * 2 * 2.4);
      lean(b.upperArm_L, w, -90 + 30 * flap, 0, -8);
      lean(b.forearm_L, w, -20);
      lean(b.upperArm_R, w, -90 - 30 * flap, 0, 8);
      lean(b.forearm_R, w, -20);
      lean(b.spine, w, 6);
      out.toTarget = w;
      break;
    }
    case 'hitch': {
      // Um tranco dos ombros para ajeitar o fardo
      const w = envelope(t, total, 0.2, 0.4);
      const jolt = Math.sin(Math.PI * smooth((t - 0.25) / 0.4));
      lean(b.spine, w, -4 - 6 * jolt);
      out.headPitch = 6 * jolt * w;
      out.bow = 0.08 * jolt * w;
      break;
    }
    case 'chuckle': {
      // A mão na boca, os ombros sacudindo de riso
      const w = envelope(t, total, 0.3, 0.6);
      const laugh = Math.abs(Math.sin(t * Math.PI * 4)) * smooth((t - 0.3) / 0.2) * smooth((total - 0.5 - t) / 0.3);
      lean(b.upperArm_R, w, -38, 0, 22);
      lean(b.forearm_R, w, -132);
      lean(b.spine, w, 4 + 5 * laugh);
      out.headPitch = (6 + 6 * laugh) * w;
      out.headRoll = 4 * w;
      out.toTarget = w;
      break;
    }
    case 'accept': {
      // As duas mãos à frente, palmas para cima, e depois a reverência funda segurando o presente
      const w = envelope(t, total, 0.35, 0.6);
      const bow = smooth((t - 0.8) / 0.5) * smooth((total - 0.3 - t) / 0.6);
      lean(b.upperArm_L, w, -50 + 18 * bow, 0, -8);
      lean(b.forearm_L, w, -60);
      lean(b.upperArm_R, w, -50 + 18 * bow, 0, 8);
      lean(b.forearm_R, w, -60);
      out.bow = 0.85 * bow * w;
      out.toTarget = w;
      break;
    }
    case 'stoop': {
      // Abaixa, a mão direita até o chão, e levanta
      const w = envelope(t, total, 0.5, 0.6);
      lean(b.upperArm_R, w, -60, 0, -4);
      lean(b.forearm_R, w, -10);
      out.bow = 0.95 * w;
      out.toTarget = w;
      break;
    }
    case 'hand': {
      // Estende as duas mãos devolvendo, com um aceno de cabeça
      const w = envelope(t, total, 0.4, 0.6);
      lean(b.upperArm_L, w, -62, 0, -6);
      lean(b.forearm_L, w, -40);
      lean(b.upperArm_R, w, -62, 0, 6);
      lean(b.forearm_R, w, -40);
      out.bow = 0.25 * w;
      out.toTarget = w;
      break;
    }
    case 'kindle': {
      const w = envelope(t, total, 0.4, 0.5);
      lean(b.upperArm_R, w, -72, 0, -4);
      lean(b.forearm_R, w, -36);
      lean(b.upperArm_L, w, -40, 0, -10);
      lean(b.forearm_L, w, -60);
      out.bow = 0.35 * w;
      out.toTarget = w;
      break;
    }
  }
  return out;
}
