import * as THREE from 'three';
import { defenseConfig } from '../data/config';
import { HIPS_HEIGHT, NAGI_BONES, SOLE_POINTS, buildSkeletonRig, type NagiBone } from './nagi-model';

/**
 * Clipes da Nagi feitos de poses-chave em código. Cada pose dá rotações em graus (x, y, z) por osso;
 * osso ausente = pose de descanso. Todo clipe tem trilha para todos os ossos, para que a mistura
 * entre clipes nunca "puxe" um osso para o descanso no meio de uma transição.
 * Convenções de rotação: ver nagi-model.ts.
 *
 * As poses-chave são poucas; o movimento entre elas é uma curva suave (spline de Hermite por canal)
 * amostrada em muitos quadros. Sem isso cada osso giraria a velocidade constante e mudaria de rumo
 * de repente em cada chave, que é o que dá cara de robô.
 */
type Rot = [number, number, number];
/** hipsX/Y/Z: deslocamento dos quadris (m). Nos ciclos apoiados no chão, hipsY é um extra sobre o apoio. */
export type Pose = Partial<Record<NagiBone, Rot>> & { hipsX?: number; hipsY?: number; hipsZ?: number };

export type NagiClipName =
  | 'idle'
  | 'walk'
  | 'jog'
  | 'run'
  | 'crouchIdle'
  | 'crouchWalk'
  | 'jumpStart'
  | 'jump'
  | 'fall'
  | 'land'
  | 'landRun'
  | 'roll'
  | 'flip'
  | 'attack1'
  | 'attack2'
  | 'attack3'
  | 'attackDash'
  | 'attackSpin'
  | 'attackRise'
  | 'attackSweep'
  | 'attackSweep2'
  | 'attackAir1'
  | 'attackAir2'
  | 'attackPlunge'
  | 'attackRiposte'
  | 'hang'
  | 'shimmy'
  | 'climb'
  | 'sit'
  | 'standUp'
  | 'collapse'
  | 'kneelRise'
  | 'brake'
  | 'skid'
  | 'pushOff'
  | 'strafeL'
  | 'strafeR'
  | SeatedGesture
  | StandGesture;

/** Os clipes dos golpes (duração 1, tempo = progresso do golpe); player/attacks.ts diz qual é qual. */
export const ATTACK_CLIPS = ['attack1', 'attack2', 'attack3', 'attackDash', 'attackSpin', 'attackRise', 'attackSweep', 'attackSweep2', 'attackAir1', 'attackAir2', 'attackPlunge', 'attackRiposte'] as const satisfies readonly NagiClipName[];

/** Gestos da Nagi sentada (tela de início). Todos começam e terminam na pose de sentar. */
export const SEATED_GESTURES = ['sitInspect', 'sitSharpen', 'sitWarm', 'sitLook'] as const;
export type SeatedGesture = (typeof SEATED_GESTURES)[number];

/**
 * Gestos da Nagi em pé. Começam e terminam na pose parada. Para o Mogu: a reverência e o chamado;
 * de ação: acender lanterna, pegar do chão, comer, dar ao Mogu, receber um presente, largar,
 * jogar a kunai.
 */
export const STAND_GESTURES = [
  'bow',
  'call',
  'kindle',
  'pickup',
  'eat',
  'offer',
  'receive',
  'drop',
  'shakeOff',
  'fixScarf',
  'lookSky',
  'stretch',
  'checkBlade',
  'tapSandal',
  'handsOnKnees',
  'give',
  'throw',
  // A zarabatana à boca (o dardo de sono) e jogar por baixo (os estrepes makibishi)
  'blow',
  'scatter',
  // O sino da maré: puxa a corda do badalo e solta
  'ring',
] as const;
export type StandGesture = (typeof STAND_GESTURES)[number];

/** Os gestos de quem espera parada (player/nagi-idle.ts escolhe quando e qual). */
export const IDLE_GESTURES = ['fixScarf', 'lookSky', 'stretch', 'checkBlade', 'tapSandal'] as const satisfies readonly StandGesture[];
export type IdleGesture = (typeof IDLE_GESTURES)[number];

/**
 * A deixa de cada gesto em pé, em segundos do clipe: `at` é o instante em que o efeito acontece (a
 * chama acende, a vida volta); `hold`, quando há um objeto na mão direita (o item). `fist`: enquanto
 * segura, a mão direita (`'right'`) ou as duas (`'both'`) ficam fechadas, e abrem quando o item sai.
 */
export const STAND_CUES: Record<StandGesture, { at?: number; hold?: [number, number]; fist?: 'right' | 'both' }> = {
  bow: {},
  call: {},
  kindle: { at: 1.05 },
  // O badalo bate no sino quando ela solta a corda
  ring: { at: 0.9, fist: 'both' },
  pickup: { at: 0.32, hold: [0.32, 0.78] },
  eat: { at: 1.1, hold: [0.38, 1.2] },
  offer: { at: 1.0, hold: [0.32, 1.0] },
  receive: { at: 0.62, hold: [0.62, 1.38] },
  drop: { at: 0.5, hold: [0.14, 0.5] },
  shakeOff: {},
  fixScarf: {},
  lookSky: {},
  stretch: {},
  checkBlade: {},
  tapSandal: {},
  handsOnKnees: {},
  give: { at: 0.78, hold: [0.32, 0.8] },
  // A kunai sai da mão no fim do arremesso (combat/kunai.ts); o resto é a volta do braço
  throw: { at: 0.32, hold: [0.04, 0.32] },
  // --- dardo de sono (agente "Dardo de sono"): o dardo sai no sopro; a zarabatana fica à boca mais um pouco ---
  blow: { at: 0.42, hold: [0.08, 0.94], fist: 'both' },
  // --- fim do dardo de sono ---
  // --- makibishi (agente "Makibishi"): os estrepes saem da mão no fim do lance por baixo ---
  scatter: { at: 0.32, hold: [0.04, 0.32], fist: 'right' },
  // --- fim da makibishi ---
};

/**
 * Camadas que se somam a qualquer pose (andando, correndo, parada): só tronco, cabeça e braços.
 * Tocadas uma vez (`pulse`): `reach`, o braço desce para pegar um item sem ela parar; `hurt`, o
 * recuo do golpe. Mantidas (`hold`, com peso que sobe e desce): `wary`, a cautela diante da água
 * funda; `teeter`, o equilíbrio na beira de uma queda.
 * Defesa: `guard` (mantida) é a lâmina atravessada à frente; o animador a divide com `guardSide`
 * (a mesma Guarda medida contra a passada de lado, que já leva as mãos à frente) e soma `guardStance`
 * (as pernas da base, só parada). Pulsos: `parry`, o desvio seco; `blockHit`, o tranco do bloqueio;
 * `guardBreak`, a guarda quebrada (dura `defenseConfig.guardBreakTime`, com pernas).
 */
export const NAGI_OVERLAYS = [
  'reach',
  'hurt',
  'wary',
  'teeter',
  'pant',
  'turnStepL',
  'turnStepR',
  'wade',
  'wallTouchL',
  'wallTouchR',
  'rideLeanL',
  'rideLeanR',
  'guard',
  'guardSide',
  'guardStance',
  'parry',
  'blockHit',
  'guardBreak',
] as const;
export type NagiOverlay = (typeof NAGI_OVERLAYS)[number];
/** As camadas mantidas: em ciclo, com o peso dado pelo jogo. As outras tocam uma vez. `pant`: ofegante. */
export const HELD_OVERLAYS: ReadonlySet<NagiOverlay> = new Set<NagiOverlay>([
  'wary',
  'teeter',
  'pant',
  'wade',
  'wallTouchL',
  'wallTouchR',
  'rideLeanL',
  'rideLeanR',
  'guard',
  'guardSide',
  'guardStance',
]);

/**
 * O que acontece dentro de cada gesto, em segundos do clipe: quando a lâmina e a pedra de amolar
 * estão na mão e em que instantes soa o quê.
 */
export const SEATED_CUES: Record<SeatedGesture, { blade?: [number, number]; whetstone?: [number, number]; sounds?: [number, 'ring' | 'scrape'][] }> = {
  sitInspect: { blade: [0.75, 5.35], sounds: [[1.25, 'ring']] },
  sitSharpen: {
    blade: [0.75, 7.6],
    whetstone: [1.15, 7.2],
    sounds: [
      [2.1, 'scrape'],
      [3.0, 'scrape'],
      [3.9, 'scrape'],
      [4.8, 'scrape'],
      [5.7, 'scrape'],
    ],
  },
  sitWarm: {},
  sitLook: {},
};

const DEG = Math.PI / 180;
/** Amostras por segundo de clipe (no mínimo SAMPLES_PER_KEY por intervalo entre chaves). */
const SAMPLE_RATE = 30;
const SAMPLES_PER_KEY = 6;
/** Máximo (m) que os quadris vão para a frente e para trás para o pé de apoio não deslizar. */
const MAX_SURGE = 0.05;

/** Espelha uma pose (esquerda ↔ direita). */
function mirror(p: Pose): Pose {
  const out: Pose = { hipsX: p.hipsX === undefined ? undefined : -p.hipsX, hipsY: p.hipsY, hipsZ: p.hipsZ };
  for (const bone of NAGI_BONES) {
    const r = p[bone];
    if (!r) continue;
    const other = (bone.endsWith('_L') ? bone.replace('_L', '_R') : bone.endsWith('_R') ? bone.replace('_R', '_L') : bone) as NagiBone;
    out[other] = [r[0], -r[1], -r[2]];
  }
  return out;
}

function with_(base: Pose, over: Pose): Pose {
  return { ...base, ...over };
}

interface ClipOptions {
  /** O clipe fecha em si mesmo (a última chave repete a primeira): a curva é contínua na emenda. */
  loop?: boolean;
  /** Apoia o pé mais baixo no chão em cada quadro (o sobe-e-desce do corpo sai sozinho). */
  ground?: boolean;
  /**
   * Gesto parada: os pés ficam onde estão na pose parada (`idleA`). Os quadris descem e recuam
   * sozinhos conforme as pernas dobram; o `hipsY` e o `hipsZ` das poses são ignorados. 'L' ou 'R':
   * só aquele pé fica plantado (o outro pode subir, como ao bater a sandália).
   */
  plant?: boolean | 'L' | 'R';
  /**
   * Só estes ossos ganham trilha (e os quadris não andam). Para as camadas aditivas: nelas, osso
   * sem trilha é osso sem soma. Fora delas, todo clipe tem trilha para todos os ossos.
   */
  bones?: readonly NagiBone[];
  /** Com `bones`: os quadris também ganham trilha (camada das pernas, que desce o corpo com o `plant`). */
  hipsTrack?: boolean;
  /**
   * Passada de lado (com `ground`): a passada se mede em x, não em z, e o vai-e-vem que segura o pé
   * de apoio vai para os quadris de lado. 1 = andando para a esquerda dela (+x), -1 = para a direita.
   */
  lateral?: 1 | -1;
}

/**
 * Curva suave por uma lista de valores-chave. Nas chaves que são pico ou vale a tangente é zero,
 * então o movimento desacelera, vira e acelera de novo, sem passar do valor da chave.
 */
function makeCurve(times: number[], values: number[], loop: boolean): (t: number) => number {
  const n = times.length;
  const duration = times[n - 1];
  const tangents = values.map((v, i) => {
    let prevV: number, prevT: number, nextV: number, nextT: number;
    if (i > 0) [prevV, prevT] = [values[i - 1], times[i - 1]];
    else if (loop) [prevV, prevT] = [values[n - 2], times[n - 2] - duration];
    else return 0;
    if (i < n - 1) [nextV, nextT] = [values[i + 1], times[i + 1]];
    else if (loop) [nextV, nextT] = [values[1], times[1] + duration];
    else return 0;
    if ((v - prevV) * (nextV - v) <= 0) return 0;
    return (nextV - prevV) / (nextT - prevT);
  });
  return (t) => {
    let i = 0;
    while (i < n - 2 && t > times[i + 1]) i++;
    const h = times[i + 1] - times[i];
    const u = THREE.MathUtils.clamp((t - times[i]) / h, 0, 1);
    const u2 = u * u;
    const u3 = u2 * u;
    return (
      (2 * u3 - 3 * u2 + 1) * values[i] +
      (u3 - 2 * u2 + u) * h * tangents[i] +
      (-2 * u3 + 3 * u2) * values[i + 1] +
      (u3 - u2) * h * tangents[i + 1]
    );
  };
}

// Esqueleto só das pernas, para calcular onde os pés ficam em cada quadro
const LEG_BONES = ['hips', 'thigh_L', 'shin_L', 'foot_L', 'thigh_R', 'shin_R', 'foot_R'] as const;
let legRig: { root: THREE.Group; bones: Record<(typeof LEG_BONES)[number], THREE.Object3D> } | null = null;

/** Pontos das solas (calcanhar e ponta de cada pé) com os quadris na altura de descanso. */
function solesAt(rot: (bone: NagiBone) => Rot, hipsX: number, hipsZ: number): THREE.Vector3[] {
  if (!legRig) {
    const root = buildSkeletonRig();
    const bones = {} as Record<(typeof LEG_BONES)[number], THREE.Object3D>;
    for (const name of LEG_BONES) bones[name] = root.getObjectByName(name)!;
    legRig = { root, bones };
  }
  for (const name of LEG_BONES) {
    const r = rot(name);
    legRig.bones[name].rotation.set(r[0] * DEG, r[1] * DEG, r[2] * DEG);
  }
  legRig.bones.hips.position.set(hipsX, HIPS_HEIGHT, hipsZ);
  legRig.root.updateMatrixWorld(true);
  const points: THREE.Vector3[] = [];
  for (const foot of ['foot_L', 'foot_R'] as const) {
    for (const p of SOLE_POINTS) points.push(new THREE.Vector3().fromArray(p).applyMatrix4(legRig.bones[foot].matrixWorld));
  }
  return points;
}

/** Suaviza uma lista de amostras (média 1-2-1), dando a volta nos ciclos. A última amostra repete a primeira. */
function smooth(values: number[], loop: boolean, passes: number): number[] {
  const count = values.length - 1;
  for (let pass = 0; pass < passes; pass++) {
    values = values.map((v, i) => {
      const prev = values[i > 0 ? i - 1 : loop ? count - 1 : 0];
      const next = values[i < count ? i + 1 : loop ? 1 : count];
      return (prev + 2 * v + next) / 4;
    });
  }
  return values;
}

/** Quais pontos das solas (calcanhar e ponta, esquerdo e direito) ficam plantados em cada modo. */
const PLANTED: Record<'both' | 'L' | 'R', number[]> = { both: [0, 1, 2, 3], L: [0, 1], R: [2, 3] };
const plantRefs = new Map<string, { low: number; z: number }>();
/** Onde ficam as solas plantadas na pose parada (`idleA`, como o clipe de parada a mostra). */
function plantReference(which: 'both' | 'L' | 'R'): { low: number; z: number } {
  let ref = plantRefs.get(which);
  if (!ref) {
    const soles = solesAt((bone) => idleA[bone] ?? [0, 0, 0], idleA.hipsX ?? 0, 0);
    ref = plantFrom(soles, which);
    ref.low += idleA.hipsY ?? 0;
    plantRefs.set(which, ref);
  }
  return ref;
}
/** A sola mais baixa e o meio (em z) dos pontos plantados. */
function plantFrom(soles: THREE.Vector3[], which: 'both' | 'L' | 'R'): { low: number; z: number } {
  const pts = PLANTED[which].map((i) => soles[i]);
  return { low: Math.min(...pts.map((p) => p.y)), z: pts.reduce((sum, p) => sum + p.z, 0) / pts.length };
}

const strides = new WeakMap<THREE.AnimationClip, number>();
/** Metros que o corpo anda por ciclo de um clipe de passada (dois passos), sem o pé deslizar. */
export function strideOf(clip: THREE.AnimationClip): number {
  return strides.get(clip) ?? 1;
}

