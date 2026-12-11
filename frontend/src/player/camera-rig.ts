import * as THREE from 'three';
import { noise } from '../core/noise';
import { RAPIER, type Physics } from '../core/physics';
import { cameraConfig as cfg } from '../data/config';

/** Tremor da câmera: giro máximo (rad), rapidez do ruído e quanto trauma some por segundo. */
const SHAKE_ANGLE = 0.035;
const SHAKE_RATE = 24;
const SHAKE_DECAY = 2.2;

/**
 * Câmera em terceira pessoa orbitando o jogador.
 * Faz um shape cast (esfera) do alvo até a câmera para não atravessar paredes.
 */
export class CameraRig {
  yaw = 0;
  pitch = 0.35;
  /** Eixo vertical invertido (configuração do jogador). */
  invertY = false;
  private currentDistance = cfg.distance;
  private readonly target = new THREE.Vector3();
  private readonly smoothTarget = new THREE.Vector3();
  private readonly dir = new THREE.Vector3();
  private readonly probe: RAPIER.Ball;
  private initialized = false;
  /** Tremor (0 a 1): sobe com `shake` e assenta sozinho. Com reduzir movimento, nada treme. */
  private trauma = 0;
  private time = 0;
  reducedMotion = false;

  constructor(
    readonly camera: THREE.PerspectiveCamera,
    private readonly physics: Physics,
    private readonly ignore: RAPIER.RigidBody,
  ) {
    this.probe = new RAPIER.Ball(cfg.collisionRadius);
  }

  /** Um tranco na câmera (o golpe que ela levou): `strength` de 0 a 1. */
  shake(strength: number): void {
    if (this.reducedMotion) return;
    this.trauma = Math.min(1, this.trauma + strength);
  }

  addLook(dx: number, dy: number): void {
    this.yaw -= dx * cfg.sensitivity;
    this.pitch = THREE.MathUtils.clamp(this.pitch + (this.invertY ? -dy : dy) * cfg.sensitivity, cfg.minPitch, cfg.maxPitch);
  }

  /** `heightOffset` abaixa o ponto de mira (ex.: ao agachar). */
  update(focus: THREE.Vector3, frameDt: number, heightOffset = 0): void {
    this.target.set(focus.x, focus.y + cfg.height + heightOffset, focus.z);
    if (!this.initialized) {
      this.smoothTarget.copy(this.target);
      this.initialized = true;
    } else {
      this.smoothTarget.lerp(this.target, 1 - Math.exp(-cfg.followLerp * frameDt));
    }

    // Direção do alvo para a câmera
    const cp = Math.cos(this.pitch);
    this.dir.set(Math.sin(this.yaw) * cp, Math.sin(this.pitch), Math.cos(this.yaw) * cp).normalize();

    // Colisão: até onde a esfera vai antes de bater em algo
    let allowed = cfg.distance;
    const hit = this.physics.world.castShape(
      this.smoothTarget,
      { x: 0, y: 0, z: 0, w: 1 },
      this.dir,
      this.probe,
      0,
      cfg.distance,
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
