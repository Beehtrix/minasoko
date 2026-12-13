import * as THREE from 'three';
import { noise } from '../core/noise';
import { RAPIER, type Physics } from '../core/physics';
import { cameraConfig as cfg, lockOnConfig, playerConfig } from '../data/config';

/** Tremor da câmera: giro máximo (rad), rapidez do ruído e quanto trauma some por segundo. */
const SHAKE_ANGLE = 0.035;
const SHAKE_RATE = 24;
const SHAKE_DECAY = 2.2;

/** O que a câmera quer agora, pelo movimento dela: campo de visão a mais (graus) e inclinação (rad). */
export function cameraMotion(speed: number, yawRate: number, reduced: boolean): { fov: number; roll: number } {
  if (reduced) return { fov: 0, roll: 0 };
  const t = THREE.MathUtils.clamp((speed - playerConfig.jogSpeed) / (playerConfig.runSpeed - playerConfig.jogSpeed), 0, 1);
  const max = cfg.rollMax * (Math.PI / 180);
  return {
    fov: cfg.fovKick * t * t * (3 - 2 * t),
    // Virando para a esquerda dela (yaw subindo), a câmera inclina para a esquerda também
    roll: THREE.MathUtils.clamp(yawRate * speed * cfg.rollGain, -max, max),
  };
}

/** O empurrão (m/s por m de `landDip`) que a mola do pouso leva: com ele, o fundo fica perto de `landDip`. */
export const LAND_KICK = 30;

/** Mola do pouso: a mira desce (`dip` < 0) e volta, sem passar muito do ponto. Devolve [dip, velocidade]. */
export function stepLandSpring(dip: number, vel: number, dt: number): [number, number] {
  const STIFF = 120;
  const DAMP = 16;
  const v = vel + (-STIFF * dip - DAMP * vel) * dt;
  return [dip + v * dt, v];
}

/** Se o alvo pula mais que isto (m) de um quadro para o outro, foi teleporte: a câmera vai junto. */
const SNAP_JUMP = 3;

/** Passo (rad) com que a câmera procura a inclinação que deixa o corpo à vista. */
const LIFT_STEP = 0.075;

/**
 * Câmera em terceira pessoa orbitando o jogador.
 * Faz um shape cast (esfera) do alvo até a câmera para não atravessar paredes. Se algo baixo tapa o
 * corpo dela com o peito à vista (uma pedra entre as duas), sobe um pouco por cima em vez de chegar perto.
 */
export class CameraRig {
  yaw = 0;
  pitch = 0.35;
  /** Eixo vertical invertido (configuração do jogador). */
  invertY = false;
  private currentDistance = cfg.distance;
  private readonly target = new THREE.Vector3();
  private readonly smoothTarget = new THREE.Vector3();
  private readonly lastTarget = new THREE.Vector3();
  private readonly dir = new THREE.Vector3();
  private readonly probe: RAPIER.Ball;
  /** Inclinação a mais (rad) agora, para olhar por cima do que tapa o corpo. */
  private lift = 0;
  private readonly hips = new THREE.Vector3();
  private readonly eye = new THREE.Vector3();
  private readonly ray = new RAPIER.Ray({ x: 0, y: 0, z: 0 }, { x: 0, y: 1, z: 0 });
  private initialized = false;
  /** Tremor (0 a 1): sobe com `shake` e assenta sozinho. Com reduzir movimento, nada treme. */
  private trauma = 0;
  private time = 0;
  reducedMotion = false;
  /** Força da tremida escolhida pelo jogador (configurações → acessibilidade), de 0 a 1: multiplica cada tranco. */
  shakeScale = 1;
  /** Graus a mais no campo de visão agora (correndo); quem aplica é o main, sobre o das configurações. */
  fovKick = 0;
  private roll = 0;
  private dip = 0;
  private dipVel = 0;
  private lastFacing: number | null = null;
  /**
   * A mira travada (player/lock-on.ts): onde está o alvo. A câmera vai para trás dela, do lado
   * oposto ao alvo, e enquadra os dois. null: a câmera é do jogador.
   */
  lockFocus: THREE.Vector3 | null = null;
  /**
   * Conversa: onde está quem fala com ela. A câmera chega mais perto, vai para o lado das costas
   * dela e mira entre os dois, para os dois rostos aparecerem. Vale mais que a mira travada.
   */
  talkFocus: THREE.Vector3 | null = null;
  /** O alcance da câmera agora: vai aos poucos até o da conversa (perto) ou o de sempre. */
  private reach = cfg.distance;