function makeClip(name: string, keys: [number, Pose][], opts: ClipOptions = {}): THREE.AnimationClip {
  const loop = opts.loop ?? false;
  const keyTimes = keys.map((k) => k[0]);
  const duration = keyTimes[keyTimes.length - 1];
  const curve = (pick: (p: Pose) => number) => makeCurve(keyTimes, keys.map(([, p]) => pick(p)), loop);
  const boneCurves = new Map<NagiBone, ((t: number) => number)[]>();
  for (const bone of NAGI_BONES) boneCurves.set(bone, [0, 1, 2].map((axis) => curve((p) => p[bone]?.[axis] ?? 0)));
  const hipsX = curve((p) => p.hipsX ?? 0);
  const hipsY = curve((p) => p.hipsY ?? 0);
  const hipsZ = curve((p) => p.hipsZ ?? 0);

  const count = Math.max(Math.ceil(duration * SAMPLE_RATE), (keys.length - 1) * SAMPLES_PER_KEY);
  const times: number[] = [];
  for (let i = 0; i <= count; i++) times.push((i / count) * duration);
  const rotAt = (bone: NagiBone, t: number): Rot => {
    const c = boneCurves.get(bone)!;
    return [c[0](t), c[1](t), c[2](t)];
  };

  const tracks: THREE.KeyframeTrack[] = [];
  const q = new THREE.Quaternion();
  const e = new THREE.Euler();
  for (const bone of opts.bones ?? NAGI_BONES) {
    const values: number[] = [];
    for (const t of times) {
      const r = rotAt(bone, t);
      q.setFromEuler(e.set(r[0] * DEG, r[1] * DEG, r[2] * DEG));
      values.push(q.x, q.y, q.z, q.w);
    }
    tracks.push(new THREE.QuaternionKeyframeTrack(`${bone}.quaternion`, times, values));
  }

  // Quadris: os da pose, ou (passadas) os que mantêm o pé de apoio no chão e sem deslizar
  let heights = times.map((t) => hipsY(t));
  let forward = times.map((t) => hipsZ(t));
  let sideways = times.map((t) => hipsX(t));
  let stride = 0;
  if (opts.ground) {
    const soles = times.map((t) => solesAt((bone) => rotAt(bone, t), hipsX(t), hipsZ(t)));
    // Altura: o ponto mais baixo das solas encosta no chão. A troca de apoio (calcanhar, ponta,
    // outro pé) faz quinas, que a média arredonda. hipsY da pose entra por cima (fase de voo).
    const support = smooth(soles.map((pts) => -Math.min(...pts.map((p) => p.y))), loop, 2);
    heights = heights.map((lift, i) => support[i] + lift);

    // Avanço: enquanto um ponto está apoiado, ele vai para trás (em relação ao corpo) na mesma
    // velocidade em que o corpo vai para a frente. A soma desse recuo dá a passada; e o que
    // sobra de irregular vira um vai-e-vem dos quadris, para o pé ficar parado no chão.
    const back: (number | null)[] = [];
    let travel = 0;
    let planted = 0;
    for (let i = 0; i < count; i++) {
      const y = soles[i].map((p) => p.y + heights[i]);
      let low = 0;
      for (let k = 1; k < y.length; k++) if (y[k] < y[low]) low = k;
      if (y[low] < 0.015) {
        const d = opts.lateral ? Math.max(0, (soles[i][low].x - soles[i + 1][low].x) * opts.lateral) : Math.max(0, soles[i][low].z - soles[i + 1][low].z);
        back.push(d);
        travel += d;
        planted++;
      } else back.push(null);
    }
    stride = planted > 0 ? travel / (planted / count) / duration : 1;
    const perSample = (stride * duration) / count;
    let done = 0;
    let offsets = [0];
    for (let i = 0; i < count; i++) {
      done += back[i] ?? perSample;
      offsets.push(done - perSample * (i + 1));
    }
    offsets[count] = offsets[0];
    offsets = smooth(offsets, loop, 2);
    const mean = offsets.slice(0, count).reduce((a, b) => a + b, 0) / count;
    offsets = offsets.map((o) => o - mean);
    // Só até MAX_SURGE: mais que isso o corpo iria aos trancos, o que é pior que o pé deslizar um pouco
    const scale = Math.min(1, MAX_SURGE / Math.max(...offsets.map(Math.abs), 1e-6));
    if (opts.lateral) sideways = sideways.map((x, i) => x + offsets[i] * scale * opts.lateral!);
    else forward = forward.map((z, i) => z + offsets[i] * scale);
  }
  if (opts.plant) {
    // Os pés ficam onde estão na pose parada: o ponto mais baixo das solas na mesma altura e o
    // meio delas no mesmo lugar (as pernas dobram, os quadris descem e vão para trás)
    const which = opts.plant === true ? 'both' : opts.plant;
    const rest = plantReference(which);
    const at = times.map((t) => plantFrom(solesAt((bone) => rotAt(bone, t), hipsX(t), 0), which));
    heights = smooth(at.map((p) => rest.low - p.low), false, 2);
    forward = smooth(at.map((p) => rest.z - p.z), false, 2);
  }
  if (opts.bones && !opts.hipsTrack) return new THREE.AnimationClip(name, duration, tracks);
  const hips: number[] = [];
  times.forEach((_, i) => hips.push(sideways[i], HIPS_HEIGHT + heights[i], forward[i]));
  tracks.push(new THREE.VectorKeyframeTrack('hips.position', times, hips));
  const clip = new THREE.AnimationClip(name, duration, tracks);
  if (opts.ground) strides.set(clip, stride);
  return clip;
}

/**
 * Ciclo que fecha na primeira pose. `phases` diz em que fração do ciclo fica cada pose
 * (sem isso, ficam igualmente espaçadas).
 */
function cycle(
  name: NagiClipName,
  duration: number,
  poses: Pose[],
  opts: { phases?: number[]; ground?: boolean; plant?: boolean; lateral?: 1 | -1 } = {},
): THREE.AnimationClip {
  const keys: [number, Pose][] = poses.map((p, i) => [(opts.phases?.[i] ?? i / poses.length) * duration, p]);
  keys.push([duration, poses[0]]);
  return makeClip(name, keys, { loop: true, ground: opts.ground, plant: opts.plant, lateral: opts.lateral });
}

/** Meio ciclo de passada (perna esquerda apoiando) mais o seu espelho. `phases`: frações do meio ciclo. */
function gait(name: NagiClipName, half: Pose[], phases: number[], ground = true): THREE.AnimationClip {
  const poses = [...half, ...half.map(mirror)];
  const all = [...phases.map((p) => p / 2), ...phases.map((p) => 0.5 + p / 2)];
  return cycle(name, 1, poses, { phases: all, ground });
}

// ---------- poses ----------

const idleA: Pose = {
  hipsY: -0.01,
  thigh_L: [-3, 0, 4],
  thigh_R: [-3, 0, -4],
  shin_L: [6, 0, 0],
  shin_R: [6, 0, 0],
  foot_L: [-3, 0, 0],
  foot_R: [-3, 0, 0],
  upperArm_L: [4, 0, 8],
  upperArm_R: [4, 0, -8],
  forearm_L: [-12, 0, 0],
  forearm_R: [-12, 0, 0],
};
// Parada: respira e passa o peso de uma perna para a outra (as coxas compensam para os pés não saírem do lugar)
const idleInhale = with_(idleA, {
  hipsX: 0.012,
  hipsY: -0.004,
  hips: [0, 0, 1.5],
  spine: [-0.5, 0, -1.5],
  chest: [-2, 0, 0],
  head: [1, 0, 0],
  thigh_L: [-3, 0, 1.6],
  thigh_R: [-3, 0, -6.4],
  upperArm_L: [3, 0, 10],
  upperArm_R: [5, 0, -10],
  forearm_L: [-14, 0, 0],
});
const idleExhale = with_(idleA, {
  hipsY: -0.016,
  chest: [2, 0, 0],
  head: [-1.5, 0, 0],
  upperArm_L: [4, 0, 7],
  upperArm_R: [4, 0, -7],
});

// Passadas: meio ciclo com a perna ESQUERDA apoiando (contato, descida, passagem, impulso);
// a outra metade é o espelho. Os quadris giram com a passada (y), caem do lado da perna no ar (z)
// e levam o peso para a perna de apoio (hipsX); tronco e cabeça giram ao contrário.

// Andar (2 m/s): passo curto, braços soltos
const walkHalf: Pose[] = [
  {
    // contato: calcanhar esquerdo toca, direito sai pela ponta
    hips: [0, -5, 0],
    spine: [3, 3, 0],
    chest: [0, 7, 0],
    head: [-2, -5, 0],
    thigh_L: [-24, 0, 2],
    shin_L: [4, 0, 0],
    foot_L: [0, 0, 0],
    thigh_R: [20, 0, -2],
    shin_R: [12, 0, 0],
    foot_R: [14, 0, 0],
    upperArm_L: [14, 0, 6],
    forearm_L: [-8, 0, 0],
    upperArm_R: [-16, 0, -6],
    forearm_R: [-18, 0, 0],
  },
  {
    // descida: o peso cai na esquerda, joelho cede
    hipsX: 0.012,
    hips: [0, -3, 2],
    spine: [4, 2, -2],
    chest: [0, 4, 0],
    head: [-2, -3, 0],
    thigh_L: [-16, 0, 0],
    shin_L: [14, 0, 0],
    foot_L: [2, 0, 0],
    thigh_R: [12, 0, -2],
    shin_R: [48, 0, 0],
    foot_R: [10, 0, 0],
    upperArm_L: [8, 0, 6],
    forearm_L: [-10, 0, 0],
    upperArm_R: [-9, 0, -6],
    forearm_R: [-16, 0, 0],
  },
  {
    // passagem: esquerda reta embaixo do corpo, direita passa dobrada
    hipsX: 0.02,
    hips: [0, 0, 3],
    spine: [3, 0, -3],
    head: [-2, 0, 0],
    thigh_L: [-2, 0, -1],
    shin_L: [5, 0, 0],
    foot_L: [-3, 0, 0],
    thigh_R: [-16, 0, -2],
    shin_R: [55, 0, 0],
    foot_R: [0, 0, 0],
    upperArm_L: [0, 0, 6],
    forearm_L: [-14, 0, 0],
    upperArm_R: [0, 0, -6],
    forearm_R: [-14, 0, 0],
  },
  {
    // impulso: esquerda empurra pela ponta, direita estende para a frente
    hipsX: 0.01,
    hips: [0, 3, 1],
    spine: [3, -2, -1],
    chest: [0, -4, 0],
    head: [-2, 3, 0],
    thigh_L: [12, 0, 1],
    shin_L: [6, 0, 0],
    foot_L: [6, 0, 0],
    thigh_R: [-28, 0, -2],
    shin_R: [30, 0, 0],
    foot_R: [-6, 0, 0],
    upperArm_L: [-9, 0, 6],
    forearm_L: [-16, 0, 0],
    upperArm_R: [8, 0, -6],
    forearm_R: [-10, 0, 0],
  },
];

// De guarda (mira travada): passada de lado, para a esquerda dela. Joelhos dobrados, mãos à frente,
// os pés abrem e fecham sem cruzar: com a esquerda apoiada o corpo passa por cima dela e a direita
// vem para junto (0 → 0,5); com a direita apoiada, a esquerda abre para o lado (0,5 → 1). O pé fica
// paralelo ao chão (o giro do pé desfaz a abertura da coxa). Para a direita é o espelho.
const guardTop: Pose = {
  spine: [7, 0, 0],
  chest: [3, 0, 0],
  head: [-9, 0, 0],
  upperArm_L: [-10, 0, 16],
  forearm_L: [-78, 0, 0],
  upperArm_R: [-6, 0, -14],
  forearm_R: [-62, 0, 0],
};
const guardLeg = (out: number, lift = 0): [Rot, Rot, Rot] => [
  [-14 - lift, 0, out],
  [26 + lift * 2, 0, 0],
  [-12 - lift, 0, -out],
];
const guardPose = (left: [Rot, Rot, Rot], right: [Rot, Rot, Rot], over: Pose = {}): Pose => ({
  ...guardTop,
  thigh_L: left[0],
  shin_L: left[1],
  foot_L: left[2],
  thigh_R: right[0],
  shin_R: right[1],
  foot_R: right[2],
  ...over,
});
const strafeLeft: Pose[] = [
  // aberto: os dois pés no chão, bem separados
  guardPose(guardLeg(28), guardLeg(-28)),
  // a direita sai do chão e vem para junto; o quadril cai do lado dela
  guardPose(guardLeg(16), guardLeg(-12, 20), { hips: [0, 0, 4], spine: [7, 0, -3] }),
  // fechado: os pés juntos embaixo do corpo
  guardPose(guardLeg(3), guardLeg(-3)),
  // a esquerda sai do chão e abre para o lado
  guardPose(guardLeg(18, 20), guardLeg(-16), { hips: [0, 0, -4], spine: [7, 0, 3] }),
];
const STRAFE_PHASES = [0, 0.27, 0.5, 0.77];

// Trote (4,5 m/s): já tem fase de voo (hipsY é o quanto o corpo sai do chão)
const jogHalf: Pose[] = [
  {
    // contato: esquerda pousa pouco à frente do corpo, joelho já dobrado
    hips: [4, -6, 0],
    spine: [8, 3, 0],
    chest: [0, 10, 0],
    head: [-8, -7, 0],
    thigh_L: [-28, 0, 2],
    shin_L: [22, 0, 0],
    foot_L: [-2, 0, 0],
    thigh_R: [14, 0, -2],
    shin_R: [80, 0, 0],
    foot_R: [15, 0, 0],
    upperArm_L: [30, 0, 8],
    forearm_L: [-70, 0, 0],
    upperArm_R: [-32, 0, -8],
    forearm_R: [-80, 0, 0],
  },
  {
    // descida: corpo passa por cima do pé, perna amortece
    hipsX: 0.01,
    hips: [4, -3, 2],
    spine: [9, 1, -2],
    chest: [0, 5, 0],
    head: [-8, -3, 0],
    thigh_L: [-6, 0, 0],
    shin_L: [34, 0, 0],
    foot_L: [-32, 0, 0],
    thigh_R: [-10, 0, -2],
    shin_R: [95, 0, 0],
    foot_R: [10, 0, 0],
    upperArm_L: [12, 0, 8],
    forearm_L: [-74, 0, 0],
    upperArm_R: [-12, 0, -8],
    forearm_R: [-78, 0, 0],
  },
  {
    // impulso: esquerda estende para trás, joelho direito sobe
    hips: [4, 2, 1],
    spine: [8, -1, -1],
    chest: [0, -5, 0],
    head: [-8, 4, 0],
    thigh_L: [24, 0, 2],
    shin_L: [10, 0, 0],
    foot_L: [28, 0, 0],
    thigh_R: [-44, 0, -2],
    shin_R: [70, 0, 0],
    foot_R: [0, 0, 0],
    upperArm_L: [-22, 0, 8],
    forearm_L: [-80, 0, 0],
    upperArm_R: [22, 0, -8],
    forearm_R: [-72, 0, 0],
  },
  {
    // voo: os dois pés no ar
    hipsY: 0.05,
    hips: [4, 5, 0],
    spine: [8, -2, 0],
    chest: [0, -8, 0],
    head: [-8, 6, 0],
    thigh_L: [24, 0, 2],
    shin_L: [55, 0, 0],
    foot_L: [20, 0, 0],
    thigh_R: [-36, 0, -2],
    shin_R: [40, 0, 0],
    foot_R: [-4, 0, 0],
    upperArm_L: [-30, 0, 8],
    forearm_L: [-80, 0, 0],
    upperArm_R: [28, 0, -8],
    forearm_R: [-70, 0, 0],
  },
];

