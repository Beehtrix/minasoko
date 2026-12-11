import type { MoguAct } from './bond-director';

/**
 * Os gestos do Mogu: é com eles (e com os sons) que ele fala. Cada gesto é uma conta sobre o
 * tempo, sem poses-chave: devolve quanto somar à pose de andar/parado (characters/biped-pose.ts).
 * Tudo entra e sai suave, então um gesto pode começar e ser largado a qualquer instante.
 */
export interface GestureFrame {
  /** 0 a 1: curvado para a frente (a reverência do bípede). */
  bow: number;
  /** Cabeça: para baixo (graus, somado) e tombada para o lado. */
  headPitch: number;
  headRoll: number;
  /** 0 a 1: quanto a cabeça larga a Nagi para virar para `headYaw` (graus, em relação ao corpo). */
  look: number;
  headYaw: number;
  /** 0 a 1: quanto a cabeça vira para o alvo do gesto (o que ele aponta). */
  toTarget: number;
  /** Braços: [para a frente/cima, para fora] do braço e a dobra do cotovelo, em graus somados. */
  armL: [number, number];
  armR: [number, number];
  foreL: number;
  foreR: number;
  /** Tronco para trás (graus) e o corpo para cima (m). */
  lean: number;
  hop: number;
  /** 0 a 1: sentado no chão, joelhos para cima. */
  sit: number;
  /** O corpo sacudindo de lado (graus, com sinal: oscila). */
  shake: number;
  /** 0 a 1: boiando de costas (só nadando). */
  back: number;
}

export function restGesture(): GestureFrame {
  return { bow: 0, headPitch: 0, headRoll: 0, look: 0, headYaw: 0, toTarget: 0, armL: [0, 0], armR: [0, 0], foreL: 0, foreR: 0, lean: 0, hop: 0, sit: 0, shake: 0, back: 0 };
}

/** Mistura dois quadros de gesto: `out` = a + (b - a) * t (o gesto que sai e o que entra). */
export function mixGesture(a: GestureFrame, b: GestureFrame, t: number, out: GestureFrame): GestureFrame {
  for (const key of Object.keys(out) as (keyof GestureFrame)[]) {
    const va = a[key];
    const vb = b[key];
    if (Array.isArray(va) && Array.isArray(vb)) (out[key] as [number, number]) = [va[0] + (vb[0] - va[0]) * t, va[1] + (vb[1] - va[1]) * t];
    else (out[key] as number) = (va as number) + ((vb as number) - (va as number)) * t;
  }
  return out;
}

/** Duração (s) de cada gesto. */
export const GESTURE_TIME: Record<MoguAct, number> = {
  bow: 2.4,
  nod: 1.3,
  point: 3.2,
  coverHead: 2.6,
  tug: 2.2,
  hop: 1.5,
  tilt: 2.4,
  flinch: 1.3,
  lookAround: 3.6,
  fixDish: 2.4,
  peek: 2.6,
  jet: 1.5,
  // Sentado ele fica até ela andar (aí sai suave): o tempo é só o teto
  sit: 24,
  taste: 2.6,
  snap: 1.4,
  yawn: 2.6,
  floatBack: 6,
  spout: 2.2,
  shake: 1.5,
  coverEyes: 2.8,
  lookUp: 3,
  stretch: 2.8,
  tapFoot: 1.8,
  fan: 2.6,
  beckon: 2.6,
  carry: 1.1,
};

/** Os gestos que ele faz na água; os outros são de terra. */
export const WATER_ACTS: ReadonlySet<MoguAct> = new Set<MoguAct>(['floatBack', 'spout']);
/** Os gestos que valem também nadando (os braços por cima da braçada); os outros somem na água. */
export const SWIM_ACTS: ReadonlySet<MoguAct> = new Set<MoguAct>(['floatBack', 'spout', 'beckon', 'carry', 'nod']);

/** Instante (s) do bote no mosquito (o estalo do bico). */
export const SNAP_AT = 0.72;

/** Instante (s) do esguicho, boiando de costas. */
export const SPOUT_AT = 1.05;

