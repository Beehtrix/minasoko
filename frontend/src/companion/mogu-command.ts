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
};
const cfg = commandConfig;

/** O que o comando faria agora: apagar uma lanterna com o jato, ou ir encher o prato na água (o ponto fica na superfície). */
export type CommandTarget = { kind: 'lantern'; lantern: Lantern; point: THREE.Vector3 } | { kind: 'water'; point: THREE.Vector3 };

export interface CommandWorld {
  lanterns: readonly Lantern[];
  /** Altura do chão em (x, z). */
  groundAt: (x: number, z: number) => number;
  /** Quanto de água tem acima do ponto (m). */
  waterDepth: (x: number, y: number, z: number) => number;
}

/**
 * Escolhe o alvo do comando: o que está à frente da câmera (`forward`, no chão), a partir da Nagi
 * (`from`, os pés). Lanterna acesa no cone vem primeiro (a mais centrada, e entre as centradas a
 * mais perto); senão, a primeira água funda o bastante na linha à frente. Null se não há nada.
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
 * Some quando não há alvo.
 */
export class CommandMarker {
  readonly object: THREE.Mesh;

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

  /** Todo frame. `target`: o alvo de agora (ou null). */
  update(target: CommandTarget | null, time: number): void {
    this.object.visible = target !== null;
    if (!target) return;
    const p = target.point;
    // Acima da lanterna (topo do chapéu) ou um palmo acima da água
    const lift = target.kind === 'lantern' ? target.lantern.ground + 2.5 - p.y : 0.7;
    this.object.position.set(p.x, p.y + lift + 0.08 * Math.sin(time * 3), p.z);
    this.object.rotation.y = time * 1.8;
  }
}