// Corrida (8 m/s): tronco inclinado, passada longa, voo maior
const runHalf: Pose[] = [
  {
    hips: [8, -8, 0],
    spine: [12, 4, 0],
    chest: [2, 14, 0],
    head: [-16, -10, 0],
    thigh_L: [-38, 0, 2],
    shin_L: [30, 0, 0],
    foot_L: [0, 0, 0],
    thigh_R: [20, 0, -2],
    shin_R: [105, 0, 0],
    foot_R: [20, 0, 0],
    upperArm_L: [45, 0, 10],
    forearm_L: [-75, 0, 0],
    upperArm_R: [-50, 0, -10],
    forearm_R: [-95, 0, 0],
  },
  {
    hipsX: 0.01,
    hips: [8, -4, 3],
    spine: [13, 2, -3],
    chest: [2, 6, 0],
    head: [-16, -4, 0],
    thigh_L: [-8, 0, -1],
    shin_L: [34, 0, 0],
    foot_L: [-34, 0, 0],
    thigh_R: [-12, 0, -2],
    shin_R: [115, 0, 0],
    foot_R: [10, 0, 0],
    upperArm_L: [15, 0, 10],
    forearm_L: [-80, 0, 0],
    upperArm_R: [-15, 0, -10],
    forearm_R: [-90, 0, 0],
  },
  {
    hips: [8, 3, 1],
    spine: [12, -2, -1],
    chest: [2, -7, 0],
    head: [-16, 5, 0],
    thigh_L: [24, 0, 2],
    shin_L: [12, 0, 0],
    foot_L: [24, 0, 0],
    thigh_R: [-62, 0, -2],
    shin_R: [85, 0, 0],
    foot_R: [0, 0, 0],
    upperArm_L: [-35, 0, 10],
    forearm_L: [-92, 0, 0],
    upperArm_R: [32, 0, -10],
    forearm_R: [-78, 0, 0],
  },
  {
    hipsY: 0.07,
    hips: [8, 7, 0],
    spine: [12, -3, 0],
    chest: [2, -12, 0],
    head: [-16, 8, 0],
    thigh_L: [32, 0, 2],
    shin_L: [70, 0, 0],
    foot_L: [25, 0, 0],
    thigh_R: [-52, 0, -2],
    shin_R: [45, 0, 0],
    foot_R: [-5, 0, 0],
    upperArm_L: [-46, 0, 10],
    forearm_L: [-95, 0, 0],
    upperArm_R: [42, 0, -10],
    forearm_R: [-76, 0, 0],
  },
];

const crouchA: Pose = {
  hipsY: -0.38,
  hipsZ: -0.1,
  spine: [28, 0, 0],
  chest: [6, 0, 0],
  neck: [-14, 0, 0],
  head: [-18, 0, 0],
  thigh_L: [-78, 0, 10],
  thigh_R: [-78, 0, -10],
  shin_L: [112, 0, 0],
  shin_R: [112, 0, 0],
  foot_L: [-34, 0, 0],
  foot_R: [-34, 0, 0],
  upperArm_L: [-25, 0, 12],
  upperArm_R: [-20, 0, -12],
  forearm_L: [-50, 0, 0],
  forearm_R: [-45, 0, 0],
};
const crouchB = with_(crouchA, { hipsY: -0.385, spine: [30, 0, 0], head: [-19, 0, 0] });

// Nos ciclos apoiados no chão a altura sai do apoio do pé: hipsY volta a zero
const crouchStep = with_(crouchA, {
  hipsY: 0,
  hips: [0, -5, 0],
  chest: [6, 6, 0],
  thigh_L: [-88, 0, 10],
  shin_L: [112, 0, 0],
  foot_L: [-24, 0, 0],
  thigh_R: [-62, 0, -10],
  shin_R: [115, 0, 0],
  foot_R: [-50, 0, 0],
  upperArm_L: [-15, 0, 12],
  upperArm_R: [-30, 0, -12],
});
const crouchPass = with_(crouchA, {
  hipsY: 0,
  hipsX: 0.015,
  hips: [0, 0, 2],
  thigh_L: [-75, 0, 10],
  shin_L: [112, 0, 0],
  thigh_R: [-85, 0, -10],
  shin_R: [125, 0, 0],
  foot_R: [-40, 0, 0],
});

const jumpA: Pose = {
  spine: [-4, 0, 0],
  head: [-6, 0, 0],
  thigh_L: [-55, 0, 4],
  shin_L: [80, 0, 0],
  foot_L: [20, 0, 0],
  thigh_R: [10, 0, -4],
  shin_R: [25, 0, 0],
  foot_R: [15, 0, 0],
  upperArm_L: [-20, 0, 35],
  upperArm_R: [-20, 0, -35],
  forearm_L: [-30, 0, 0],
  forearm_R: [-30, 0, 0],
};
const jumpB = with_(jumpA, { upperArm_L: [-25, 0, 40], upperArm_R: [-25, 0, -40], thigh_L: [-58, 0, 4] });

// Impulso: pernas esticadas empurrando o chão, braços subindo. Emenda na pose de subida.
const jumpPush: Pose = {
  spine: [-6, 0, 0],
  chest: [-4, 0, 0],
  head: [-4, 0, 0],
  thigh_L: [6, 0, 3],
  shin_L: [8, 0, 0],
  foot_L: [36, 0, 0],
  thigh_R: [14, 0, -3],
  shin_R: [14, 0, 0],
  foot_R: [40, 0, 0],
  upperArm_L: [-42, 0, 20],
  upperArm_R: [-34, 0, -20],
  forearm_L: [-65, 0, 0],
  forearm_R: [-60, 0, 0],
};

const fallA: Pose = {
  spine: [6, 0, 0],
  head: [-8, 0, 0],
  thigh_L: [-25, 0, 6],
  shin_L: [35, 0, 0],
  thigh_R: [-5, 0, -6],
  shin_R: [45, 0, 0],
  foot_L: [10, 0, 0],
  foot_R: [10, 0, 0],
  upperArm_L: [-10, 0, 55],
  upperArm_R: [-10, 0, -55],
  forearm_L: [-25, 0, 0],
  forearm_R: [-25, 0, 0],
};
const fallB = with_(fallA, {
  thigh_L: [-10, 0, 6],
  thigh_R: [-22, 0, -6],
  upperArm_L: [-14, 0, 62],
  upperArm_R: [-6, 0, -50],
});

const fallC = with_(fallA, {
  spine: [8, 0, 0],
  thigh_L: [-20, 0, 8],
  thigh_R: [-12, 0, -8],
  upperArm_L: [-6, 0, 58],
  upperArm_R: [-14, 0, -60],
  forearm_L: [-32, 0, 0],
});

const landDeep: Pose = {
  hipsY: -0.24,
  spine: [22, 0, 0],
  head: [-14, 0, 0],
  thigh_L: [-55, 0, 6],
  shin_L: [95, 0, 0],
  foot_L: [-35, 0, 0],
  thigh_R: [-50, 0, -6],
  shin_R: [90, 0, 0],
  foot_R: [-35, 0, 0],
  upperArm_L: [-15, 0, 25],
  upperArm_R: [-15, 0, -25],
  forearm_L: [-40, 0, 0],
  forearm_R: [-40, 0, 0],
};

// Volta do pouso: já quase em pé, braços ainda abertos
const landRise = with_(idleA, {
  hipsY: -0.07,
  spine: [8, 0, 0],
  head: [-5, 0, 0],
  thigh_L: [-20, 0, 5],
  shin_L: [36, 0, 0],
  foot_L: [-16, 0, 0],
  thigh_R: [-18, 0, -5],
  shin_R: [34, 0, 0],
  foot_R: [-16, 0, 0],
  upperArm_L: [-4, 0, 16],
  upperArm_R: [-4, 0, -16],
  forearm_L: [-25, 0, 0],
  forearm_R: [-25, 0, 0],
});
// Pouso em movimento: amortece com uma perna à frente e segue
const landRunDip: Pose = {
  hipsY: -0.14,
  hips: [6, 0, 0],
  spine: [16, 0, 0],
  head: [-14, 0, 0],
  thigh_L: [-48, 0, 4],
  shin_L: [70, 0, 0],
  foot_L: [-22, 0, 0],
  thigh_R: [-8, 0, -4],
  shin_R: [62, 0, 0],
  foot_R: [-10, 0, 0],
  upperArm_L: [20, 0, 18],
  upperArm_R: [-25, 0, -18],
  forearm_L: [-50, 0, 0],
  forearm_R: [-60, 0, 0],
};

// Rolamento para a frente: os quadris dão a volta inteira (x de 0 a 360) enquanto o corpo se fecha
// numa bola. hipsY mantém a bola rolando no chão; a física leva a cápsula para a frente.
const TUCK: Pose = {
  spine: [38, 0, 0],
  chest: [28, 0, 0],
  neck: [22, 0, 0],
  head: [28, 0, 0],
  thigh_L: [-125, 0, 8],
  thigh_R: [-118, 0, -8],
  shin_L: [132, 0, 0],
  shin_R: [128, 0, 0],
  foot_L: [10, 0, 0],
  foot_R: [10, 0, 0],
  upperArm_L: [-60, 0, 16],
  upperArm_R: [-55, 0, -16],
  forearm_L: [-105, 0, 0],
  forearm_R: [-100, 0, 0],
};
const rollDive: Pose = {
  // mergulho: joelhos dobram, mãos vão ao chão
  hipsY: -0.2,
  hipsZ: 0.08,
  hips: [50, 0, 0],
  spine: [26, 0, 0],
  chest: [16, 0, 0],
  neck: [14, 0, 0],
  head: [18, 0, 0],
  thigh_L: [-112, 0, 6],
  thigh_R: [-84, 0, -6],
  shin_L: [108, 0, 0],
  shin_R: [92, 0, 0],
  foot_L: [-18, 0, 0],
  foot_R: [14, 0, 0],
  upperArm_L: [-78, 0, 8],
  upperArm_R: [-70, 0, -8],
  forearm_L: [-40, 0, 0],
  forearm_R: [-45, 0, 0],
};
const rollOver = with_(TUCK, {
  // ombros no chão, mãos ainda apoiando
  hipsY: -0.44,
  hipsZ: 0.1,
  hips: [125, 0, 0],
  upperArm_L: [-100, 0, 12],
  upperArm_R: [-92, 0, -12],
  forearm_L: [-70, 0, 0],
  forearm_R: [-70, 0, 0],
});
const rollBack = with_(TUCK, { hipsY: -0.66, hips: [205, 0, 0] }); // de costas no chão
const rollUp = with_(TUCK, {
  // sentada, os pés chegam ao chão e os braços soltam
  hipsY: -0.64,
  hipsZ: -0.06,
  hips: [290, 0, 0],
  head: [16, 0, 0],
  upperArm_L: [-40, 0, 14],
  upperArm_R: [-36, 0, -14],
  forearm_L: [-70, 0, 0],
  forearm_R: [-70, 0, 0],
});
const rollSquat: Pose = {
  // de cócoras, já de frente: o peso passa para os pés
  hipsY: -0.42,
  hipsZ: -0.08,
  hips: [360, 0, 0],
  spine: [30, 0, 0],
  chest: [8, 0, 0],
  neck: [-10, 0, 0],
  head: [-12, 0, 0],
  thigh_L: [-84, 0, 8],
  thigh_R: [-70, 0, -8],
  shin_L: [112, 0, 0],
  shin_R: [108, 0, 0],
  foot_L: [-30, 0, 0],
  foot_R: [-36, 0, 0],
  upperArm_L: [-20, 0, 14],
  upperArm_R: [10, 0, -14],
  forearm_L: [-55, 0, 0],
  forearm_R: [-45, 0, 0],
};
const rollRise: Pose = {
  // levantando; o resto da subida é o fade para o chão
  hipsY: -0.26,
  hips: [360, 0, 0],
  spine: [16, 0, 0],
  head: [-8, 0, 0],
  thigh_L: [-58, 0, 5],
  thigh_R: [-48, 0, -5],
  shin_L: [86, 0, 0],
  shin_R: [80, 0, 0],
  foot_L: [-28, 0, 0],
  foot_R: [-32, 0, 0],
  upperArm_L: [-6, 0, 12],
  upperArm_R: [8, 0, -12],
  forearm_L: [-35, 0, 0],
  forearm_R: [-30, 0, 0],
};

// Mortal no ar: só o corpo fechado; a volta em si é o animador que dá, girando o corpo inteiro
const flipTuck = with_(TUCK, {
  spine: [30, 0, 0],
  chest: [22, 0, 0],
  neck: [14, 0, 0],
  head: [18, 0, 0],
  upperArm_L: [-52, 0, 20],
  upperArm_R: [-48, 0, -20],
  forearm_L: [-95, 0, 0],
  forearm_R: [-92, 0, 0],
});
const flipTuckB = with_(flipTuck, { thigh_L: [-118, 0, 8], thigh_R: [-124, 0, -8], spine: [33, 0, 0] });

// Golpes. A lâmina fica na mão direita e sai do punho para a frente; o pulso (hand_R x) a deita
// na direção do braço. O corte vem do giro do tronco (y) e do braço abrindo e fechando (z).
// Base: pé esquerdo à frente, joelhos soltos, mão esquerda em guarda.
const STANCE: Pose = {
  hipsY: -0.07,
  thigh_L: [-24, 0, 6],
  shin_L: [30, 0, 0],
  foot_L: [-6, 0, 0],
  thigh_R: [14, 0, -8],
  shin_R: [22, 0, 0],
  foot_R: [-8, 0, 0],
  upperArm_L: [-28, 0, 16],
  forearm_L: [-95, 0, 0],
  hand_R: [70, 0, 0],
};
// 1: corte horizontal da direita para a esquerda
const slash1Ready = with_(STANCE, {
  hips: [0, -8, 0],
  spine: [6, -8, 0],
  chest: [0, -10, 0],
  head: [-4, 22, 0],
  upperArm_R: [-45, 0, -40],
  forearm_R: [-60, 0, 0],
});
const slash1Windup = with_(STANCE, {
  hips: [0, -14, 0],
  spine: [4, -16, 0],
  chest: [0, -24, 0],
  head: [-4, 48, 0],
  upperArm_R: [-70, 0, -78],
  forearm_R: [-22, 0, 0],
  upperArm_L: [-40, 0, 10],
});
const slash1Cut = with_(STANCE, {
  hipsY: -0.1,
  hips: [0, 4, 0],
  spine: [10, 6, 0],
  chest: [0, 12, 0],
  head: [-6, -18, 0],
  upperArm_R: [-82, 0, -12],
  forearm_R: [-12, 0, 0],
  upperArm_L: [-10, 0, 22],
});
const slash1Follow = with_(STANCE, {
  hipsY: -0.1,
  hips: [0, 12, 0],
  spine: [10, 14, 0],
  chest: [0, 24, 0],
  head: [-6, -44, 0],
  upperArm_R: [-78, 0, 40],
  forearm_R: [-18, 0, 0],
  upperArm_L: [10, 0, 24],
  forearm_L: [-70, 0, 0],
});
const slash1Recover = with_(STANCE, {
  hips: [0, 6, 0],
  spine: [6, 8, 0],
  chest: [0, 12, 0],
  head: [-4, -24, 0],
  upperArm_R: [-55, 0, 22],
  forearm_R: [-55, 0, 0],
});
// 2: volta de revés, da esquerda para a direita
const slash2Windup = with_(STANCE, {
  hipsY: -0.09,
  hips: [0, 14, 0],
  spine: [8, 16, 0],
  chest: [0, 28, 0],
  head: [-6, -50, 0],
  upperArm_R: [-84, 0, 48],
  forearm_R: [-24, 0, 0],
  upperArm_L: [6, 0, 22],
  forearm_L: [-60, 0, 0],
});
const slash2Cut = with_(STANCE, {
  hipsY: -0.1,
  hips: [0, -2, 0],
  spine: [10, -4, 0],
  chest: [0, -8, 0],
  head: [-6, 10, 0],
  upperArm_R: [-84, 0, -20],
  forearm_R: [-10, 0, 0],
  upperArm_L: [-30, 0, 14],
});
const slash2Follow = with_(STANCE, {
  hipsY: -0.1,
  hips: [0, -12, 0],
  spine: [8, -14, 0],
  chest: [0, -24, 0],
  head: [-6, 46, 0],
  upperArm_R: [-70, 0, -80],
  forearm_R: [-14, 0, 0],
  upperArm_L: [-42, 0, 10],
});
const slash2Recover = with_(STANCE, {
  hips: [0, -6, 0],
  spine: [6, -8, 0],
  chest: [0, -12, 0],
  head: [-4, 24, 0],
  upperArm_R: [-50, 0, -50],
  forearm_R: [-50, 0, 0],
});
// 3: kesa-giri com uma mão: a lâmina sobe só até acima do ombro direito (a mão esquerda fica baixa,
// à frente, equilibrando), o quadril gira para a direita, e o corte desce na diagonal até o quadril
// esquerdo com um passo longo da perna esquerda; o tronco acompanha e a recuperação volta de frente
const kesaWind = with_(STANCE, {
  hipsY: -0.06,
  hips: [0, -16, 0],
  spine: [-4, -10, 0],
  chest: [-4, -14, 0],
  head: [-4, 26, 0],
  thigh_R: [16, 0, -8],
  upperArm_R: [-125, 0, -38],
  forearm_R: [-95, 0, 0],
  hand_R: [40, 0, 0],
  upperArm_L: [-46, 0, 4],
  forearm_L: [-70, 0, -20],
});
const kesaCut = with_(STANCE, {
  hipsY: -0.15,
  hips: [0, 10, 0],
  spine: [16, 8, -6],
  chest: [6, 14, 0],
  head: [-12, -18, 0],
  thigh_L: [-46, 0, 8],
  shin_L: [56, 0, 0],
  foot_L: [-10, 0, 0],
  thigh_R: [26, 0, -8],
  shin_R: [26, 0, 0],
  foot_R: [-24, 0, 0],
  upperArm_R: [-78, 0, 6],
  forearm_R: [-10, 0, 0],
  hand_R: [56, 0, 0],
  upperArm_L: [-20, 0, 18],
  forearm_L: [-60, 0, 0],
});
const kesaFollow = with_(kesaCut, {
  hipsY: -0.17,
  hips: [0, 18, 0],
  spine: [22, 14, -8],
  chest: [8, 22, 0],
  head: [-16, -30, 0],
  upperArm_R: [-36, 0, 38],
  forearm_R: [-16, 0, 0],
  hand_R: [40, 0, 0],
  upperArm_L: [16, 0, 22],
  forearm_L: [-50, 0, 0],
});
const kesaRecover = with_(STANCE, {
  hipsY: -0.08,
  hips: [0, 4, 0],
  spine: [8, 2, 0],
  head: [-6, -4, 0],
  thigh_L: [-30, 0, 6],
  shin_L: [36, 0, 0],
  upperArm_R: [-34, 0, -12],
  forearm_R: [-44, 0, 0],
  hand_R: [64, 0, 0],
});

