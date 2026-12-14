import * as THREE from 'three';
import { MELEE, NO_DEFENSE, UNGUARDABLE, resolveDefense, type DefenseOutcome, type NagiDefense } from './defense';
import { RAPIER, type Physics } from '../core/physics';
import { trainingConfig as cfg } from '../data/config';
import { retroMaterial } from '../render/retro-material';
import type { BuildingModel } from '../world/buildings';
import type { CombatTarget, Hit } from './targets';
import { trainingPieces, type TrainingEvent, type TrainingSpot } from './training-dummy';

/** idle: gira devagar · warn: para e chacoalha (o aviso) · swing: a volta rápida · settle: freando */
export type SpinnerPhase = 'idle' | 'warn' | 'swing' | 'settle';

/** O corpo da Nagi, para o braço saber se acerta. */
export interface SpinnerVictim {
  /** Os pés. */
  x: number;
  y: number;
  z: number;
  radius: number;
  /** Altura da cápsula agora (agachada e rolando é baixa). */
  height: number;
  /** Nos iframes do rolamento: o braço passa sem acertar (ou é esquiva perfeita, logo no começo dele). */
  dodging: boolean;
  /** A guarda dela (combat/defense.ts): o braço alto se apara e bloqueia; o baixo só se pula. */
  defense?: NagiDefense;
}

/** Um golpe do braço que tocou a Nagi: para onde empurra e o que a defesa dela fez. */
export interface SpinnerStrike {
  dirX: number;
  dirZ: number;
  outcome: DefenseOutcome;
  /** Onde o braço tocou nela (a faísca do aparo, o clarão). */
  x: number;
  y: number;
  z: number;
}

/** Um braço que passa pelo corpo dela: para onde empurra e qual dos dois. */
export interface SpinnerTouch {
  dirX: number;
  dirZ: number;
  /** O alto se apara e bloqueia; o baixo só se pula. */
  high: boolean;
}

/** As medidas do giratório (m): o modelo do Blender segue as mesmas. */
export const SPINNER_SIZE = {
  postRadius: 0.09,
  postHeight: 1.75,
  armRadius: 0.05,
  collarRadius: 0.14,
};

/** Abaixo disto (rad/s) o braço só encosta, não machuca. */
const HARMLESS = 3;
/** Aparado, o braço volta para trás com esta fração do giro (e logo freia: já não machuca). */
const RICOCHET = 0.3;
const WOOD = '#6a5240';
const BAMBOO = '#a9a462';
const STRAW = '#c4a96b';
const ROPE = '#5b4632';

/** O giratório provisório (sem o .glb): poste, dois colares e os dois braços de bambu com a ponta de palha. */
function placeholderSpinner(): { post: THREE.Object3D; arms: THREE.Object3D } {
  const s = SPINNER_SIZE;
  const wood = retroMaterial({ color: WOOD });
  const bamboo = retroMaterial({ color: BAMBOO });
  const straw = retroMaterial({ color: STRAW });
  const rope = retroMaterial({ color: ROPE });
  const post = new THREE.Mesh(new THREE.CylinderGeometry(s.postRadius, s.postRadius * 1.2, s.postHeight, 8), wood);
  post.position.y = s.postHeight / 2;
  post.name = 'post';
  const arms = new THREE.Group();
  arms.name = 'arms';
  // O braço alto aponta para +z do modelo; o baixo, para -z
  for (const [h, dir] of [
    [cfg.spinnerHighArm, 1],
    [cfg.spinnerLowArm, -1],
  ] as const) {
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(s.collarRadius, s.collarRadius, 0.16, 10), rope);
    collar.position.y = h;
    const arm = new THREE.Mesh(new THREE.CylinderGeometry(s.armRadius, s.armRadius * 1.2, cfg.spinnerArmLength, 6), bamboo);
    arm.rotation.x = Math.PI / 2;
    arm.position.set(0, h, (dir * cfg.spinnerArmLength) / 2);
    const pad = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.32, 8), straw);
    pad.rotation.x = Math.PI / 2;
    pad.position.set(0, h, dir * (cfg.spinnerArmLength - 0.18));
    arms.add(collar, arm, pad);
  }
  return { post, arms };
}

/**
 * Boneco giratório, o que revida: um poste com dois braços de bambu num eixo só. O alto (que se
 * desvia agachando ou rolando por baixo) e o baixo (que se desvia pulando) ficam um de cada lado.
 * Gira devagar, para, chacoalha (o aviso) e dá uma volta e meia rápida; aí o braço machuca. Bater
 * nele durante o aviso adia a volta rápida, uma vez por aviso.
 */