  constructor(
    readonly camera: THREE.PerspectiveCamera,
    private readonly physics: Physics,
    private readonly ignore: RAPIER.RigidBody,
  ) {
    this.probe = new RAPIER.Ball(cfg.collisionRadius);
  }

  /**
   * O movimento dela neste quadro: velocidade no plano (m/s) e para onde está virada (yaw).
   * Chamar antes de `update`.
   */
  follow(speed: number, facing: number, frameDt: number): void {
    const yawRate = this.lastFacing === null || frameDt <= 0 ? 0 : Math.atan2(Math.sin(facing - this.lastFacing), Math.cos(facing - this.lastFacing)) / frameDt;
    this.lastFacing = facing;
    const want = cameraMotion(speed, yawRate, this.reducedMotion);
    this.fovKick += (want.fov - this.fovKick) * (1 - Math.exp(-3 * frameDt));
    this.roll += (want.roll - this.roll) * (1 - Math.exp(-5 * frameDt));
    [this.dip, this.dipVel] = stepLandSpring(this.dip, this.dipVel, Math.min(frameDt, 1 / 30));
  }

  /** Pouso (força de 0 a 1): a mira desce e volta como mola. */
  land(strength: number): void {
    if (this.reducedMotion) return;
    this.dipVel -= THREE.MathUtils.clamp(strength, 0, 1) * cfg.landDip * LAND_KICK;
  }

  /** Um tranco na câmera (o golpe que ela levou): `strength` de 0 a 1. */
  shake(strength: number): void {
    if (this.reducedMotion || this.shakeScale <= 0) return;
    this.trauma = Math.min(1, this.trauma + strength * this.shakeScale);
  }

  addLook(dx: number, dy: number): void {
    this.yaw -= dx * cfg.sensitivity;
    this.pitch = THREE.MathUtils.clamp(this.pitch + (this.invertY ? -dy : dy) * cfg.sensitivity, cfg.minPitch, cfg.maxPitch);
  }

  private setDir(pitch: number): void {
    const cp = Math.cos(pitch);
    this.dir.set(Math.sin(this.yaw) * cp, Math.sin(pitch), Math.cos(this.yaw) * cp).normalize();
  }

  /** A linha de `from` até `to` passa sem bater em nada (fora ela mesma e os sensores)? */
  private clear(from: THREE.Vector3, to: THREE.Vector3): boolean {
    const d = to.clone().sub(from);
    const len = d.length();
    if (len < 1e-3) return true;
    d.divideScalar(len);
    this.ray.origin = { x: from.x, y: from.y, z: from.z };
    this.ray.dir = { x: d.x, y: d.y, z: d.z };
    const hit = this.physics.world.castRay(this.ray, len, true, RAPIER.QueryFilterFlags.EXCLUDE_SENSORS, undefined, undefined, this.ignore);
    return hit === null;
  }

  /**
   * Quanta inclinação a mais deixa o corpo dela (o quadril) à vista da câmera. Zero se já está à
   * vista, ou se o peito também está tapado (uma parede: aí quem resolve é a câmera chegar perto).
   */
  private clearLift(heightOffset: number): number {
    this.hips.copy(this.smoothTarget);
    this.hips.y -= cfg.height + heightOffset - cfg.occlusionHipHeight;
    const eyeAt = (pitch: number): THREE.Vector3 => {
      this.setDir(Math.min(cfg.maxPitch, pitch));
      return this.eye.copy(this.smoothTarget).addScaledVector(this.dir, this.currentDistance);
    };
    if (this.clear(this.hips, eyeAt(this.pitch))) return 0;
    if (!this.clear(this.smoothTarget, this.eye)) return 0;
    for (let extra = LIFT_STEP; extra <= cfg.occlusionLiftMax + 1e-6; extra += LIFT_STEP) {
      if (this.pitch + extra > cfg.maxPitch) break;
      if (this.clear(this.hips, eyeAt(this.pitch + extra))) return extra;
    }
    return 0; // nem subindo tudo aparece: deixa como está
  }