// Correndo: a lâmina vem baixa, atrás, e corta na horizontal num avanço fundo; termina onde o 2º
// golpe começa (o fim do 1º), para emendar
const dashReady = with_(STANCE, {
  hipsY: -0.08,
  spine: [22, 0, 0],
  chest: [6, -10, 0],
  head: [-16, 10, 0],
  thigh_L: [-40, 0, 6],
  shin_L: [50, 0, 0],
  foot_L: [-10, 0, 0],
  thigh_R: [30, 0, -8],
  shin_R: [60, 0, 0],
  foot_R: [-30, 0, 0],
  upperArm_R: [28, 0, -34],
  forearm_R: [-40, 0, 0],
  upperArm_L: [-40, 0, 10],
  forearm_L: [-80, 0, 0],
});
const dashCut = with_(STANCE, {
  hipsY: -0.18,
  hips: [0, 6, 0],
  spine: [20, 8, 0],
  chest: [4, 14, 0],
  head: [-14, -16, 0],
  thigh_L: [-55, 0, 6],
  shin_L: [62, 0, 0],
  foot_L: [-6, 0, 0],
  thigh_R: [34, 0, -8],
  shin_R: [30, 0, 0],
  foot_R: [-40, 0, 0],
  upperArm_R: [-84, 0, -6],
  forearm_R: [-10, 0, 0],
  upperArm_L: [0, 0, 24],
  forearm_L: [-60, 0, 0],
});
const dashFollow = with_(slash1Follow, { hipsY: -0.16, thigh_L: [-48, 0, 6], shin_L: [56, 0, 0], thigh_R: [28, 0, -8], shin_R: [30, 0, 0], spine: [16, 14, 0] });

// Giro: enrola o corpo para a direita, gira uma volta inteira com a lâmina na horizontal e o braço
// estendido, e para de frente (o quadril dá a volta: 360° é a mesma pose de 0°)
const spinWind = with_(STANCE, {
  hipsY: -0.1,
  hips: [0, -40, 0],
  spine: [8, -14, 0],
  chest: [0, -20, 0],
  head: [-6, 50, 0],
  upperArm_R: [-70, 0, -60],
  forearm_R: [-30, 0, 0],
  upperArm_L: [-30, 0, 20],
  forearm_L: [-80, 0, 0],
});
const spinOut: Pose = {
  ...spinWind,
  hipsY: -0.06,
  spine: [6, 0, 0],
  chest: [0, 6, 0],
  head: [-6, -10, 0],
  upperArm_R: [-82, 0, -72],
  forearm_R: [-6, 0, 0],
  upperArm_L: [-10, 0, 40],
  forearm_L: [-40, 0, 0],
};
const spinA = with_(spinOut, { hips: [0, 120, 0] });
const spinB = with_(spinOut, { hips: [0, 250, 0] });
const spinEnd = with_(STANCE, { hipsY: -0.08, hips: [0, 360, 0], spine: [8, 6, 0], upperArm_R: [-60, 0, 30], forearm_R: [-30, 0, 0], head: [-6, -10, 0] });

// Saindo do rolamento: agachada, lâmina baixa atrás; levanta cortando de baixo para cima
const riseLow = with_(crouchA, {
  upperArm_R: [30, 0, -24],
  forearm_R: [-20, 0, 0],
  hand_R: [70, 0, 0],
  upperArm_L: [-40, 0, 14],
  forearm_L: [-70, 0, 0],
  head: [-20, 0, 0],
});
const riseCut = with_(STANCE, {
  hipsY: -0.1,
  spine: [-6, 0, 0],
  chest: [-8, 0, 0],
  head: [-14, 0, 0],
  thigh_L: [-20, 0, 6],
  shin_L: [24, 0, 0],
  upperArm_R: [-118, 0, -12],
  forearm_R: [-10, 0, 0],
  hand_R: [50, 0, 0],
  upperArm_L: [-10, 0, 24],
  forearm_L: [-60, 0, 0],
});
const riseFollow = with_(riseCut, { spine: [-10, 0, 0], head: [-18, 0, 0], upperArm_R: [-158, 0, -4], forearm_R: [-20, 0, 0] });

// Rasteira, agachada: a mão esquerda no chão, a lâmina rente ao chão da direita para a esquerda
const sweepWind = with_(crouchA, {
  spine: [38, -12, 0],
  chest: [8, -24, 0],
  head: [-12, 20, 0],
  upperArm_R: [-36, 0, -72],
  forearm_R: [-12, 0, 0],
  hand_R: [60, 0, 0],
  upperArm_L: [-52, 0, 18],
  forearm_L: [-10, 0, 0],
});
const sweepCut = with_(sweepWind, { spine: [40, 4, 0], chest: [8, 8, 0], head: [-14, -4, 0], upperArm_R: [-48, 0, -6], forearm_R: [-6, 0, 0] });
const sweepFollow = with_(sweepWind, { spine: [38, 14, 0], chest: [8, 26, 0], head: [-12, -24, 0], upperArm_R: [-44, 0, 50], forearm_R: [-10, 0, 0] });
// Fim da primeira rasteira (o braço do lado esquerdo, mais solto): a segunda começa daqui
const sweepRest = with_(sweepFollow, { spine: [34, 8, 0], chest: [8, 16, 0], upperArm_R: [-36, 0, 40], forearm_R: [-24, 0, 0] });

// No ar: as pernas encolhidas; o primeiro corte da direita para a esquerda, o segundo de revés com o
// corpo girando junto
const AIR_LEGS: Pose = {
  thigh_L: [-62, 0, 6],
  shin_L: [92, 0, 0],
  foot_L: [20, 0, 0],
  thigh_R: [-36, 0, -6],
  shin_R: [78, 0, 0],
  foot_R: [16, 0, 0],
};
const airWind = with_(AIR_LEGS, {
  hips: [0, -12, 0],
  spine: [6, -12, 0],
  chest: [0, -20, 0],
  head: [-6, 30, 0],
  upperArm_R: [-74, 0, -76],
  forearm_R: [-24, 0, 0],
  hand_R: [70, 0, 0],
  upperArm_L: [-40, 0, 24],
  forearm_L: [-70, 0, 0],
});
const airCut = with_(airWind, { hips: [0, 6, 0], spine: [10, 8, 0], chest: [0, 14, 0], head: [-8, -14, 0], upperArm_R: [-84, 0, -8], forearm_R: [-10, 0, 0], upperArm_L: [-6, 0, 30] });
const airFollow = with_(airWind, { hips: [0, 14, 0], spine: [10, 14, 0], chest: [0, 26, 0], head: [-8, -40, 0], upperArm_R: [-76, 0, 44], forearm_R: [-18, 0, 0], upperArm_L: [14, 0, 26], forearm_L: [-60, 0, 0] });
const airBackCut = with_(airWind, { hips: [0, -8, 0], spine: [8, -8, 0], chest: [0, -12, 0], head: [-8, 16, 0], upperArm_R: [-86, 0, -22], forearm_R: [-10, 0, 0], upperArm_L: [-30, 0, 20] });
const airBackFollow = with_(airWind, { hips: [0, -20, 0], spine: [8, -16, 0], chest: [0, -26, 0], head: [-8, 40, 0], upperArm_R: [-70, 0, -84], forearm_R: [-14, 0, 0], upperArm_L: [-44, 0, 14] });
const airRest = with_(AIR_LEGS, { spine: [4, 0, 0], head: [-6, 0, 0], upperArm_R: [-40, 0, -24], forearm_R: [-50, 0, 0], hand_R: [70, 0, 0], upperArm_L: [-30, 0, 24], forearm_L: [-60, 0, 0] });

// Mergulho: ergue a lâmina com a ponta para baixo, desce de pernas encolhidas com ela entre os pés e,
// no chão, agachada com a lâmina cravada; depois levanta
const plungeRaise = with_(AIR_LEGS, {
  spine: [-6, 0, 0],
  head: [8, 0, 0],
  upperArm_R: [-150, 0, -10],
  forearm_R: [-40, 0, 0],
  hand_R: [150, 0, 0],
  upperArm_L: [-60, 0, 30],
  forearm_L: [-40, 0, 0],
});
const plungeDive = with_(AIR_LEGS, {
  hipsY: -0.18,
  spine: [18, 0, 0],
  chest: [6, 0, 0],
  head: [18, 0, 0],
  thigh_L: [-50, 0, 10],
  thigh_R: [-50, 0, -10],
  shin_L: [80, 0, 0],
  shin_R: [80, 0, 0],
  upperArm_R: [-30, 0, -8],
  forearm_R: [-20, 0, 0],
  hand_R: [140, 0, 0],
  upperArm_L: [-30, 0, 40],
  forearm_L: [-30, 0, 0],
});
const plungeImpact = with_(crouchA, {
  spine: [36, 0, 0],
  head: [6, 0, 0],
  upperArm_R: [-34, 0, -6],
  forearm_R: [-16, 0, 0],
  hand_R: [140, 0, 0],
  upperArm_L: [-20, 0, 50],
  forearm_L: [-20, 0, 0],
});

// Contra-golpe (depois de um aparo ou esquiva perfeita): um passo largo com a perna esquerda, a
// lâmina recolhida baixa junto do quadril direito com a ponta já para a frente, e a estocada sobe
// dali até a altura do peito do outro, o corpo levantando junto. O acerto é perto de 0,4
const riposteReady = with_(STANCE, {
  spine: [8, -4, 0],
  chest: [2, -4, 0],
  head: [-8, 4, 0],
  upperArm_R: [8, 0, -22],
  forearm_R: [-84, 0, 0],
  hand_R: [36, 0, 0],
});
const riposteCoil = with_(STANCE, {
  hipsY: -0.2,
  hips: [0, -10, 0],
  spine: [20, -6, 0],
  chest: [4, -8, 0],
  head: [-18, 12, 0],
  thigh_L: [-58, 0, 8],
  shin_L: [64, 0, 0],
  foot_L: [-8, 0, 0],
  thigh_R: [32, 0, -8],
  shin_R: [34, 0, 0],
  foot_R: [-34, 0, 0],
  upperArm_R: [-6, 0, -26],
  forearm_R: [-84, 0, 0],
  hand_R: [24, 0, 0],
  upperArm_L: [-52, 0, 18],
  forearm_L: [-40, 0, 0],
});
const riposteThrust = with_(riposteCoil, {
  hipsY: -0.15,
  hips: [0, 4, 0],
  spine: [12, 4, 0],
  chest: [0, 4, 0],
  head: [-12, -4, 0],
  thigh_L: [-52, 0, 8],
  shin_L: [56, 0, 0],
  thigh_R: [30, 0, -8],
  shin_R: [24, 0, 0],
  foot_R: [-26, 0, 0],
  upperArm_R: [-108, 0, -12],
  forearm_R: [-4, 0, 0],
  hand_R: [74, 0, 0],
  upperArm_L: [12, 0, 26],
  forearm_L: [-64, 0, 0],
});
const riposteFollow = with_(riposteThrust, {
  hipsY: -0.12,
  spine: [6, 4, 0],
  chest: [-2, 4, 0],
  head: [-16, -4, 0],
  upperArm_R: [-122, 0, -10],
  hand_R: [90, 0, 0],
});
const riposteRecover = with_(STANCE, {
  hipsY: -0.09,
  spine: [8, 2, 0],
  head: [-6, -2, 0],
  thigh_L: [-34, 0, 6],
  shin_L: [40, 0, 0],
  upperArm_R: [-44, 0, -14],
  forearm_R: [-46, 0, 0],
  hand_R: [66, 0, 0],
});

/**
 * Os pés ficam apontados para a frente enquanto o quadril gira no golpe: as coxas giram ao contrário
 * do quadril (o pé não "patina" girando junto).
 */
function feetForward(p: Pose): Pose {
  const twist = -(p.hips?.[1] ?? 0) * 0.8;
  const out: Pose = { ...p };
  for (const bone of ['thigh_L', 'thigh_R'] as const) {
    const r = p[bone] ?? [0, 0, 0];
    out[bone] = [r[0], r[1] + twist, r[2]];
  }
  return out;
}

// Pendurada: braços para cima e para a frente (mãos na quina), corpo levemente para a parede
const hangA: Pose = {
  spine: [4, 0, 0],
  head: [-20, 0, 0],
  upperArm_L: [-145, 0, -6],
  upperArm_R: [-145, 0, 6],
  forearm_L: [-8, 0, 0],
  forearm_R: [-8, 0, 0],
  thigh_L: [8, 0, 3],
  shin_L: [18, 0, 0],
  thigh_R: [2, 0, -3],
  shin_R: [25, 0, 0],
  foot_L: [25, 0, 0],
  foot_R: [25, 0, 0],
};
const hangB = with_(hangA, { chest: [0, 0, 2], thigh_L: [2, 0, 3], thigh_R: [8, 0, -3] });
const hangC = with_(hangA, { chest: [0, 0, -2], head: [-18, 4, 0], thigh_L: [10, 0, 3], thigh_R: [0, 0, -3] });
const shimmyReach = with_(hangA, {
  chest: [0, 0, -3],
  upperArm_L: [-145, 0, 14],
  upperArm_R: [-145, 0, 2],
  thigh_L: [4, 0, 10],
  thigh_R: [6, 0, -2],
});