export class TrainingSpinner implements CombatTarget {
  readonly object = new THREE.Group();
  readonly position: THREE.Vector3;
  readonly radius = SPINNER_SIZE.collarRadius + 0.06;
  readonly height = SPINNER_SIZE.postHeight;
  readonly lockable = true;
  readonly alive = true;
  phase: SpinnerPhase = 'idle';
  /** O giro dos braços (rad, yaw do braço alto) e a velocidade dele (rad/s; positivo = sentido de +yaw). */
  angle: number;
  omega = 0;
  /** Quantas vezes ele acertou a Nagi, quantas levou golpe dela e quantas ela o aparou. */
  strikes = 0;
  hits = 0;
  parries = 0;
  private readonly tilt = new THREE.Group();
  private readonly model = new THREE.Group();
  private readonly arms: THREE.Object3D;
  private readonly materials: THREE.MeshLambertMaterial[] = [];
  private readonly collider: RAPIER.Collider;
  private readonly events: TrainingEvent[] = [];
  /** Segundos que faltam na parte do ritmo de agora (a volta rápida conta o giro, não o tempo). */
  private clock: number;
  private turned = 0;
  private delayed = false;
  /** Depois de acertar, um tempo sem acertar de novo. */
  private cooldown = 0;
  private flash = 0;
  private wobble = 0;
  private wobbleVel = 0;
  private time = 0;
  private seed: number;

