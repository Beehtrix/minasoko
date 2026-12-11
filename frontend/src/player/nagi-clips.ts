import * as THREE from 'three';
import { HIPS_HEIGHT, NAGI_BONES, type NagiBone } from './nagi-model';

/**
 * Clipes da Nagi feitos de poses-chave em código. Cada pose dá rotações em graus (x, y, z) por osso;
 * osso ausente = pose de descanso. Todo clipe tem trilha para todos os ossos, para que a mistura
 * entre clipes nunca "puxe" um osso para o descanso no meio de uma transição.
 * Convenções de rotação: ver nagi-model.ts.
 */
type Rot = [number, number, number];
export type Pose = Partial<Record<NagiBone, Rot>> & { hipsY?: number; hipsZ?: number };

export type NagiClipName =
  | 'idle'
  | 'walk'
  | 'run'
  | 'crouchIdle'
  | 'crouchWalk'
  | 'jump'
  | 'fall'
  | 'land'
  | 'hang'
  | 'shimmy'
  | 'climb';

const DEG = Math.PI / 180;

/** Espelha uma pose (esquerda ↔ direita). */
function mirror(p: Pose): Pose {
  const out: Pose = { hipsY: p.hipsY, hipsZ: p.hipsZ };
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

function makeClip(name: NagiClipName, keys: [number, Pose][]): THREE.AnimationClip {
  const times = keys.map((k) => k[0]);
  const duration = times[times.length - 1];
  const tracks: THREE.KeyframeTrack[] = [];
  const q = new THREE.Quaternion();
  const e = new THREE.Euler();
  for (const bone of NAGI_BONES) {
    const values: number[] = [];
    for (const [, pose] of keys) {
      const r = pose[bone] ?? [0, 0, 0];
      q.setFromEuler(e.set(r[0] * DEG, r[1] * DEG, r[2] * DEG));
      values.push(q.x, q.y, q.z, q.w);
    }
    tracks.push(new THREE.QuaternionKeyframeTrack(`${bone}.quaternion`, times, values));
  }
  const hips: number[] = [];
  for (const [, pose] of keys) hips.push(0, HIPS_HEIGHT + (pose.hipsY ?? 0), pose.hipsZ ?? 0);
  tracks.push(new THREE.VectorKeyframeTrack('hips.position', times, hips));
  return new THREE.AnimationClip(name, duration, tracks);
}

/** Ciclo: poses igualmente espaçadas, fechando na primeira. */
function cycle(name: NagiClipName, duration: number, poses: Pose[]): THREE.AnimationClip {
  const keys: [number, Pose][] = poses.map((p, i) => [(i / poses.length) * duration, p]);
  keys.push([duration, poses[0]]);
  return makeClip(name, keys);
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
const idleB = with_(idleA, {
  hipsY: -0.015,
  chest: [2.5, 0, 0],
  head: [-1.5, 0, 0],
  upperArm_L: [4, 0, 10],
  upperArm_R: [4, 0, -10],
});

const walkContact: Pose = {
  hipsY: -0.03,
  spine: [6, -6, 0],
  chest: [0, 10, 0],
  head: [-4, -4, 0],
  thigh_L: [-28, 0, 3],
  shin_L: [8, 0, 0],
  foot_L: [-5, 0, 0],
  thigh_R: [18, 0, -3],
  shin_R: [30, 0, 0],
  foot_R: [12, 0, 0],
  upperArm_L: [18, 0, 7],
  upperArm_R: [-20, 0, -7],
  forearm_L: [-20, 0, 0],
  forearm_R: [-35, 0, 0],
};
const walkPass: Pose = {
  hipsY: 0.02,
  spine: [6, 0, 0],
  head: [-4, 0, 0],
  thigh_L: [2, 0, 3],
  shin_L: [6, 0, 0],
  foot_L: [-2, 0, 0],
  thigh_R: [-12, 0, -3],
  shin_R: [60, 0, 0],
  foot_R: [10, 0, 0],
  upperArm_L: [2, 0, 7],
  upperArm_R: [-2, 0, -7],
  forearm_L: [-25, 0, 0],
  forearm_R: [-25, 0, 0],
};

const runContact: Pose = {
  hipsY: -0.04,
  spine: [14, -10, 0],
  chest: [0, 16, 0],
  head: [-12, -6, 0],
  thigh_L: [-50, 0, 3],
  shin_L: [25, 0, 0],
  foot_L: [-10, 0, 0],
  thigh_R: [30, 0, -3],
  shin_R: [75, 0, 0],
  foot_R: [25, 0, 0],
  upperArm_L: [40, 0, 10],
  upperArm_R: [-45, 0, -10],
  forearm_L: [-70, 0, 0],
  forearm_R: [-90, 0, 0],
};
const runPass: Pose = {
  hipsY: 0.05,
  spine: [14, 0, 0],
  head: [-12, 0, 0],
  thigh_L: [5, 0, 3],
  shin_L: [30, 0, 0],
  foot_L: [5, 0, 0],
  thigh_R: [-30, 0, -3],
  shin_R: [95, 0, 0],
  foot_R: [10, 0, 0],
  upperArm_L: [5, 0, 10],
  upperArm_R: [-5, 0, -10],
  forearm_L: [-80, 0, 0],
  forearm_R: [-80, 0, 0],
};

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

const crouchStep = with_(crouchA, {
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
  hipsY: -0.37,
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

/**
 * walk/run têm duração 1 (um ciclo = dois passos) para ficarem sincronizados na mistura.
 * climb tem duração 1 e é controlado pelo progresso da subida (não pelo tempo).
 */
export function createNagiClips(): Record<NagiClipName, THREE.AnimationClip> {
  return {
    idle: cycle('idle', 3, [idleA, idleB]),
    walk: cycle('walk', 1, [walkContact, walkPass, mirror(walkContact), mirror(walkPass)]),
    run: cycle('run', 1, [runContact, runPass, mirror(runContact), mirror(runPass)]),
    crouchIdle: cycle('crouchIdle', 2.4, [crouchA, crouchB]),
    crouchWalk: cycle('crouchWalk', 1, [crouchStep, crouchPass, mirror(crouchStep), mirror(crouchPass)]),
    jump: cycle('jump', 0.6, [jumpA, jumpB]),
    fall: cycle('fall', 0.8, [fallA, fallB]),
    land: makeClip('land', [
      [0, landDeep],
      [0.35, idleA],
    ]),
    hang: cycle('hang', 2.4, [hangA, hangB]),
    shimmy: cycle('shimmy', 0.8, [shimmyReach, hangA, mirror(shimmyReach), hangA]),
    climb: makeClip('climb', [
      [0, hangA],
      [0.18, climbPull],
      [0.38, climbPush],
      [0.7, climbStep],
      [1, idleA],
    ]),
  };
}