// Subir a borda: puxar, empurrar com um joelho em cima, pisar, ficar em pé
const climbPull: Pose = {
  spine: [18, 0, 0],
  head: [-10, 0, 0],
  upperArm_L: [-80, 0, -4],
  upperArm_R: [-80, 0, 4],
  forearm_L: [-70, 0, 0],
  forearm_R: [-70, 0, 0],
  thigh_L: [-30, 0, 3],
  shin_L: [50, 0, 0],
  thigh_R: [0, 0, -3],
  shin_R: [30, 0, 0],
};
const climbPush: Pose = {
  spine: [35, 0, 0],
  head: [-25, 0, 0],
  upperArm_L: [10, 0, -6],
  upperArm_R: [10, 0, 6],
  forearm_L: [-10, 0, 0],
  forearm_R: [-10, 0, 0],
  thigh_L: [-95, 0, 4],
  shin_L: [110, 0, 0],
  thigh_R: [15, 0, -3],
  shin_R: [40, 0, 0],
};
const climbStep: Pose = {
  hipsY: -0.15,
  spine: [20, 0, 0],
  head: [-12, 0, 0],
  thigh_L: [-55, 0, 4],
  shin_L: [85, 0, 0],
  thigh_R: [-10, 0, -3],
  shin_R: [60, 0, 0],
  upperArm_L: [5, 0, 10],
  upperArm_R: [5, 0, -10],
  forearm_L: [-20, 0, 0],
  forearm_R: [-20, 0, 0],
};

// Sentada no chão diante da fogueira (tela de início): joelhos erguidos, braços em volta das
// canelas, o corpo curvado para o fogo. Os quadris ficam para trás (hipsZ) e os pés, onde ela
// pisa quando está de pé: assim, ao levantar, o corpo vem para cima dos pés e eles não deslizam.
const sitA: Pose = {
  hipsY: -0.75,
  hipsZ: -0.36,
  hips: [-8, 0, 0],
  spine: [20, 0, 0],
  chest: [12, 0, 0],
  neck: [-6, 0, 0],
  head: [-6, 0, 0],
  thigh_L: [-128, 0, 7],
  thigh_R: [-136, 0, -9],
  shin_L: [108, 0, 0],
  shin_R: [118, 0, 0],
  foot_L: [28, 0, 0],
  foot_R: [26, 0, 0],
  upperArm_L: [-66, 0, 4],
  upperArm_R: [-70, 0, -6],
  forearm_L: [-28, 0, -34],
  forearm_R: [-22, 0, 38],
};
const sitB = with_(sitA, { hipsY: -0.752, spine: [22, 0, 0], chest: [9, 0, 0], head: [-4, 0, 0], upperArm_L: [-64, 0, 4], upperArm_R: [-68, 0, -6] });
// ---- gestos sentada ----
// A lâmina sai da mão direita para a frente da mão: com o antebraço apontando para a frente, ela
// fica de pé. Girar o antebraço no próprio eixo (y) deita a lâmina de lado.

// Mão direita desce ao quadril para pegar a lâmina (ela aparece aqui)
const sitReach = with_(sitA, {
  spine: [18, -6, 0],
  head: [-2, -14, 0],
  upperArm_R: [6, 0, -16],
  forearm_R: [-42, 0, 0],
});
// Lâmina de pé diante do rosto
const inspectRaise = with_(sitA, {
  spine: [14, 0, 0],
  chest: [8, 0, 0],
  head: [-14, -6, 0],
  upperArm_R: [-70, 0, -10],
  forearm_R: [-52, 0, 0],
});
// Gira o punho para a luz do fogo correr pelo aço, para um lado e para o outro
const inspectTurnA = with_(inspectRaise, { head: [-12, -10, 4], forearm_R: [-52, 55, 0], hand_R: [0, 0, 12] });
const inspectTurnB = with_(inspectRaise, { head: [-14, -2, -4], forearm_R: [-56, -40, 0], hand_R: [0, 0, -10] });
// Olha ao longo do fio: a lâmina aponta para a frente e para cima, um olho fechado atrás do cabo
const inspectSight = with_(sitA, {
  spine: [16, 0, 0],
  chest: [8, 0, 0],
  head: [-4, -8, 8],
  upperArm_R: [-74, 0, 4],
  forearm_R: [-8, 0, 0],
});

// Amolar: a lâmina deitada sobre os joelhos, apontando para a esquerda dela; a mão esquerda
// leva a pedra do cabo até a ponta e volta
const sharpenHold: Pose = with_(sitA, {
  spine: [24, 0, 0],
  chest: [14, 0, 0],
  head: [4, 6, 0],
  upperArm_R: [-60, 0, -16],
  forearm_R: [-46, 84, 0],
});
const sharpenNear = with_(sharpenHold, { upperArm_L: [-58, 0, -6], forearm_L: [-34, 0, -44], hand_L: [10, 0, 0] });
const sharpenFar = with_(sharpenHold, { head: [4, 12, 0], upperArm_L: [-56, 0, 14], forearm_L: [-32, 0, -10], hand_L: [10, 0, 0] });
// Confere o fio com o polegar: ergue a lâmina um pouco e aproxima a mão esquerda
const sharpenCheck = with_(sharpenHold, {
  spine: [20, 0, 0],
  head: [-6, 4, 0],
  upperArm_R: [-70, 0, -12],
  forearm_R: [-58, 70, 0],
  upperArm_L: [-70, 0, -2],
  forearm_L: [-64, 0, -34],
});

// Aquecer as mãos: o fogo fica à direita e à frente dela
const warmOut = with_(sitA, {
  spine: [22, -12, 0],
  chest: [12, -12, 0],
  head: [-2, -10, 0],
  upperArm_L: [-86, 0, -14],
  upperArm_R: [-88, 0, -10],
  forearm_L: [-14, 0, -8],
  forearm_R: [-12, 0, 8],
  hand_L: [-34, 0, 0],
  hand_R: [-34, 0, 0],
});
const warmRubA = with_(warmOut, { upperArm_L: [-78, 0, -16], upperArm_R: [-82, 0, -6], forearm_L: [-42, 0, -34], forearm_R: [-30, 0, 30], hand_L: [0, 0, 0], hand_R: [0, 0, 0] });
const warmRubB = with_(warmRubA, { forearm_L: [-30, 0, -30], forearm_R: [-42, 0, 34] });

// Olhar o lago (onde o Mogu espia): à direita dela, quase de lado
const lookLake = with_(sitA, {
  hips: [-8, -6, 0],
  spine: [16, -16, 0],
  chest: [8, -20, 0],
  neck: [-4, -22, 0],
  head: [-8, -28, 0],
  upperArm_R: [-58, 0, -12],
  forearm_R: [-30, 0, 30],
});
const lookLakeB = with_(lookLake, { head: [-4, -32, -4], neck: [-6, -24, 0] });

// Levantando: joga o tronco para a frente, passa o peso para os pés e sobe
const sitLean = with_(sitA, {
  hipsY: -0.66,
  hipsZ: -0.24,
  hips: [0, 0, 0],
  spine: [34, 0, 0],
  chest: [14, 0, 0],
  head: [-16, 0, 0],
  thigh_L: [-112, 0, 8],
  thigh_R: [-116, 0, -8],
  shin_L: [124, 0, 0],
  shin_R: [128, 0, 0],
  foot_L: [-8, 0, 0],
  foot_R: [-8, 0, 0],
  upperArm_L: [-52, 0, 14],
  upperArm_R: [-50, 0, -14],
  forearm_L: [-40, 0, 0],
  forearm_R: [-40, 0, 0],
});
const standHalf: Pose = {
  hipsY: -0.2,
  hipsZ: -0.03,
  spine: [15, 0, 0],
  chest: [3, 0, 0],
  head: [-8, 0, 0],
  thigh_L: [-50, 0, 6],
  thigh_R: [-46, 0, -6],
  shin_L: [74, 0, 0],
  shin_R: [70, 0, 0],
  foot_L: [-24, 0, 0],
  foot_R: [-24, 0, 0],
  upperArm_L: [-6, 0, 12],
  upperArm_R: [2, 0, -12],
  forearm_L: [-34, 0, 0],
  forearm_R: [-28, 0, 0],
};

// Reverência: dobra na cintura de costas retas, mãos junto às coxas; o quadril recua para equilibrar
const bowDown = with_(idleA, {
  hipsZ: -0.05,
  hipsY: -0.02,
  spine: [26, 0, 0],
  chest: [20, 0, 0],
  neck: [6, 0, 0],
  head: [4, 0, 0],
  thigh_L: [-12, 0, 4],
  thigh_R: [-12, 0, -4],
  shin_L: [8, 0, 0],
  shin_R: [8, 0, 0],
  foot_L: [4, 0, 0],
  foot_R: [4, 0, 0],
  upperArm_L: [-30, 0, 4],
  upperArm_R: [-30, 0, -4],
  forearm_L: [-6, 0, 0],
  forearm_R: [-6, 0, 0],
});
// Chamado: a mão direita sobe à boca, o peito abre e o queixo levanta para o assobio
const callRaise = with_(idleA, {
  spine: [-3, 0, 0],
  chest: [-5, -6, 0],
  head: [-8, 0, 0],
  upperArm_R: [-42, 0, 22],
  forearm_R: [-140, 0, 0],
  upperArm_L: [8, 0, 10],
});
const callOut = with_(callRaise, {
  chest: [-7, -6, 0],
  head: [-11, 0, 0],
  upperArm_R: [-50, 0, 20],
  forearm_R: [-140, 0, 0],
});

// ---- gestos de ação (em pé, pés plantados: os quadris saem das pernas) ----
// A bolsa fica na faixa da cintura, do lado direito: a mão desce até ela para pegar e guardar

// Mão direita na bolsa da cintura, olhando para ela
const pouch = with_(idleA, {
  spine: [5, -4, 0],
  head: [10, -10, 0],
  upperArm_R: [12, 0, -16],
  forearm_R: [-58, 0, 12],
  hand_R: [10, 0, 0],
});
// Pernas de meio agachamento (o pé fica chato: pé = -(coxa + canela))
const HALF_SQUAT: Pose = {
  thigh_L: [-52, 0, 8],
  thigh_R: [-52, 0, -8],
  shin_L: [84, 0, 0],
  shin_R: [84, 0, 0],
  foot_L: [-32, 0, 0],
  foot_R: [-32, 0, 0],
};
// Agachamento fundo, de cócoras (o mesmo desenho do agachar)
const DEEP_SQUAT: Pose = {
  thigh_L: [-72, 0, 11],
  thigh_R: [-72, 0, -11],
  shin_L: [108, 0, 0],
  shin_R: [108, 0, 0],
  foot_L: [-36, 0, 0],
  foot_R: [-36, 0, 0],
};

// Acender: tira a pederneira da bolsa, ergue as mãos à janelinha da lanterna (a caixa de fogo fica
// na altura do ombro dela), risca duas vezes e protege a chama nova com as mãos em concha
const kindleRaise = with_(idleA, {
  spine: [8, 0, 0],
  chest: [4, 0, 0],
  head: [-2, 0, 0],
  upperArm_R: [-80, 0, -2],
  forearm_R: [-34, 0, 14],
  upperArm_L: [-72, 0, 4],
  forearm_L: [-48, 0, -24],
  hand_L: [-8, 0, 0],
});
const kindleStrikeA = with_(kindleRaise, { forearm_R: [-44, 0, 24], hand_R: [-28, 0, 0] });
const kindleStrikeB = with_(kindleRaise, { forearm_R: [-24, 0, 8], hand_R: [22, 0, 0] });
const kindleShield = with_(idleA, {
  spine: [11, 0, 0],
  chest: [5, 0, 0],
  head: [3, 0, 0],
  upperArm_L: [-76, 0, -4],
  forearm_L: [-42, 0, -30],
  hand_L: [-12, 0, 0],
  upperArm_R: [-76, 0, 4],
  forearm_R: [-42, 0, 30],
  hand_R: [-12, 0, 0],
});

// O sino da maré: as duas mãos pegam a corda do badalo à frente (na altura da cintura), puxam
// inclinando o corpo para trás e soltam; o badalo vai e bate no sino
const ringReach = with_(idleA, {
  spine: [7, 0, 0],
  chest: [3, 0, 0],
  head: [-4, 0, 0],
  upperArm_R: [-58, 0, 6],
  forearm_R: [-26, 0, 12],
  hand_R: [-10, 0, 0],
  upperArm_L: [-54, 0, -6],
  forearm_L: [-30, 0, -12],
  hand_L: [-10, 0, 0],
});
const ringPull = with_(idleA, {
  spine: [-7, 0, 0],
  chest: [-4, 0, 0],
  head: [-8, 0, 0],
  upperArm_R: [-24, 0, 8],
  forearm_R: [-78, 0, 10],
  hand_R: [-14, 0, 0],
  upperArm_L: [-22, 0, -8],
  forearm_L: [-80, 0, -10],
  hand_L: [-14, 0, 0],
});
const ringLetGo = with_(idleA, {
  spine: [5, 0, 0],
  head: [-10, 0, 0],
  upperArm_R: [-46, 0, 8],
  forearm_R: [-12, 0, 6],
  upperArm_L: [-40, 0, -8],
  forearm_L: [-14, 0, -6],
});

// Pegar do chão: de cócoras, a mão direita alcança o chão à frente, a esquerda no joelho
const pickLow = with_(DEEP_SQUAT, {
  spine: [40, 0, 0],
  chest: [10, 0, 0],
  head: [14, -4, 0],
  upperArm_R: [-74, 0, -4],
  forearm_R: [-8, 0, 0],
  hand_R: [24, 0, 0],
  upperArm_L: [-34, 0, 12],
  forearm_L: [-44, 0, 0],
});
const pickGrab = with_(pickLow, { upperArm_R: [-66, 0, -4], forearm_R: [-20, 0, 0], hand_R: [8, 0, 0] });

// Comer: tira o onigiri da bolsa, olha para ele, vira o rosto de lado e afasta a máscara com a
// mão esquerda para a mordida; mastiga com dois acenos curtos
const eatLook = with_(idleA, {
  spine: [3, 0, 0],
  head: [12, 0, 0],
  upperArm_R: [-26, 0, 10],
  forearm_R: [-100, 0, 0],
});
const eatBite = with_(idleA, {
  spine: [2, 0, 0],
  neck: [2, 8, 0],
  head: [6, 18, 0],
  upperArm_R: [-48, 0, 20],
  forearm_R: [-136, 0, 0],
  upperArm_L: [-44, 0, -16],
  forearm_L: [-128, 0, 0],
});
const eatChewA = with_(idleA, {
  neck: [2, 6, 0],
  head: [10, 12, 0],
  upperArm_R: [-18, 0, 10],
  forearm_R: [-92, 0, 0],
  upperArm_L: [-8, 0, 4],
  forearm_L: [-40, 0, 0],
});
const eatChewB = with_(eatChewA, { head: [3, 14, 0] });

// Dar ao Mogu: desce até a altura dele e estende o item com a mão direita, a esquerda no joelho
const offerLow = with_(HALF_SQUAT, {
  spine: [26, 0, 0],
  chest: [6, 0, 0],
  head: [6, 0, 0],
  upperArm_R: [-56, 0, -2],
  forearm_R: [-10, 0, 0],
  hand_R: [-14, 0, 0],
  upperArm_L: [-30, 0, 10],
  forearm_L: [-50, 0, 0],
});
const offerHold = with_(offerLow, { head: [3, 0, 2], upperArm_R: [-60, 0, -2], forearm_R: [-6, 0, 0] });