  /** `heightOffset` abaixa o ponto de mira (ex.: ao agachar). */
  update(focus: THREE.Vector3, frameDt: number, heightOffset = 0): void {
    this.target.set(focus.x, focus.y + cfg.height + heightOffset + this.dip, focus.z);
    if (this.talkFocus) {
      this.target.x += (this.talkFocus.x - focus.x) * cfg.talkBetween;
      this.target.z += (this.talkFocus.z - focus.z) * cfg.talkBetween;
      this.target.y -= cfg.talkDrop;
    }
    if (!this.initialized || this.target.distanceToSquared(this.lastTarget) > SNAP_JUMP * SNAP_JUMP) {
      // Primeira vez, ou ela foi teleportada (voltou da água funda, renasceu): a câmera vai junto,
      // sem varrer o caminho por dentro de morros e casas
      this.smoothTarget.copy(this.target);
      this.currentDistance = this.reach = this.talkFocus ? cfg.talkDistance : cfg.distance;
      this.initialized = true;
    } else {
      this.smoothTarget.lerp(this.target, 1 - Math.exp(-cfg.followLerp * frameDt));
    }
    this.lastTarget.copy(this.target);

    // Conversa: o giro vai para trás dela, meio de lado (o lado mais perto de onde a câmera já
    // está), e a inclinação desce quase à altura dos olhos
    if (this.talkFocus) {
      const dx = this.talkFocus.x - focus.x;
      const dz = this.talkFocus.z - focus.z;
      if (dx * dx + dz * dz > 0.04) {
        const back = Math.atan2(dx, dz) + Math.PI;
        const turn = (w: number): number => Math.atan2(Math.sin(w - this.yaw), Math.cos(w - this.yaw));
        const a = turn(back + cfg.talkSide);
        const b = turn(back - cfg.talkSide);
        const k = 1 - Math.exp(-cfg.talkTurn * frameDt);
        this.yaw += (Math.abs(a) <= Math.abs(b) ? a : b) * k;
        this.pitch += (cfg.talkPitch - this.pitch) * k;
      }
    }
    // Mira travada: o giro vai sozinho para trás dela (do lado oposto ao alvo) e a inclinação assenta
    else if (this.lockFocus) {
      const dx = focus.x - this.lockFocus.x;
      const dz = focus.z - this.lockFocus.z;
      if (dx * dx + dz * dz > 1.2 * 1.2) {
        const want = Math.atan2(dx, dz);
        const k = 1 - Math.exp(-lockOnConfig.cameraTurn * frameDt);
        this.yaw += Math.atan2(Math.sin(want - this.yaw), Math.cos(want - this.yaw)) * k;
        this.pitch += (lockOnConfig.cameraPitch - this.pitch) * (1 - Math.exp(-2 * frameDt));
      }
    }

    // Algo baixo tapando o corpo: a câmera sobe por cima (rápido), e desce de volta devagar
    const want = this.clearLift(heightOffset);
    this.lift += (want - this.lift) * (1 - Math.exp(-(want > this.lift ? 8 : 1.5) * frameDt));

    // Direção do alvo para a câmera
    this.setDir(Math.min(cfg.maxPitch, this.pitch + this.lift));

    // Na conversa a câmera chega perto aos poucos, e se afasta de novo aos poucos depois
    this.reach += ((this.talkFocus ? cfg.talkDistance : cfg.distance) - this.reach) * (1 - Math.exp(-2.5 * frameDt));
    // Colisão: até onde a esfera vai antes de bater em algo
    let allowed = this.reach;
    const hit = this.physics.world.castShape(
      this.smoothTarget,
      { x: 0, y: 0, z: 0, w: 1 },
      this.dir,
      this.probe,
      0,
      this.reach,
      true,
      RAPIER.QueryFilterFlags.EXCLUDE_SENSORS,
      undefined,
      undefined,
      this.ignore,
    );
    if (hit) allowed = Math.max(cfg.minDistance, hit.time_of_impact);

    // Aproxima rápido (evita clipping), afasta devagar (evita "pulos")
    const k = allowed < this.currentDistance ? 1 : 1 - Math.exp(-4 * frameDt);
    this.currentDistance += (allowed - this.currentDistance) * k;

    this.camera.position.copy(this.smoothTarget).addScaledVector(this.dir, this.currentDistance);
    this.camera.lookAt(this.smoothTarget);
    if (this.roll !== 0) this.camera.rotateZ(this.roll);

    // Tremor: o quadrado do trauma (o fraco quase não se vê), em ruído (nunca o mesmo vai e vem)
    this.time += frameDt;
    if (this.trauma > 0) {
      const k = this.trauma * this.trauma * SHAKE_ANGLE;
      const t = this.time * SHAKE_RATE;
      this.camera.rotateX(noise.noise1(t) * k);
      this.camera.rotateY(noise.noise1(t + 31) * k);
      this.camera.rotateZ(noise.noise1(t + 67) * k * 0.6);
      this.trauma = Math.max(0, this.trauma - frameDt * SHAKE_DECAY);
    }
  }
}
