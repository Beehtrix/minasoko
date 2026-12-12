import * as THREE from 'three';
import { palette } from '../data/palette';
import type { Lantern } from '../world/lanterns';

/** O comando contextual (docs/design/mechanics.md, "Controle: IA + comandos"). */
export const commandConfig = {
  /** Até onde (m) da Nagi um alvo pode ser escolhido, e o meio-ângulo (rad) do cone à frente da câmera. */
  range: 14,
  cone: (40 * Math.PI) / 180,
  /** Fundura mínima (m) de uma água que serve para encher o prato. */
  waterDepth: 0.5,
  /** A essa distância (m, no chão) do alvo, o losango vira o aviso com a tecla; volta só depois de `promptLeave` (para não piscar na borda). */
  promptReach: 5,
  promptLeave: 5.6,
};
const cfg = commandConfig;

/** O que o comando faria agora: apagar uma lanterna com o jato, empurrar um inimigo com ele (o ponto é o peito), ou ir encher o prato na água (o ponto fica na superfície). */
export type CommandTarget =
  | { kind: 'lantern'; lantern: Lantern; point: THREE.Vector3 }
  | { kind: 'water'; point: THREE.Vector3 }
  | { kind: 'enemy'; enemy: CommandEnemy; point: THREE.Vector3 };

/** Um inimigo que o jato pode empurrar. */
export interface CommandEnemy {
  /** Os pés. */
  readonly position: THREE.Vector3;
  readonly alive: boolean;
  /** Altura do corpo (m); sem ela, 1,6. O jato mira no peito. */
  readonly height?: number;
}

/** A altura de um inimigo sem `height` (m), e a fração dela onde fica o peito (a mira do jato). */
const ENEMY_HEIGHT = 1.6;
const CHEST = 0.62;

/** O que o comando faz, no aviso que aparece de perto ("F Apagar"). */
export const COMMAND_LABELS: Record<CommandTarget['kind'], string> = {
  lantern: 'Apagar',
  water: 'Encher o prato',
  enemy: 'Empurrar',
};

export interface CommandWorld {
  lanterns: readonly Lantern[];
  /** Os inimigos do mapa (o jato os empurra). */
  enemies?: readonly CommandEnemy[];
  /** Altura do chão em (x, z). */
  groundAt: (x: number, z: number) => number;
  /** Quanto de água tem acima do ponto (m). */
  waterDepth: (x: number, y: number, z: number) => number;
}

/**
 * Escolhe o alvo do comando: o que está à frente da câmera (`forward`, no chão), a partir da Nagi
 * (`from`, os pés). Lanterna acesa ou inimigo de pé no cone vem primeiro (o mais centrado, e entre
 * os centrados o mais perto; empatados, a lanterna); senão, a primeira água funda o bastante na
 * linha à frente. Null se não há nada.
 */
export function pickTarget(from: THREE.Vector3, forward: { x: number; z: number }, world: CommandWorld): CommandTarget | null {
  const len = Math.hypot(forward.x, forward.z) || 1;
  const fx = forward.x / len;
  const fz = forward.z / len;
  let best: Lantern | null = null;
  let bestScore = Infinity;
  for (const l of world.lanterns) {
    if (!l.lit) continue;
    const dx = l.x - from.x;
    const dz = l.z - from.z;
    const d = Math.hypot(dx, dz);
    if (d > cfg.range || d < 0.3) continue;
    const angle = Math.acos(THREE.MathUtils.clamp((dx * fx + dz * fz) / d, -1, 1));
    if (angle > cfg.cone) continue;
    const score = angle + 0.3 * (d / cfg.range);
    if (score < bestScore) [best, bestScore] = [l, score];
  }
  // Um inimigo de pé no cone, se for mais centrado que a lanterna
  let foe: CommandEnemy | null = null;
  for (const e of world.enemies ?? []) {
    if (!e.alive) continue;
    const dx = e.position.x - from.x;
    const dz = e.position.z - from.z;
    const d = Math.hypot(dx, dz);
    if (d > cfg.range || d < 0.3) continue;
    const angle = Math.acos(THREE.MathUtils.clamp((dx * fx + dz * fz) / d, -1, 1));
    if (angle > cfg.cone) continue;
    const score = angle + 0.3 * (d / cfg.range);
    if (score < bestScore) [foe, bestScore] = [e, score];
  }
  if (foe) {
    const p = foe.position;
    return { kind: 'enemy', enemy: foe, point: new THREE.Vector3(p.x, p.y + CHEST * (foe.height ?? ENEMY_HEIGHT), p.z) };
  }
  if (best) return { kind: 'lantern', lantern: best, point: new THREE.Vector3(best.x, best.y, best.z) };

  for (let d = 2; d <= cfg.range; d += 1) {
    const x = from.x + fx * d;
    const z = from.z + fz * d;
    const ground = world.groundAt(x, z);
    const depth = world.waterDepth(x, ground, z);
    // O ponto fica na superfície
    if (depth >= cfg.waterDepth) return { kind: 'water', point: new THREE.Vector3(x, ground + depth, z) };
  }
  return null;
}

/**
 * O marcador do alvo: um losango cor de caqui que gira e flutua acima do que o comando escolheria.
 * Some quando não há alvo. Com a Nagi perto do alvo, o losango some e dá lugar ao aviso com a tecla
 * (quem desenha o aviso é a interface; aqui só se diz onde).
 */
export class CommandMarker {
  readonly object: THREE.Mesh;
  private near = false;
  private readonly promptAt = new THREE.Vector3();

  constructor() {
    const geometry = new THREE.OctahedronGeometry(0.16, 0);
    geometry.scale(1, 1.6, 1);
    this.object = new THREE.Mesh(
      geometry,
      new THREE.MeshBasicMaterial({ color: palette.accent, transparent: true, opacity: 0.85, depthWrite: false, fog: false }),
    );
    this.object.name = 'command-marker';
    this.object.renderOrder = 7;
    this.object.visible = false;
  }

  /**
   * Todo frame. `target`: o alvo de agora (ou null); `from`: os pés da Nagi. Retorna onde pôr o aviso
   * com a tecla quando ela está perto (o losango some), ou null quando é para mostrar o losango (ou nada).
   */
  update(target: CommandTarget | null, from: THREE.Vector3, time: number): THREE.Vector3 | null {
    if (!target) {
      this.near = false;
      this.object.visible = false;
      return null;
    }
    const p = target.point;
    const d = Math.hypot(p.x - from.x, p.z - from.z);
    this.near = d <= (this.near ? cfg.promptLeave : cfg.promptReach);
    this.object.visible = !this.near;
    // Acima da lanterna (topo do chapéu), da cabeça do inimigo, ou um palmo acima da água
    const lift =
      target.kind === 'lantern'
        ? target.lantern.ground + 2.5 - p.y
        : target.kind === 'enemy'
          ? target.enemy.position.y + (target.enemy.height ?? ENEMY_HEIGHT) + 0.45 - p.y
          : 0.7;
    if (this.near) return this.promptAt.set(p.x, p.y + lift, p.z);
    this.object.position.set(p.x, p.y + lift + 0.08 * Math.sin(time * 3), p.z);
    this.object.rotation.y = time * 1.8;
    return null;
  }
}