// Receber um presente: as duas mãos à frente, palmas para cima, uma leve reverência ao pegar
const receiveOut = with_(idleA, {
  spine: [8, 0, 0],
  head: [8, 0, 0],
  upperArm_L: [-42, 0, -2],
  forearm_L: [-50, 0, -16],
  upperArm_R: [-42, 0, 2],
  forearm_R: [-50, 0, 16],
});
const receiveBow = with_(receiveOut, {
  spine: [20, 0, 0],
  chest: [10, 0, 0],
  head: [8, 0, 0],
  upperArm_L: [-36, 0, -2],
  upperArm_R: [-36, 0, 2],
});
const receiveKeep = with_(idleA, {
  spine: [5, 0, 0],
  head: [8, -4, 0],
  upperArm_R: [-20, 0, 6],
  forearm_R: [-92, 0, 16],
  upperArm_L: [-14, 0, -2],
  forearm_L: [-70, 0, -20],
});

// Dar a alguém em pé: o item nas duas mãos à frente do peito, numa leve reverência
const giveOut = with_(idleA, {
  spine: [14, 0, 0],
  chest: [4, 0, 0],
  head: [8, 0, 0],
  upperArm_R: [-52, 0, 6],
  forearm_R: [-44, 0, 14],
  hand_R: [-10, 0, 0],
  upperArm_L: [-46, 0, -6],
  forearm_L: [-52, 0, -18],
});
const giveBow = with_(giveOut, { spine: [20, 0, 0], chest: [8, 0, 0], upperArm_R: [-30, 0, 4], forearm_R: [-30, 0, 6], upperArm_L: [-24, 0, -4], forearm_L: [-30, 0, -6] });

// Largar: dobra um pouco os joelhos e joga o item de leve, rente ao chão, à frente
const dropToss = with_(HALF_SQUAT, {
  spine: [18, 0, 0],
  head: [10, 0, 0],
  upperArm_R: [-58, 0, -4],
  forearm_R: [-8, 0, 0],
  hand_R: [-20, 0, 0],
});
const dropWind = with_(dropToss, { upperArm_R: [-14, 0, -8], forearm_R: [-20, 0, 0], hand_R: [10, 0, 0] });

// Jogar a kunai: arremesso por cima do ombro, rápido. O peito gira para a direita com a mão alta
// atrás da orelha e o braço esquerdo apontando o alvo; depois gira de volta, o braço direito desce
// em chicote à frente (a lâmina sai) e cruza o corpo; os pés não saem do lugar
const throwWind = with_(idleA, {
  spine: [-4, -10, 0],
  chest: [-4, -16, 0],
  head: [0, 24, 0],
  upperArm_R: [-128, 0, -34],
  forearm_R: [-104, 0, 0],
  hand_R: [22, 0, 0],
  upperArm_L: [-72, 0, 8],
  forearm_L: [-18, 0, 0],
});
const throwRelease = with_(idleA, {
  spine: [12, 6, 0],
  chest: [6, 12, 0],
  head: [2, -14, 0],
  upperArm_R: [-96, 0, -8],
  forearm_R: [-18, 0, 0],
  hand_R: [-24, 0, 0],
  upperArm_L: [-30, 0, 12],
  forearm_L: [-64, 0, 0],
});
const throwFollow = with_(throwRelease, {
  spine: [16, 8, 0],
  chest: [8, 14, 0],
  upperArm_R: [-58, 0, 12],
  forearm_R: [-24, 0, 0],
  hand_R: [-30, 0, 0],
  upperArm_L: [-14, 0, 12],
  forearm_L: [-52, 0, 0],
});

// Sacudir a água (saiu da água funda): tosse com a mão na boca, sacode os braços e torce a ponta
// do lenço com as duas mãos
const coughA = with_(idleA, {
  spine: [22, 0, 0],
  chest: [10, 0, 0],
  head: [16, 0, 0],
  upperArm_R: [-30, 0, 18],
  forearm_R: [-128, 0, 0],
  upperArm_L: [-10, 0, -6],
  forearm_L: [-80, 0, -20],
});
const coughB = with_(coughA, { spine: [30, 0, 0], head: [22, 0, 0] });
const shakeA = with_(idleA, {
  spine: [6, 0, 0],
  head: [4, 10, 0],
  upperArm_L: [-18, 0, 30],
  forearm_L: [-18, 0, 0],
  hand_L: [30, 0, 0],
  upperArm_R: [-22, 0, -28],
  forearm_R: [-42, 0, 0],
  hand_R: [-30, 0, 0],
});
const shakeB = with_(shakeA, { head: [4, -10, 0], forearm_L: [-42, 0, 0], hand_L: [-30, 0, 0], forearm_R: [-18, 0, 0], hand_R: [30, 0, 0] });
const wring = with_(idleA, {
  spine: [8, 0, 0],
  head: [16, 0, 0],
  upperArm_L: [-36, 0, -12],
  forearm_L: [-72, 0, -30],
  hand_L: [0, 30, 0],
  upperArm_R: [-36, 0, 12],
  forearm_R: [-72, 0, 30],
  hand_R: [0, -30, 0],
});
const wringB = with_(wring, { hand_L: [0, -20, 0], hand_R: [0, 20, 0] });

// Cair (a vida acabou): cambaleia, o joelho direito vai ao chão e o pé esquerdo à frente; o
// antebraço esquerdo no joelho, a cabeça baixa. Levantar parte daqui.
const stagger = with_(idleA, {
  hipsX: 0.02,
  spine: [18, 0, 4],
  chest: [6, 0, 0],
  head: [18, 0, 0],
  thigh_L: [-30, 0, 6],
  thigh_R: [-24, 0, -6],
  shin_L: [52, 0, 0],
  shin_R: [46, 0, 0],
  foot_L: [-22, 0, 0],
  foot_R: [-22, 0, 0],
  upperArm_L: [-8, 0, 12],
  forearm_L: [-24, 0, 0],
  upperArm_R: [-14, 0, -10],
  forearm_R: [-22, 0, 0],
});
const kneelDown: Pose = {
  spine: [28, 0, 0],
  chest: [8, 0, 0],
  neck: [4, 0, 0],
  head: [20, 0, 0],
  thigh_L: [-95, 0, 8],
  shin_L: [92, 0, 0],
  foot_L: [3, 0, 0],
  thigh_R: [8, 0, -6],
  shin_R: [97, 0, 0],
  foot_R: [-25, 0, 0],
  upperArm_L: [-46, 0, 10],
  forearm_L: [-64, 0, -12],
  hand_L: [10, 0, 0],
  upperArm_R: [-30, 0, -12],
  forearm_R: [-8, 0, 0],
  hand_R: [-30, 0, 0],
};
const kneelLow = with_(kneelDown, { spine: [34, 0, 0], head: [24, 0, 0] });
// Levantar: ergue a cabeça, empurra o joelho com a mão e sobe
const kneelPush = with_(kneelDown, { spine: [34, 0, 0], head: [4, 0, 0], upperArm_L: [-40, 0, 10], forearm_L: [-50, 0, -12] });
const riseHalf: Pose = {
  spine: [16, 0, 0],
  chest: [3, 0, 0],
  head: [-2, 0, 0],
  thigh_L: [-52, 0, 6],
  thigh_R: [-44, 0, -6],
  shin_L: [76, 0, 0],
  shin_R: [70, 0, 0],
  foot_L: [-24, 0, 0],
  foot_R: [-26, 0, 0],
  upperArm_L: [-6, 0, 12],
  upperArm_R: [2, 0, -12],
  forearm_L: [-34, 0, 0],
  forearm_R: [-28, 0, 0],
};

// ---- esperando parada ----
// Ajeitar o lenço: as duas mãos na gola, puxa uma ponta, depois a outra
const scarfHold = with_(idleA, {
  head: [6, 0, 0],
  upperArm_R: [-28, 0, 24],
  forearm_R: [-128, 0, 0],
  upperArm_L: [-28, 0, -24],
  forearm_L: [-128, 0, 0],
});
const scarfTugR = with_(scarfHold, { head: [8, -8, -6], upperArm_R: [-22, 0, 4], forearm_R: [-104, 0, 0], hand_R: [16, 0, 0] });
const scarfTugL = with_(scarfHold, { head: [8, 8, 6], upperArm_L: [-22, 0, -4], forearm_L: [-104, 0, 0], hand_L: [16, 0, 0] });
// Olhar o céu, com a mão direita fazendo sombra nos olhos
const skyLook = with_(idleA, {
  spine: [-3, 0, 0],
  chest: [-6, 0, 0],
  neck: [-14, 0, 0],
  head: [-26, 0, 0],
  upperArm_R: [-74, 0, 30],
  forearm_R: [-118, 0, 0],
  hand_R: [-10, 0, 0],
});
const skyLookB = with_(skyLook, { neck: [-14, 10, 0], head: [-24, 14, 0] });
// Alongar: braços para o alto, o corpo inclina para um lado e para o outro
const stretchUp = with_(idleA, {
  spine: [-6, 0, 0],
  chest: [-8, 0, 0],
  head: [-10, 0, 0],
  upperArm_L: [-168, 0, 6],
  upperArm_R: [-168, 0, -6],
  forearm_L: [-16, 0, 0],
  forearm_R: [-16, 0, 0],
});
const stretchL = with_(stretchUp, { spine: [-4, 0, 10], chest: [-6, 0, 6], head: [-8, 0, 4] });
const stretchR = with_(stretchUp, { spine: [-4, 0, -10], chest: [-6, 0, -6], head: [-8, 0, -4] });
// Conferir a katana: a mão direita vai ao cabo, sobre o ombro direito, e assenta a arma; a cabeça vira
const bladeGrip = with_(idleA, {
  head: [4, -26, 0],
  neck: [0, -8, 0],
  upperArm_R: [-128, 0, -22],
  forearm_R: [-118, 0, 0],
  hand_R: [10, 0, 0],
  upperArm_L: [-30, 0, -14],
  forearm_L: [-90, 0, -16],
});
const bladePress = with_(bladeGrip, { upperArm_R: [-118, 0, -20], forearm_R: [-126, 0, 0], chest: [2, -4, 0] });
// Bater a sandália: o pé direito sobe e bate a ponta no chão, olhando para ele
const sandalUp = with_(idleA, {
  head: [18, -8, 0],
  spine: [4, 0, 0],
  thigh_R: [-16, 0, -6],
  shin_R: [44, 0, 0],
  foot_R: [16, 0, 0],
});
const sandalTap = with_(sandalUp, { thigh_R: [-6, 0, -6], shin_R: [24, 0, 0], foot_R: [34, 0, 0] });
// Mãos nos joelhos, recuperando o fôlego
const kneesA = with_(idleA, {
  spine: [38, 0, 0],
  chest: [10, 0, 0],
  head: [-12, 0, 0],
  thigh_L: [-30, 0, 8],
  thigh_R: [-30, 0, -8],
  shin_L: [42, 0, 0],
  shin_R: [42, 0, 0],
  foot_L: [-12, 0, 0],
  foot_R: [-12, 0, 0],
  upperArm_L: [-44, 0, 6],
  upperArm_R: [-44, 0, -6],
  forearm_L: [-12, 0, 0],
  forearm_R: [-12, 0, 0],
});
const kneesB = with_(kneesA, { spine: [43, 0, 0], chest: [14, 0, 0], head: [-8, 0, 0] });

// ---- freadas (no chão, no lugar da passada; os pés deslizam de propósito) ----
// Freada do trote: o pé esquerdo à frente, de calcanhar, joelhos cedendo, tronco para trás
const brakePose: Pose = {
  spine: [-10, 0, 0],
  chest: [-4, 0, 0],
  head: [8, 0, 0],
  thigh_L: [-38, 0, 6],
  shin_L: [18, 0, 0],
  foot_L: [28, 0, 0],
  thigh_R: [14, 0, -6],
  shin_R: [46, 0, 0],
  foot_R: [-40, 0, 0],
  upperArm_L: [-30, 0, 24],
  forearm_L: [-40, 0, 0],
  upperArm_R: [10, 0, -28],
  forearm_R: [-30, 0, 0],
};
const brakePoseB = with_(brakePose, { spine: [-12, 0, 0], head: [10, 0, 0] });
// Derrapagem da corrida: mais baixa, o corpo de lado, o pé da frente deslizando, braços abertos
const skidPose: Pose = {
  hips: [0, -24, 0],
  spine: [-12, 14, 0],
  chest: [-4, 8, 0],
  head: [4, 2, 0],
  thigh_L: [-52, 0, 12],
  shin_L: [40, 0, 0],
  foot_L: [18, 0, 0],
  thigh_R: [20, 0, -12],
  shin_R: [80, 0, 0],
  foot_R: [-70, 0, 0],
  upperArm_L: [-70, 0, 30],
  forearm_L: [-20, 0, 0],
  upperArm_R: [30, 0, -45],
  forearm_R: [-24, 0, 0],
};
const skidPoseB = with_(skidPose, { spine: [-14, 16, 0], upperArm_L: [-66, 0, 34] });
// Invertendo: o corpo já virou e ainda escorrega para trás; inclinada para a frente, empurra o chão
const pushPose: Pose = {
  spine: [30, 0, 0],
  chest: [10, 0, 0],
  head: [-16, 0, 0],
  thigh_L: [-60, 0, 8],
  shin_L: [70, 0, 0],
  foot_L: [-10, 0, 0],
  thigh_R: [10, 0, -8],
  shin_R: [60, 0, 0],
  foot_R: [-50, 0, 0],
  upperArm_L: [30, 0, 15],
  forearm_L: [-60, 0, 0],
  upperArm_R: [-40, 0, -15],
  forearm_R: [-70, 0, 0],
};
const pushPoseB = with_(pushPose, { spine: [32, 0, 0], head: [-18, 0, 0] });

// ---- defesa (player/guard.ts) ----
// A Guarda: a lâmina atravessada à frente do peito, a ponta para a esquerda e um pouco para cima; o
// punho direito à frente do ombro direito e a mão esquerda espalmada atrás do dorso, perto da ponta.
// Os ângulos dos braços saem de uma busca (IK) com o esqueleto: o punho no lugar e a lâmina na direção
const guardArms: Pose = {
  spine: [8, 0, 0],
  chest: [3, 0, 0],
  neck: [4, 0, 0],
  head: [-8, 0, 0],
  upperArm_R: [-15, 18, -3],
  forearm_R: [-122, 61, 0],
  hand_R: [29, 22, -27],
  upperArm_L: [-43, 2, 3],
  forearm_L: [-119, -79, 0],
  hand_L: [-14, -22, 11],
};
const guardHold = with_(idleA, guardArms);
const guardHoldB = with_(guardHold, { spine: [9, 0, 0], chest: [4, 0, 0] });
// As pernas da Guarda parada: a base dos golpes (pé esquerdo à frente, joelhos soltos)
const guardFeet = with_(idleA, {
  thigh_L: STANCE.thigh_L,
  shin_L: STANCE.shin_L,
  foot_L: STANCE.foot_L,
  thigh_R: STANCE.thigh_R,
  shin_R: STANCE.shin_R,
  foot_R: STANCE.foot_R,
});
// Aparo: um desvio curto e seco; o punho vai à frente e para fora, a ponta da lâmina sobe e vira
// para a frente (joga o golpe de lado), o peito gira para a direita e a mão esquerda empurra à frente
const parryFlick = with_(guardHold, {
  spine: [4, -8, 0],
  chest: [0, -14, 0],
  head: [-10, 8, 0],
  upperArm_R: [-64, 15, 7],
  forearm_R: [-87, 18, 0],
  hand_R: [89, 33, 27],
  upperArm_L: [-56, 2, 8],
  forearm_L: [-104, -79, 0],
});
// Golpe no bloqueio: os braços cedem para o peito, o tronco recua e a cabeça encolhe
const blockJolt = with_(guardHold, {
  spine: [-5, 0, 0],
  chest: [-4, 0, 0],
  head: [-2, 0, 0],
  upperArm_R: [2, 18, -8],
  forearm_R: [-132, 61, 0],
  upperArm_L: [-26, 2, 8],
  forearm_L: [-130, -79, 0],
});
// Guarda quebrada: os braços abrem com o tranco, o tronco vai para trás e o pé direito recua; depois
// o corpo cede, atordoado (braços soltos, cabeça baixa), balança e volta
const breakFlung = with_(idleA, {
  spine: [-12, 0, 0],
  chest: [-8, 0, 0],
  neck: [-6, 0, 0],
  head: [-16, 0, 6],
  upperArm_L: [-34, 0, 58],
  forearm_L: [-26, 0, 0],
  upperArm_R: [-46, 0, -50],
  forearm_R: [-20, 0, 0],
  hand_R: [30, 0, 0],
  thigh_L: [-14, 0, 6],
  shin_L: [20, 0, 0],
  foot_L: [-6, 0, 0],
  thigh_R: [18, 0, -6],
  shin_R: [16, 0, 0],
  foot_R: [-30, 0, 0],
});
const breakSlump = with_(idleA, {
  spine: [20, 0, 5],
  chest: [6, 0, 2],
  neck: [6, 0, 0],
  head: [18, 0, -6],
  upperArm_L: [4, 0, 16],
  forearm_L: [-14, 0, 0],
  upperArm_R: [-4, 0, -18],
  forearm_R: [-18, 0, 0],
  hand_R: [20, 0, 0],
  thigh_L: [-22, 0, 6],
  shin_L: [40, 0, 0],
  foot_L: [-18, 0, 0],
  thigh_R: [8, 0, -6],
  shin_R: [36, 0, 0],
  foot_R: [-40, 0, 0],
});
const breakSway = with_(breakSlump, { spine: [16, 0, -4], chest: [4, 0, -2], head: [12, 0, 6], upperArm_L: [-2, 0, 12], upperArm_R: [2, 0, -22] });

