import * as THREE from 'three';
import type { CombatTarget, CombatTargets } from '../combat/targets';
import { lockOnConfig as cfg } from '../data/config';
import { palette } from '../data/palette';

type Flat = { readonly x: number; readonly z: number };

function angleDiff(a: number, b: number): number {
  return Math.atan2(Math.sin(b - a), Math.cos(b - a));
}

/** A frente da câmera no plano, como yaw (a mesma conta do controle: frente = (-sin, -cos)). */
function cameraHeading(cameraYaw: number): number {
  return Math.atan2(-Math.sin(cameraYaw), -Math.cos(cameraYaw));
}

/**
 * O alvo que a trava escolhe: o mais perto do centro da tela, até `range` m; a distância desempata.
 * Fora do cone da câmera só vale quem estiver bem perto (`near`).
 */
export function pickLockTarget(from: Flat, cameraYaw: number, candidates: readonly CombatTarget[]): CombatTarget | null {
  const ahead = cameraHeading(cameraYaw);
  const cone = (cfg.cone * Math.PI) / 180;
  let best: CombatTarget | null = null;
  let bestScore = Infinity;
  for (const t of candidates) {
    const dx = t.position.x - from.x;
    const dz = t.position.z - from.z;
    const dist = Math.hypot(dx, dz);
    if (dist > cfg.range) continue;
    const off = dist < 1e-3 ? 0 : Math.abs(angleDiff(ahead, Math.atan2(dx, dz)));
    if (off > cone && dist > cfg.near) continue;
    const score = off / cone + (dist / cfg.range) * 0.5;
    if (score < bestScore) [best, bestScore] = [t, score];
  }
  return best;
}

/**
 * O próximo alvo para um lado da tela (`side` 1 = direita, -1 = esquerda), a partir do atual: o de
 * menor giro para aquele lado, visto de onde ela está. null se não há ninguém daquele lado.
 */
export function nextLockTarget(from: Flat, current: CombatTarget, side: 1 | -1, candidates: readonly CombatTarget[]): CombatTarget | null {
  const base = Math.atan2(current.position.x - from.x, current.position.z - from.z);
  let best: CombatTarget | null = null;
  let bestTurn = Infinity;
  for (const t of candidates) {
    if (t === current) continue;
    const dx = t.position.x - from.x;
    const dz = t.position.z - from.z;
    if (Math.hypot(dx, dz) > cfg.range) continue;
    // Para a direita da tela o yaw diminui (a direita da câmera é a frente menos 90°)
    const turn = -angleDiff(base, Math.atan2(dx, dz)) * side;
    if (turn > 1e-3 && turn < bestTurn) [best, bestTurn] = [t, turn];
  }
  return best;
}

/**
 * A trava de mira: apertar trava o alvo mais ao centro da tela; apertar de novo solta. Longe demais
 * ou desmontado, solta sozinha. Com ela travada, um tranco do mouse ou do analógico direito para o
 * lado troca de alvo.
 */
export class LockOn {
  target: CombatTarget | null = null;
  private flick = 0;
  private cooldown = 0;

  get locked(): boolean {
    return this.target !== null;
  }

  /** O botão: trava (se houver alvo) ou solta. Devolve se ficou travada. */
  toggle(from: Flat, cameraYaw: number, targets: CombatTargets | null): boolean {
    if (this.target) {
      this.release();
      return false;
    }
    this.target = targets ? pickLockTarget(from, cameraYaw, targets.lockable()) : null;
    this.flick = 0;
    return this.target !== null;
  }

  release(): void {
    this.target = null;
    this.flick = 0;
  }

  /** A cada passo: solta se o alvo sumiu, desmontou ou ficou longe demais. */
  update(dt: number, from: Flat, targets: CombatTargets | null): void {
    this.cooldown = Math.max(0, this.cooldown - dt);
    this.flick *= Math.exp(-dt * 6);
    const t = this.target;
    if (!t) return;
    // Quem só some por um tempo (holdsLock: o Abade mergulhado) segura a trava sem levar golpe
    const holds = t.alive ? t.lockable : t.holdsLock === true;
    const gone = !targets || !targets.all.includes(t) || !holds;
    if (gone || Math.hypot(t.position.x - from.x, t.position.z - from.z) > cfg.release) this.release();
  }

  /**
   * O giro horizontal do mouse ou do analógico (rad, positivo para a direita), com a mira travada:
   * um tranco troca de alvo. Devolve se trocou.
   */
  steer(dx: number, from: Flat, targets: CombatTargets | null): boolean {
    if (!this.target || !targets) return false;
    this.flick += dx;
    if (this.cooldown > 0 || Math.abs(this.flick) < cfg.flick) return false;
    const side = this.flick > 0 ? 1 : -1;
    this.flick = 0;
    this.cooldown = cfg.flickCooldown;
    const next = nextLockTarget(from, this.target, side, targets.lockable());
    if (next) this.target = next;
    return next !== null;
  }
}

/** O losango vermelho em cima do alvo travado (o mesmo desenho do losango do comando do Mogu). */
export class LockMarker {
  readonly object: THREE.Mesh;

  constructor() {
    const geometry = new THREE.OctahedronGeometry(0.13, 0);
    geometry.scale(1, 1.6, 1);
    this.object = new THREE.Mesh(
      geometry,
      new THREE.MeshBasicMaterial({ color: palette.danger, transparent: true, opacity: 0.9, depthWrite: false, depthTest: false, fog: false }),
    );
    this.object.name = 'lock-marker';
    this.object.renderOrder = 8;
    this.object.visible = false;
  }

  update(target: CombatTarget | null, time: number): void {
    this.object.visible = !!target;
    if (!target) return;
    const p = target.position;
    this.object.position.set(p.x, p.y + target.height + 0.35 + 0.05 * Math.sin(time * 4), p.z);
    this.object.rotation.y = time * 2.4;
  }

  dispose(): void {
    this.object.geometry.dispose();
    (this.object.material as THREE.Material).dispose();
    this.object.removeFromParent();
  }
}