  constructor(
    spot: TrainingSpot,
    private readonly physics: Physics,
    model: BuildingModel | null = null,
  ) {
    this.position = new THREE.Vector3(spot.x, spot.y, spot.z);
    this.angle = spot.yaw;
    this.seed = Math.abs(Math.sin(spot.x * 12.9898 + spot.z * 78.233)) % 1;
    this.clock = THREE.MathUtils.lerp(cfg.spinnerIdleTime[0], cfg.spinnerIdleTime[1], this.seed);
    this.object.name = 'training-spinner';
    this.object.position.copy(this.position);
    const pieces = trainingPieces(model, 'post', 'arms');
    const { post, arms } = pieces ? { post: pieces[0], arms: pieces[1] } : placeholderSpinner();
    this.model.add(post, arms);
    this.arms = arms;
    this.tilt.add(this.model);
    this.object.add(this.tilt);
    this.object.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      const own = (mesh.material as THREE.Material).clone() as THREE.MeshLambertMaterial;
      this.materials.push(own);
      mesh.material = own;
    });
    const half = this.height / 2;
    this.collider = physics.world.createCollider(RAPIER.ColliderDesc.cylinder(half, SPINNER_SIZE.collarRadius).setTranslation(spot.x, spot.y + half, spot.z));
  }

  /** Pula para a volta rápida já (o painel de debug e os testes). */
  swingNow(): void {
    this.enter('swing');
  }

  /** O braço machuca agora? */
  get dangerous(): boolean {
    return Math.abs(this.omega) >= HARMLESS;
  }

  takeHit(hit: Hit): boolean {
    this.hits++;
    this.flash = 1;
    this.wobbleVel += 4 * Math.min(1, hit.knockback / 6);
    // Apanhando no aviso, ele demora a soltar a volta rápida (uma vez por aviso)
    if (this.phase === 'warn' && !this.delayed) {
      this.delayed = true;
      this.clock += cfg.spinnerDelay;
    }
    this.events.push({ kind: 'hit', x: hit.x, y: hit.y, z: hit.z, dirX: hit.dirX, dirZ: hit.dirZ, strength: Math.min(1, hit.damage / 2) * 0.6 });
    return true;
  }

  /**
   * Passo fixo: o ritmo, o giro e o braço contra a Nagi. Devolve o golpe se um braço a tocou neste
   * passo (null se não): para onde empurra e o que a guarda dela fez (combat/defense.ts). O braço
   * alto se apara e bloqueia; o baixo só se pula. Aparado, o braço ricocheteia e a volta rápida acaba.
   */
  fixedUpdate(dt: number, victim: SpinnerVictim | null): SpinnerStrike | null {
    this.time += dt;
    this.cooldown = Math.max(0, this.cooldown - dt);
    const approach = (want: number, rate: number): void => {
      this.omega += (want - this.omega) * (1 - Math.exp(-rate * dt));
    };
    switch (this.phase) {
      case 'idle':
        approach(cfg.spinnerIdleSpeed, 2);
        if ((this.clock -= dt) <= 0) this.enter('warn');
        break;
      case 'warn':
        approach(0, 9);
        if ((this.clock -= dt) <= 0) this.enter('swing');
        break;
      case 'swing':
        approach(cfg.spinnerSwingSpeed, 12);
        this.turned += Math.abs(this.omega) * dt;
        if (this.turned >= cfg.spinnerSwingTurns * Math.PI * 2) this.enter('settle');
        break;
      case 'settle':
        approach(cfg.spinnerIdleSpeed, 2.5);
        if ((this.clock -= dt) <= 0) this.enter('idle');
        break;
    }
    this.angle += this.omega * dt;
    // O balanço de quando apanha (uma mola só, para o lado de fora)
    this.wobbleVel += (-90 * this.wobble - 7 * this.wobbleVel) * dt;
    this.wobble += this.wobbleVel * dt;
    // Rolando também testa o toque: o braço que pegaria logo no começo do rolamento é esquiva perfeita
    if (!victim || !this.dangerous || this.cooldown > 0) return null;
    const touch = this.armHits(victim);
    if (!touch) return null;
    const outcome = resolveDefense(
      victim.defense ?? NO_DEFENSE,
      touch.high ? MELEE : UNGUARDABLE,
      victim.dodging,
      this.position.x - victim.x,
      this.position.z - victim.z,
    );
    // Nos iframes sem ser perfeita: só não pega (pode pegar ainda, se o rolamento acabar no caminho)
    if (!outcome) return null;
    this.cooldown = 0.6;
    const at = { x: victim.x, y: victim.y + victim.height * 0.6, z: victim.z };
    if (outcome === 'hit') {
      this.strikes++;
      this.events.push({ kind: 'strike', ...at, dirX: touch.dirX, dirZ: touch.dirZ, strength: 1 });
    } else if (outcome === 'parried') this.ricochet(at, touch);
    // Bloqueado e esquiva perfeita: o som e o efeito são de quem recebe (receiveStrike do main.ts)
    return { dirX: touch.dirX, dirZ: touch.dirZ, outcome, ...at };
  }

  /** Aparado: o braço bate na lâmina e volta, freando; o poste chacoalha. Acaba a volta rápida. */
  private ricochet(at: { x: number; y: number; z: number }, touch: SpinnerTouch): void {
    this.parries++;
    this.omega *= -RICOCHET;
    this.wobbleVel += 3;
    this.flash = 0.6;
    this.enter('settle');
    this.events.push({ kind: 'deflect', ...at, dirX: -touch.dirX, dirZ: -touch.dirZ, strength: 1 });
  }

  /** Algum braço passa pelo corpo dela? Devolve para onde o braço a empurra, e qual braço. */
  armHits(v: SpinnerVictim): SpinnerTouch | null {
    const r = SPINNER_SIZE.armRadius;
    const rx = v.x - this.position.x;
    const rz = v.z - this.position.z;
    for (const [h, offset, high] of [
      [cfg.spinnerHighArm, 0, true],
      [cfg.spinnerLowArm, Math.PI, false],
    ] as const) {
      const y = this.position.y + h;
      if (y + r < v.y || y - r > v.y + v.height) continue;
      const a = this.angle + offset;
      const ax = Math.sin(a);
      const az = Math.cos(a);
      // O ponto do braço mais perto do centro dela
      const along = THREE.MathUtils.clamp(rx * ax + rz * az, 0, cfg.spinnerArmLength);
      const dx = rx - ax * along;
      const dz = rz - az * along;
      if (dx * dx + dz * dz > (v.radius + r) ** 2) continue;
      // Para onde o braço anda (a tangente do giro), com um pouco para fora
      const spin = Math.sign(this.omega) || 1;
      const tx = Math.cos(a) * spin;
      const tz = -Math.sin(a) * spin;
      const px = tx * 0.8 + ax * 0.6;
      const pz = tz * 0.8 + az * 0.6;
      const len = Math.hypot(px, pz) || 1;
      return { dirX: px / len, dirZ: pz / len, high };
    }
    return null;
  }

  private enter(phase: SpinnerPhase): void {
    this.phase = phase;
    const p = this.position;
    if (phase === 'idle') this.clock = THREE.MathUtils.lerp(cfg.spinnerIdleTime[0], cfg.spinnerIdleTime[1], (this.seed = (this.seed * 7.13 + 0.37) % 1));
    else if (phase === 'warn') {
      this.clock = cfg.spinnerWarnTime;
      this.delayed = false;
      this.events.push({ kind: 'warn', x: p.x, y: p.y + cfg.spinnerHighArm, z: p.z, dirX: 0, dirZ: 0, strength: 0.7 });
    } else if (phase === 'swing') {
      this.turned = 0;
      this.events.push({ kind: 'swing', x: p.x, y: p.y + cfg.spinnerHighArm, z: p.z, dirX: 0, dirZ: 0, strength: 1 });
    } else this.clock = 0.7;
  }

  /** A cada quadro: os braços, o chacoalhar do aviso, o balanço e o clarão. */
  render(frameDt: number): void {
    // No aviso os braços tremem no eixo, cada vez mais
    const shaking = this.phase === 'warn' ? 0.05 * Math.min(1, (cfg.spinnerWarnTime - this.clock) / cfg.spinnerWarnTime + 0.4) : 0;
    this.arms.rotation.y = this.angle - this.model.rotation.y + Math.sin(this.time * 47) * shaking;
    this.tilt.rotation.set(this.wobble * 0.06 + Math.sin(this.time * 31) * shaking * 0.25, 0, Math.cos(this.time * 37) * shaking * 0.25);
    this.flash = Math.max(0, this.flash - frameDt / 0.14);
    const glow = this.flash * this.flash * 0.5;
    for (const m of this.materials) m.emissive.setRGB(glow, glow * 0.92, glow * 0.8);
  }

  takeEvents(): TrainingEvent[] {
    return this.events.splice(0);
  }

  dispose(): void {
    this.physics.world.removeCollider(this.collider, false);
    this.object.removeFromParent();
    for (const m of this.materials) m.dispose();
  }
}