// ---- camadas aditivas (a diferença para idleA é o que se soma) ----
/** Os ossos de uma camada aditiva: tronco, cabeça e braços (as pernas são da passada). */
const UPPER_BODY: readonly NagiBone[] = ['spine', 'chest', 'neck', 'head', 'upperArm_L', 'forearm_L', 'hand_L', 'upperArm_R', 'forearm_R', 'hand_R'];
// Pegar andando: o tronco curva e a mão direita desce ao lado do joelho
// Golpe: o tronco recua, a cabeça vai para trás e os braços se fecham na frente do corpo
const hurtHit = with_(idleA, {
  spine: [-12, 0, 0],
  chest: [-8, 0, 0],
  neck: [-6, 0, 0],
  head: [-14, 0, 6],
  upperArm_L: [-24, 0, -6],
  forearm_L: [-50, 0, 0],
  upperArm_R: [-24, 0, 6],
  forearm_R: [-50, 0, 0],
});
const hurtHold = with_(hurtHit, { spine: [-8, 0, 0], head: [-6, 0, 4] });
// Cautela diante da água funda: o peso para trás, a cabeça olha a água, os braços se recolhem
const waryA = with_(idleA, {
  spine: [-6, 0, 0],
  chest: [-4, 0, 0],
  neck: [8, 0, 0],
  head: [22, 0, 0],
  upperArm_L: [-14, 0, 0],
  forearm_L: [-40, 0, -10],
  upperArm_R: [-14, 0, 0],
  forearm_R: [-40, 0, 10],
});
const waryB = with_(waryA, { spine: [-7, 0, 0], head: [24, 8, 0] });
// Na beira de uma queda: os braços abrem e giram, o tronco vai e volta
const teeterA = with_(idleA, {
  spine: [10, 0, 0],
  chest: [6, 0, 0],
  head: [16, 0, 0],
  upperArm_L: [-10, 0, 60],
  forearm_L: [-10, 0, 0],
  upperArm_R: [-30, 0, -50],
  forearm_R: [-20, 0, 0],
});
const teeterB = with_(teeterA, { spine: [-8, 0, 0], chest: [-4, 0, 0], head: [6, 0, 0], upperArm_L: [-40, 0, 40], upperArm_R: [-6, 0, -66] });
// Ofegante: o peito sobe e desce depressa, a cabeça um pouco baixa
const pantIn = with_(idleA, { spine: [1, 0, 0], chest: [-6, 0, 0], head: [2, 0, 0], upperArm_L: [2, 0, 11], upperArm_R: [2, 0, -11] });
const pantOut = with_(idleA, { spine: [6, 0, 0], chest: [5, 0, 0], head: [9, 0, 0] });
// Água pela cintura: cotovelos para cima e para fora, mãos acima da água, tronco um pouco à frente
const wadeA = with_(idleA, {
  spine: [8, 0, 0],
  chest: [2, 0, 0],
  head: [4, 0, 0],
  upperArm_L: [-34, 0, 34],
  forearm_L: [-74, 0, -12],
  hand_L: [-10, 0, 0],
  upperArm_R: [-30, 0, -34],
  forearm_R: [-70, 0, 12],
  hand_R: [-10, 0, 0],
});
const wadeB = with_(wadeA, { spine: [9, 0, 2], upperArm_L: [-30, 0, 32], upperArm_R: [-34, 0, -36] });
// Mão na parede: o braço esquerdo estendido à frente, na altura do ombro; o corpo apoia um pouco
const wallLean = with_(idleA, {
  spine: [10, 0, 0],
  chest: [4, 8, 0],
  head: [-4, 10, 0],
  // A parede fica a um raio do corpo (0,35 m): o cotovelo dobra para a palma parar nela
  upperArm_L: [-78, 0, -6],
  forearm_L: [-64, 0, 0],
  hand_L: [-60, 0, 0],
});
const wallLeanB = with_(wallLean, { spine: [7, 0, 0], head: [-2, 12, 0] });

// Montada, numa curva para a esquerda dela: o tronco inclina para dentro (esquerda) e a mão direita,
// a de fora, desce e agarra o casco
const rideLean = with_(idleA, {
  spine: [6, 0, 10],
  chest: [2, 0, 6],
  head: [-4, 0, -6],
  upperArm_R: [-10, 0, -30],
  forearm_R: [-30, 0, 0],
  hand_R: [20, 0, 0],
  upperArm_L: [-6, 0, 16],
});
const rideLeanB = with_(rideLean, { spine: [7, 0, 11], head: [-5, 0, -7] });

// Passinho ao girar parada: o pé de dentro da curva sobe e pousa adiante
const stepLiftL = with_(idleA, { thigh_L: [-26, 0, 8], shin_L: [44, 0, 0], foot_L: [-8, 0, 0] });
const LEG_L: readonly NagiBone[] = ['thigh_L', 'shin_L', 'foot_L'];
const LEG_R: readonly NagiBone[] = ['thigh_R', 'shin_R', 'foot_R'];
const reachDown = with_(idleA, {
  spine: [34, 0, 0],
  chest: [12, 0, 0],
  head: [12, 0, 0],
  upperArm_R: [-42, 0, -10],
  // Soma: abre o cotovelo, que na passada vai dobrado (parada, quase reto)
  forearm_R: [6, 0, 0],
  hand_R: [18, 0, 0],
});

/**
 * walk/jog/run têm duração 1 (um ciclo = dois passos) e o contato do pé esquerdo no tempo 0,
 * para ficarem sincronizados na mistura. No trote e na corrida o apoio é curto e o voo, longo.
 * climb tem duração 1 e é controlado pelo progresso da subida (não pelo tempo).
 */