/** Gestos em que ele vira o corpo para quem (ou o quê) o gesto se dirige. */
export const FACING_ACTS: ReadonlySet<MoguAct> = new Set<MoguAct>(['bow', 'nod', 'point', 'tug', 'peek', 'jet', 'beckon', 'fan']);

/** Instante (s) da reverência em que o prato derrama. */
export const BOW_SPILL_AT = 0.95;

/** Instante (s) do jato em que a água sai da boca. */
export const JET_FIRE_AT = 0.5;

function smooth(x: number): number {
  const t = Math.min(1, Math.max(0, x));
  return t * t * (3 - 2 * t);
}

/** Sobe em `rise` segundos, fica, e desce nos últimos `fall` segundos de `total`. */
function envelope(t: number, total: number, rise: number, fall: number): number {
  return smooth(t / rise) * smooth((total - t) / fall);
}

/** Preenche `out` com o gesto `act` no instante `t` (s). */
export function sampleGesture(act: MoguAct, t: number, out: GestureFrame): GestureFrame {
  Object.assign(out, restGesture());
  const total = GESTURE_TIME[act];
  if (t < 0 || t >= total) return out;
  switch (act) {
    case 'bow': {
      // Reverência funda, de mãos coladas ao corpo
      out.bow = envelope(t, total, 0.7, 0.7);
      break;
    }
    case 'nod': {
      out.bow = 0.42 * envelope(t, total, 0.4, 0.5);
      break;
    }
    case 'point': {
      // Braço direito esticado para o perigo; a cabeça vai do alvo para a Nagi e volta
      const w = envelope(t, total, 0.35, 0.5);
      out.armR = [-84 * w, -6 * w];
      out.foreR = 12 * w;
      out.armL = [-10 * w, 6 * w];
      out.lean = -3 * w;
      out.toTarget = w * (1 - smooth((t - 1.3) / 0.3) * smooth((2.2 - t) / 0.3));
      break;
    }
    case 'coverHead': {
      // As duas mãos sobre o prato, encolhido
      const w = envelope(t, total, 0.4, 0.6);
      out.armL = [-128 * w, -20 * w];
      out.armR = [-128 * w, 20 * w];
      out.foreL = out.foreR = -72 * w;
      out.headPitch = 14 * w;
      out.bow = 0.2 * w;
      break;
    }
    case 'tug': {
      // Puxa a manga: mãos à frente, dois puxões para trás
      const w = envelope(t, total, 0.3, 0.4);
      const pull = Math.max(0, Math.sin((t - 0.4) * Math.PI * 2 * 1.4)) * smooth((t - 0.4) / 0.1) * smooth((1.9 - t) / 0.2);
      out.armL = [(-58 + 20 * pull) * w, -8 * w];
      out.armR = [(-58 + 20 * pull) * w, 8 * w];
      out.foreL = out.foreR = (-30 - 34 * pull) * w;
      out.lean = -9 * pull * w;
      out.headPitch = -8 * w;
      break;
    }
    case 'hop': {
      // Dois pulinhos de braços abertos
      const w = envelope(t, total, 0.2, 0.3);
      const beat = Math.abs(Math.sin((t / total) * Math.PI * 2));
      out.hop = 0.13 * beat * w;
      out.armL = [-20 * w, (38 + 22 * beat) * w];
      out.armR = [-20 * w, -(38 + 22 * beat) * w];
      out.headPitch = -6 * w;
      break;
    }
    case 'tilt': {
      // Cabeça tombada de lado, curioso
      const w = envelope(t, total, 0.4, 0.6);
      out.headRoll = 29 * w;
      out.headPitch = -4 * w;
      break;
    }
    case 'flinch': {
      // Susto: encolhe e protege a cabeça, depois espia
      const w = envelope(t, total, 0.2, 0.55);
      out.armL = [-118 * w, -10 * w];
      out.armR = [-118 * w, 10 * w];
      out.foreL = out.foreR = -70 * w;
      out.bow = 0.3 * w;
      out.headPitch = 10 * w;
      out.lean = -4 * w;
      break;
    }
    case 'lookAround': {
      // Olha o lugar novo: um lado, o outro, e de volta para ela
      const w = envelope(t, total, 0.5, 0.7);
      out.look = w;
      out.headYaw = 58 * Math.sin((t / total) * Math.PI * 2) * w;
      out.headPitch = -6 * w;
      break;
    }
    case 'fixDish': {
      // Uma mão sobe e ajeita o prato
      const w = envelope(t, total, 0.45, 0.55);
      const pat = Math.sin(t * 9) * smooth((t - 0.6) / 0.2) * smooth((1.7 - t) / 0.2);
      out.armL = [(-136 + 5 * pat) * w, -22 * w];
      out.foreL = (-74 + 9 * pat) * w;
      out.headRoll = -6 * w;
      out.headPitch = 5 * w;
      break;
    }
    case 'jet': {
      // Enche o peito (tronco para trás, cabeça erguida), e o jato sai da boca num tranco para a frente
      const w = envelope(t, total, 0.35, 0.45);
      const shot = smooth((t - JET_FIRE_AT + 0.08) / 0.1) * smooth((JET_FIRE_AT + 0.55 - t) / 0.2);
      out.toTarget = w;
      out.lean = (8 - 14 * shot) * w;
      out.headPitch = (-22 + 10 * shot) * w;
      out.armL = [-30 * w, 18 * w];
      out.armR = [-30 * w, -18 * w];
      out.foreL = out.foreR = -40 * w;
      out.hop = -0.02 * shot * w;
      break;
    }
    case 'sit': {
      // Senta no chão, as mãos nos joelhos, a cabeça erguida para ela
      const w = envelope(t, total, 0.7, 0.7);
      out.sit = w;
      out.armL = [-34 * w, 4 * w];
      out.armR = [-34 * w, -4 * w];
      out.foreL = out.foreR = -24 * w;
      out.headPitch = -6 * w;
      break;
    }
    case 'taste': {
      // Molha a ponta do dedo no prato e leva ao bico, pensativo
      const up = envelope(t, 1.5, 0.4, 0.35);
      const mouth = t > 1.2 ? envelope(t - 1.2, total - 1.2, 0.35, 0.45) : 0;
      out.armL = [-136 * up + -64 * mouth, (-22 * up - 6 * mouth)];
      out.foreL = -74 * up - 112 * mouth;
      out.headPitch = 6 * up + 10 * mouth;
      out.headRoll = -6 * up + 12 * smooth((t - 1.7) / 0.3) * mouth;
      break;
    }
    case 'snap': {
      // Segue o mosquito com os olhos (cabeça para cima) e dá o bote com o bico
      const w = envelope(t, total, 0.25, 0.45);
      const strike = smooth((t - SNAP_AT + 0.1) / 0.1) * smooth((SNAP_AT + 0.25 - t) / 0.15);
      out.headPitch = (-22 + 30 * strike) * w;
      out.headRoll = 8 * Math.sin(t * 9) * (1 - strike) * w;
      out.lean = 6 * strike * w;
      out.hop = 0.03 * strike * w;
      break;
    }
    case 'yawn': {
      // Boceja: a cabeça para trás e os braços abrindo para cima
      const w = envelope(t, total, 0.8, 0.8);
      out.armL = [-150 * w, -26 * w];
      out.armR = [-150 * w, 26 * w];
      out.foreL = out.foreR = -30 * w;
      out.headPitch = -24 * w;
      out.lean = -6 * w;
      break;
    }
    case 'floatBack': {
      // Boia de costas, braços abertos, balançando com a água
      const w = envelope(t, total, 0.9, 0.9);
      out.back = w;
      out.armL = [0, (62 + 6 * Math.sin(t * 1.8)) * w];
      out.armR = [0, -(62 + 6 * Math.sin(t * 1.8 + 1)) * w];
      out.headPitch = -10 * w;
      break;
    }
    case 'spout': {
      // De costas, enche as bochechas e solta um esguichinho para o alto
      const w = envelope(t, total, 0.6, 0.6);
      const puff = smooth((t - SPOUT_AT + 0.35) / 0.3) * smooth((SPOUT_AT + 0.1 - t) / 0.08);
      out.back = w;
      out.armL = [0, 50 * w];
      out.armR = [0, -50 * w];
      out.headPitch = (-10 - 12 * puff) * w;
      break;
    }
    case 'shake': {
      // Sai da água e se sacode todo, de braços soltos
      const w = envelope(t, total, 0.15, 0.35);
      const wave = Math.sin(t * Math.PI * 2 * 5.5);
      out.shake = 13 * wave * w;
      out.headRoll = -9 * wave * w;
      out.armL = [-18 * w, (30 + 16 * wave) * w];
      out.armR = [-18 * w, -(30 - 16 * wave) * w];
      out.foreL = out.foreR = -20 * w;
      break;
    }
    case 'coverEyes': {
      // Tapa os olhos com as duas mãos, encolhido, e espia por entre os dedos no fim
      const w = envelope(t, total, 0.3, 0.6);
      const peep = smooth((t - 1.8) / 0.3);
      out.armL = [(-112 + 14 * peep) * w, -14 * w];
      out.armR = [(-112 + 14 * peep) * w, 14 * w];
      out.foreL = out.foreR = -96 * w;
      out.bow = 0.25 * w;
      out.headPitch = 12 * w;
      break;
    }
    case 'lookUp': {
      // Olha o céu junto com ela, a cabeça bem para trás, uma mão em pala
      const w = envelope(t, total, 0.7, 0.7);
      out.headPitch = -34 * w;
      out.lean = -5 * w;
      out.armR = [-118 * w, 16 * w];
      out.foreR = -100 * w;
      break;
    }
    case 'stretch': {
      // Alonga com ela: os dois braços para o alto, o corpo para um lado e para o outro
      const w = envelope(t, total, 0.7, 0.7);
      const side = Math.sin((t / total) * Math.PI * 2);
      out.armL = [-160 * w, (-14 + 10 * side) * w];
      out.armR = [-160 * w, (14 + 10 * side) * w];
      out.foreL = out.foreR = -12 * w;
      out.headRoll = 10 * side * w;
      out.lean = -4 * w;
      break;
    }
    case 'tapFoot': {
      // Bate o pé, de braços na cintura (como ela batendo a sandália)
      const w = envelope(t, total, 0.3, 0.4);
      const tap = Math.max(0, Math.sin(t * Math.PI * 2 * 2.5));
      out.armL = [10 * w, 34 * w];
      out.armR = [10 * w, -34 * w];
      out.foreL = out.foreR = -80 * w;
      out.hop = 0.02 * tap * w;
      out.headPitch = 12 * w;
      out.headRoll = 5 * tap * w;
      break;
    }
    case 'fan': {
      // Abana ela com as duas mãos, depressa
      const w = envelope(t, total, 0.3, 0.5);
      const wave = Math.sin(t * Math.PI * 2 * 3);
      out.armL = [(-70 + 16 * wave) * w, -8 * w];
      out.armR = [(-70 - 16 * wave) * w, 8 * w];
      out.foreL = (-40 + 20 * wave) * w;
      out.foreR = (-40 - 20 * wave) * w;
      out.headPitch = -10 * w;
      break;
    }
    case 'beckon': {
      // "Vem": um braço chama, a mão vindo para o peito duas vezes, e o outro bate nas costas
      const w = envelope(t, total, 0.35, 0.5);
      const call = Math.max(0, Math.sin((t - 0.35) * Math.PI * 2 * 1.4)) * smooth((t - 0.35) / 0.1);
      out.armR = [-80 * w, -10 * w];
      out.foreR = (-20 - 70 * call) * w;
      out.armL = [24 * w, 22 * w];
      out.foreL = -60 * w;
      out.headPitch = -8 * w;
      out.headRoll = 8 * w;
      break;
    }
    case 'carry': {
      // Ela subiu: afunda um pouco com o peso e firma os braços
      const w = envelope(t, total, 0.15, 0.6);
      out.hop = -0.06 * w;
      out.armL = [-20 * w, 30 * w];
      out.armR = [-20 * w, -30 * w];
      out.headPitch = 8 * w;
      break;
    }
    case 'peek': {
      // Inclina o corpo para espiar o lenço dela, de cabeça torta
      const w = envelope(t, total, 0.5, 0.6);
      out.bow = 0.48 * w;
      out.headPitch = -34 * w;
      out.headRoll = 17 * w;
      break;
    }
  }
  return out;
}