export function createNagiClips(): Record<NagiClipName, THREE.AnimationClip> {
  return {
    idle: cycle('idle', 6, [idleA, idleInhale, idleExhale, mirror(idleInhale)]),
    walk: gait('walk', walkHalf, [0, 0.25, 0.5, 0.75]),
    jog: gait('jog', jogHalf, [0, 0.23, 0.46, 0.74]),
    run: gait('run', runHalf, [0, 0.18, 0.46, 0.76]),
    crouchIdle: cycle('crouchIdle', 2.4, [crouchA, crouchB]),
    crouchWalk: cycle('crouchWalk', 1, [crouchStep, crouchPass, mirror(crouchStep), mirror(crouchPass)], { ground: true }),
    jumpStart: makeClip('jumpStart', [
      [0, jumpPush],
      [0.28, jumpA],
    ]),
    jump: cycle('jump', 0.6, [jumpA, jumpB]),
    fall: cycle('fall', 1.2, [fallA, fallB, fallC, fallB]),
    land: makeClip('land', [
      [0, landDeep],
      [0.16, landRise],
      [0.4, idleA],
    ]),
    landRun: makeClip('landRun', [
      [0, landRunDip],
      [0.25, landRise],
    ]),
    // Duração 1: o tempo é o progresso do rolamento na física
    roll: makeClip('roll', [
      [0, idleA],
      [0.2, rollDive],
      [0.36, rollOver],
      [0.56, rollBack],
      [0.68, rollUp],
      [0.86, rollSquat],
      [1, rollRise],
    ]),
    flip: cycle('flip', 0.5, [flipTuck, flipTuckB]),
    // Golpes: duração 1, tempo = progresso do golpe na física. O acerto é perto de 0,38.
    attack1: makeClip('attack1', [
      [0, feetForward(slash1Ready)],
      [0.2, feetForward(slash1Windup)],
      [0.38, feetForward(slash1Cut)],
      [0.56, feetForward(slash1Follow)],
      [1, feetForward(slash1Recover)],
    ]),
    attack2: makeClip('attack2', [
      [0, feetForward(slash1Follow)],
      [0.2, feetForward(slash2Windup)],
      [0.38, feetForward(slash2Cut)],
      [0.56, feetForward(slash2Follow)],
      [1, feetForward(slash2Recover)],
    ]),
    attack3: makeClip('attack3', [
      [0, feetForward(slash2Follow)],
      [0.22, feetForward(kesaWind)],
      [0.42, feetForward(kesaCut)],
      [0.6, feetForward(kesaFollow)],
      [1, feetForward(kesaRecover)],
    ]),
    attackDash: makeClip('attackDash', [
      [0, dashReady],
      [0.3, feetForward(dashCut)],
      [0.52, feetForward(dashFollow)],
      [1, feetForward(slash1Follow)],
    ]),
    // O giro: os pés giram junto (é uma volta no lugar)
    attackSpin: makeClip('attackSpin', [
      [0, STANCE],
      [0.22, spinWind],
      [0.42, spinA],
      [0.62, spinB],
      [0.8, spinEnd],
      [1, with_(STANCE, { hips: [0, 360, 0] })],
    ]),
    attackRise: makeClip('attackRise', [
      [0, riseLow],
      [0.45, riseCut],
      [0.62, riseFollow],
      [1, feetForward(slash1Follow)],
    ]),
    attackSweep: makeClip('attackSweep', [
      [0, crouchA],
      [0.25, sweepWind],
      [0.45, sweepCut],
      [0.62, sweepFollow],
      [1, sweepRest],
    ]),
    attackSweep2: makeClip('attackSweep2', [
      [0, sweepRest],
      [0.25, sweepFollow],
      [0.45, sweepCut],
      [0.62, sweepWind],
      [1, crouchA],
    ]),
    attackAir1: makeClip('attackAir1', [
      [0, airWind],
      [0.4, airCut],
      [0.6, airFollow],
      [1, airFollow],
    ]),
    attackAir2: makeClip('attackAir2', [
      [0, airFollow],
      [0.42, airBackCut],
      [0.62, airBackFollow],
      [1, airRest],
    ]),
    // Tempo = progresso: 0 a 0,3 preparando, 0,3 a 0,5 descendo, 0,5 a 1 o impacto e o levantar
    attackPlunge: makeClip('attackPlunge', [
      [0, airRest],
      [0.22, plungeRaise],
      [0.3, plungeRaise],
      [0.45, plungeDive],
      [0.5, plungeDive],
      [0.7, plungeImpact],
      [0.8, plungeImpact],
      [1, STANCE],
    ]),
    attackRiposte: makeClip('attackRiposte', [
      [0, feetForward(riposteReady)],
      [0.14, feetForward(riposteCoil)],
      [0.2, feetForward(riposteCoil)],
      [0.42, feetForward(riposteThrust)],
      [0.58, feetForward(riposteFollow)],
      [1, feetForward(riposteRecover)],
    ]),
    hang: cycle('hang', 4.8, [hangA, hangB, hangA, hangC]),
    shimmy: cycle('shimmy', 0.8, [shimmyReach, hangA, mirror(shimmyReach), hangA]),
    sit: cycle('sit', 5.2, [sitA, sitB]),
    fixScarf: makeClip(
      'fixScarf',
      [
        [0, idleA],
        [0.5, scarfHold],
        [0.85, scarfTugR],
        [1.15, scarfHold],
        [1.5, scarfTugL],
        [1.8, scarfHold],
        [2.3, idleA],
      ],
      { plant: true },
    ),
    lookSky: makeClip(
      'lookSky',
      [
        [0, idleA],
        [0.8, skyLook],
        [1.8, skyLookB],
        [2.6, skyLook],
        [3.3, idleA],
      ],
      { plant: true },
    ),
    stretch: makeClip(
      'stretch',
      [
        [0, idleA],
        [0.8, stretchUp],
        [1.3, stretchL],
        [1.8, stretchR],
        [2.2, stretchUp],
        [3.0, idleA],
      ],
      { plant: true },
    ),
    checkBlade: makeClip(
      'checkBlade',
      [
        [0, idleA],
        [0.6, bladeGrip],
        [0.9, bladePress],
        [1.3, bladeGrip],
        [2.0, idleA],
      ],
      { plant: true },
    ),
    tapSandal: makeClip(
      'tapSandal',
      [
        [0, idleA],
        [0.35, sandalUp],
        [0.55, sandalTap],
        [0.75, sandalUp],
        [0.95, sandalTap],
        [1.15, sandalUp],
        [1.6, idleA],
      ],
      { plant: 'L' },
    ),
    handsOnKnees: makeClip(
      'handsOnKnees',
      [
        [0, idleA],
        [0.5, kneesA],
        [0.95, kneesB],
        [1.4, kneesA],
        [1.85, kneesB],
        [2.3, kneesA],
        [2.9, idleA],
      ],
      { plant: true },
    ),
    // Freadas: duas chaves só para a pose não ficar morta; o tempo corre devagar
    brake: cycle('brake', 0.8, [brakePose, brakePoseB], { plant: true }),
    skid: cycle('skid', 0.6, [skidPose, skidPoseB], { plant: true }),
    pushOff: cycle('pushOff', 0.6, [pushPose, pushPoseB], { plant: true }),
    strafeL: cycle('strafeL', 1, strafeLeft, { phases: STRAFE_PHASES, ground: true, lateral: 1 }),
    strafeR: cycle('strafeR', 1, strafeLeft.map(mirror), { phases: STRAFE_PHASES, ground: true, lateral: -1 }),
    collapse: makeClip(
      'collapse',
      [
        [0, idleA],
        [0.32, stagger],
        [0.8, kneelDown],
        [1.15, kneelLow],
      ],
      { plant: true },
    ),
    kneelRise: makeClip(
      'kneelRise',
      [
        [0, kneelLow],
        [0.45, kneelPush],
        [0.95, riseHalf],
        [1.45, idleA],
      ],
      { plant: true },
    ),
    give: makeClip(
      'give',
      [
        [0, idleA],
        [0.32, pouch],
        [0.72, giveOut],
        [0.95, giveOut],
        [1.3, giveBow],
        [1.8, idleA],
      ],
      { plant: true },
    ),
    shakeOff: makeClip(
      'shakeOff',
      [
        [0, idleA],
        [0.3, coughA],
        [0.48, coughB],
        [0.66, coughA],
        [0.84, coughB],
        [1.1, shakeA],
        [1.25, shakeB],
        [1.4, shakeA],
        [1.55, shakeB],
        [1.85, wring],
        [2.05, wringB],
        [2.25, wring],
        [2.7, idleA],
      ],
      { plant: true },
    ),
    standUp: makeClip('standUp', [
      [0, sitA],
      [0.55, sitLean],
      [1.0, crouchA],
      [1.4, standHalf],
      [1.85, idleA],
    ]),
    sitInspect: makeClip('sitInspect', [
      [0, sitA],
      [0.8, sitReach],
      [1.7, inspectRaise],
      [2.5, inspectTurnA],
      [3.3, inspectTurnB],
      [3.9, inspectRaise],
      [4.7, inspectSight],
      [5.4, sitReach],
      [6.2, sitA],
    ]),
    sitSharpen: makeClip('sitSharpen', [
      [0, sitA],
      [0.8, sitReach],
      [1.6, sharpenNear],
      [2.1, sharpenFar],
      [2.5, sharpenNear],
      [3.0, sharpenFar],
      [3.4, sharpenNear],
      [3.9, sharpenFar],
      [4.3, sharpenNear],
      [4.8, sharpenFar],
      [5.2, sharpenNear],
      [5.7, sharpenFar],
      [6.5, sharpenCheck],
      [7.1, sharpenCheck],
      [7.7, sitReach],
      [8.5, sitA],
    ]),
    sitWarm: makeClip('sitWarm', [
      [0, sitA],
      [1.0, warmOut],
      [2.4, warmOut],
      [2.9, warmRubA],
      [3.2, warmRubB],
      [3.5, warmRubA],
      [3.8, warmRubB],
      [4.4, warmOut],
      [5.2, warmOut],
      [6.2, sitA],
    ]),
    sitLook: makeClip('sitLook', [
      [0, sitA],
      [1.1, lookLake],
      [2.4, lookLakeB],
      [3.4, lookLake],
      [4.6, sitA],
    ]),
    bow: makeClip(
      'bow',
      [
        [0, idleA],
        [0.6, bowDown],
        [1.3, bowDown],
        [2.0, idleA],
      ],
      { plant: true },
    ),
    call: makeClip(
      'call',
      [
        [0, idleA],
        [0.35, callRaise],
        [0.6, callOut],
        [1.0, callRaise],
        [1.5, idleA],
      ],
      { plant: true },
    ),
    kindle: makeClip(
      'kindle',
      [
        [0, idleA],
        [0.4, pouch],
        [0.78, kindleRaise],
        [0.88, kindleStrikeA],
        [0.96, kindleStrikeB],
        [1.04, kindleStrikeA],
        [1.12, kindleStrikeB],
        [1.45, kindleShield],
        [1.75, kindleShield],
        [2.2, idleA],
      ],
      { plant: true },
    ),
    ring: makeClip(
      'ring',
      [
        [0, idleA],
        [0.28, ringReach],
        [0.6, ringPull],
        [0.74, ringPull],
        [0.9, ringLetGo],
        [1.5, ringLetGo],
        [2.0, idleA],
      ],
      { plant: true },
    ),
    pickup: makeClip(
      'pickup',
      [
        [0, idleA],
        [0.26, pickLow],
        [0.36, pickGrab],
        [0.68, pouch],
        [1.0, idleA],
      ],
      { plant: true },
    ),
    eat: makeClip(
      'eat',
      [
        [0, idleA],
        [0.38, pouch],
        [0.75, eatLook],
        [1.1, eatBite],
        [1.36, eatChewA],
        [1.6, eatChewB],
        [1.84, eatChewA],
        [2.08, eatChewB],
        [2.6, idleA],
      ],
      { plant: true },
    ),
    offer: makeClip(
      'offer',
      [
        [0, idleA],
        [0.32, pouch],
        [0.8, offerLow],
        [1.25, offerHold],
        [1.7, with_(idleA, { spine: [6, 0, 0] })],
        [2.1, idleA],
      ],
      { plant: true },
    ),
    receive: makeClip(
      'receive',
      [
        [0, idleA],
        [0.35, receiveOut],
        [0.65, receiveBow],
        [1.0, receiveKeep],
        [1.38, pouch],
        [1.8, idleA],
      ],
      { plant: true },
    ),
    drop: makeClip(
      'drop',
      [
        [0, idleA],
        [0.18, pouch],
        [0.36, dropWind],
        [0.52, dropToss],
        [0.8, with_(dropToss, { upperArm_R: [-40, 0, -4] })],
        [1.15, idleA],
      ],
      { plant: true },
    ),
    throw: makeClip(
      'throw',
      [
        [0, idleA],
        [0.2, throwWind],
        [0.3, throwRelease],
        [0.46, throwFollow],
        [0.9, idleA],
      ],
      { plant: true },
    ),
    // --- dardo de sono (agente "Dardo de sono"): a zarabatana à boca ---
    // As duas mãos fechadas no tubo (STAND_CUES.blow.fist): a direita junto da boca, o polegar para o
    // rosto e o bocal saindo um dedo dela, nos lábios; a esquerda uns 24 cm à frente, no mesmo tubo,
    // que sai reto para a frente, na altura da boca. Os cotovelos descem, a direita mais aberta. A
    // cabeça avança um pouco (o olho corre pelo bambu), o peito enche e, na deixa, o sopro: um "fft"
    // curto que fecha o peito e dá um tranquinho para a frente, com a mira junto. Segura a mira um
    // instante e desce os braços. Os pés não saem do lugar.
    // Os ângulos dos braços saem de uma busca (IK) com o esqueleto: o bocal na boca, o tubo reto e o
    // punho esquerdo no tubo, para cada pose do tronco
    blow: makeClip(
      'blow',
      (() => {
        // Subindo: o tubo já nas mãos, apontando para a frente e para baixo, a 20 cm da boca
        const lift = with_(idleA, {
          spine: [2, 0, 0],
          upperArm_R: [-21, 30, -6],
          forearm_R: [-105, 19, 0],
          hand_R: [-32, 4, 11],
          upperArm_L: [-37, -23, -1],
          forearm_L: [-75, -14, 0],
          hand_L: [-19, -11, 12],
        });
        // A mira: o bocal na boca, o tubo reto à frente, a cabeça avançada, o peito cheio
        const aimTorso: Pose = { spine: [5, 0, 0], chest: [-4, 0, 0], neck: [7, 0, 0], head: [-6, 0, 0] };
        const aim = with_(idleA, {
          ...aimTorso,
          upperArm_R: [-56, 37, -9],
          forearm_R: [-128, 9, 0],
          hand_R: [9, 3, 3],
          upperArm_L: [-60, -13, -14],
          forearm_L: [-86, -7, 0],
          hand_L: [-5, -3, -1],
        });
        // Puxando o ar, um tiquinho mais de peito
        const inhale = with_(aim, { chest: [-7, 0, 0], head: [-7, 0, 0], upperArm_R: [-56, 36, -8], hand_R: [12, 3, 4], upperArm_L: [-58, -13, -14], forearm_L: [-87, -5, 0] });
        // O sopro: o peito fecha e o corpo vai um tiquinho para a frente, com a mira junto
        const puff = with_(aim, {
          spine: [7, 0, 0],
          chest: [5, 0, 0],
          neck: [8, 0, 0],
          head: [-4, 0, 0],
          upperArm_R: [-58, 37, -15],
          forearm_R: [-126, 10, 0],
          hand_R: [1, 3, 6],
          upperArm_L: [-68, -12, -14],
          forearm_L: [-82, -9, 0],
          hand_L: [-12, -4, -1],
        });
        const after = with_(aim, { chest: [1, 0, 0], upperArm_R: [-58, 37, -11], forearm_R: [-126, 10, 0], hand_R: [6, 3, 4], upperArm_L: [-65, -14, -12], forearm_L: [-84, -7, 0], hand_L: [-8, -3, -2] });
        // Descendo os braços com o tubo apontado para o chão à frente
        const lower = with_(idleA, {
          spine: [2, 0, 0],
          upperArm_R: [-6, 27, -2],
          forearm_R: [-100, 28, 0],
          hand_R: [-44, 2, 12],
          upperArm_L: [-20, -23, -1],
          forearm_L: [-82, -16, 0],
          hand_L: [-19, -11, 12],
        });
        return [
          [0, idleA],
          [0.16, lift],
          [0.3, aim],
          [0.38, inhale],
          [0.44, puff],
          [0.54, after],
          [0.74, aim],
          [0.96, lower],
          [1.2, idleA],
        ] as [number, Pose][];
      })(),
      { plant: true },
    ),
    // --- fim do dardo de sono ---
    // --- makibishi (agente "Makibishi"): o lance por baixo ---
    // Jogar os estrepes: dobra um pouco os joelhos e inclina, o peito gira para a direita com o
    // braço direito estendido para trás, baixo (o esquerdo à frente, equilibrando); o braço passa
    // rente à coxa e solta o punhado à frente, na altura do quadril (a deixa), e sobe um pouco no
    // embalo; os pés não saem do lugar
    scatter: (() => {
      // Pernas de agachamento leve (o pé fica chato: pé = -(coxa + canela))
      const low: Pose = { thigh_L: [-30, 0, 7], thigh_R: [-30, 0, -7], shin_L: [52, 0, 0], shin_R: [52, 0, 0], foot_L: [-22, 0, 0], foot_R: [-22, 0, 0] };
      const rising: Pose = { thigh_L: [-16, 0, 6], thigh_R: [-16, 0, -6], shin_L: [30, 0, 0], shin_R: [30, 0, 0], foot_L: [-14, 0, 0], foot_R: [-14, 0, 0] };
      const wind = with_(idleA, {
        ...low,
        spine: [16, -8, 0],
        chest: [4, -10, 0],
        head: [6, 14, 0],
        upperArm_R: [34, 0, -14],
        forearm_R: [-16, 0, 0],
        hand_R: [18, 0, 0],
        upperArm_L: [-30, 0, 12],
        forearm_L: [-30, 0, 0],
      });
      const release = with_(idleA, {
        ...low,
        spine: [18, 6, 0],
        chest: [4, 8, 0],
        head: [8, -8, 0],
        upperArm_R: [-52, 0, -6],
        forearm_R: [-8, 0, 0],
        hand_R: [-26, 0, 0],
        upperArm_L: [-6, 0, 14],
        forearm_L: [-36, 0, 0],
      });
      const follow = with_(release, { ...rising, spine: [12, 8, 0], head: [6, -6, 0], upperArm_R: [-72, 0, -2], forearm_R: [-14, 0, 0], hand_R: [-30, 0, 0] });
      return makeClip(
        'scatter',
        [
          [0, idleA],
          [0.2, wind],
          [0.32, release],
          [0.5, follow],
          [0.95, idleA],
        ],
        { plant: true },
      );
    })(),
    // --- fim da makibishi ---
    climb: makeClip('climb', [
      [0, hangA],
      [0.18, climbPull],
      [0.38, climbPush],
      [0.7, climbStep],
      [1, idleA],
    ]),
  };
}

/**
 * As camadas aditivas: cada clipe vira a diferença para a primeira pose (idleA), somada por cima do
 * que estiver tocando. Duração = a do movimento inteiro (descer e voltar).
 */
export function createNagiOverlays(): Record<NagiOverlay, THREE.AnimationClip> {
  const additive = (clip: THREE.AnimationClip): THREE.AnimationClip => THREE.AnimationUtils.makeClipAdditive(clip, 0);
  // As mantidas são ciclos que não passam por idleA: a diferença é medida contra uma idleA parada
  const rest = makeClip(
    'rest',
    [
      [0, idleA],
      [1, idleA],
    ],
    { bones: UPPER_BODY },
  );
  const held = (name: string, duration: number, poses: Pose[]): THREE.AnimationClip => {
    const keys: [number, Pose][] = poses.map((p, i) => [(i / poses.length) * duration, p]);
    keys.push([duration, poses[0]]);
    return THREE.AnimationUtils.makeClipAdditive(makeClip(name, keys, { loop: true, bones: UPPER_BODY }), 0, rest);
  };
  // As pernas e os quadris da Guarda parada, contra as de idleA (os pés ficam plantados)
  const legs: ClipOptions = { bones: [...LEG_L, ...LEG_R], hipsTrack: true, plant: true };
  const still = (name: string, pose: Pose): THREE.AnimationClip =>
    makeClip(name, [
      [0, pose],
      [1, pose],
    ], legs);
  // A Guarda contra a passada de lado (guardTop já leva as mãos à frente): somada a ela dá a mesma Guarda
  const sideRest = makeClip(
    'sideRest',
    [
      [0, with_(idleA, guardTop)],
      [1, with_(idleA, guardTop)],
    ],
    { bones: UPPER_BODY },
  );
  const guardLoop = (): [number, Pose][] => [
    [0, guardHold],
    [1.2, guardHoldB],
    [2.4, guardHold],
  ];
  const T = defenseConfig.guardBreakTime;
  return {
    hurt: additive(
      makeClip(
        'hurt',
        [
          [0, idleA],
          [0.07, hurtHit],
          [0.2, hurtHold],
          [0.55, idleA],
        ],
        { bones: UPPER_BODY },
      ),
    ),
    wary: held('wary', 3, [waryA, waryB]),
    teeter: held('teeter', 1.2, [teeterA, teeterB]),
    pant: held('pant', 0.7, [pantIn, pantOut]),
    wade: held('wade', 1.6, [wadeA, wadeB]),
    wallTouchL: held('wallTouchL', 3, [wallLean, wallLeanB]),
    wallTouchR: held('wallTouchR', 3, [mirror(wallLean), mirror(wallLeanB)]),
    rideLeanL: held('rideLeanL', 2, [rideLean, rideLeanB]),
    rideLeanR: held('rideLeanR', 2, [mirror(rideLean), mirror(rideLeanB)]),
    turnStepL: additive(
      makeClip(
        'turnStepL',
        [
          [0, idleA],
          [0.13, stepLiftL],
          [0.32, idleA],
        ],
        { bones: LEG_L },
      ),
    ),
    turnStepR: additive(
      makeClip(
        'turnStepR',
        [
          [0, idleA],
          [0.13, mirror(stepLiftL)],
          [0.32, idleA],
        ],
        { bones: LEG_R },
      ),
    ),
    guard: THREE.AnimationUtils.makeClipAdditive(makeClip('guard', guardLoop(), { loop: true, bones: UPPER_BODY }), 0, rest),
    guardSide: THREE.AnimationUtils.makeClipAdditive(makeClip('guardSide', guardLoop(), { loop: true, bones: UPPER_BODY }), 0, sideRest),
    guardStance: THREE.AnimationUtils.makeClipAdditive(still('guardStance', guardFeet), 0, still('legsRest', idleA)),
    // Os pulsos da Guarda: a diferença para a Guarda levantada (a camada `guard` já está por baixo)
    parry: additive(
      makeClip(
        'parry',
        [
          [0, guardHold],
          [0.08, parryFlick],
          [0.16, parryFlick],
          [0.4, guardHold],
        ],
        { bones: UPPER_BODY },
      ),
    ),
    blockHit: additive(
      makeClip(
        'blockHit',
        [
          [0, guardHold],
          [0.05, blockJolt],
          [0.3, guardHold],
        ],
        { bones: UPPER_BODY },
      ),
    ),
    // A quebra começa da pose parada: a camada `guard` desce enquanto esta sobe
    guardBreak: additive(
      makeClip(
        'guardBreak',
        [
          [0, idleA],
          [0.09 * T, breakFlung],
          [0.3 * T, breakSlump],
          [0.52 * T, breakSway],
          [0.74 * T, breakSlump],
          [T, idleA],
        ],
        { bones: [...UPPER_BODY, ...LEG_L, ...LEG_R], hipsTrack: true, plant: true },
      ),
    ),
    reach: additive(
      makeClip(
        'reach',
        [
          [0, idleA],
          [0.2, reachDown],
          [0.28, reachDown],
          [0.55, idleA],
        ],
        { bones: UPPER_BODY },
      ),
    ),
  };
}
