import * as THREE from 'three';
import { Perlin } from '../core/noise';
import { RAPIER, type Physics } from '../core/physics';
import type { BuildingModel } from './buildings';

/** Um objeto que boia (tools/blender/build-flotsam.py): qual peça e onde ele fica. */
export interface FloaterSpot {
  /** Nome da peça no flotsam.glb (`flotsam-barrel`, `flotsam-raft`...). */
  piece: string;
  x: number;
  z: number;
  yaw?: number;
  /** Até onde (m) ele deriva do lugar dele. */
  leash?: number;
}

/** O que os objetos que boiam perguntam ao mundo. */
export interface FloaterWorld {
  heightAt(x: number, z: number): number;
  /** A superfície da água em (x, z) agora (com a maré e a onda), ou null se ali não tem água. */
  surfaceAt(x: number, z: number, time: number): number | null;
}

interface Floater {
  readonly holder: THREE.Object3D;
  readonly body: RAPIER.RigidBody;
  readonly home: { x: number; z: number };
  readonly leash: number;
  /** Quanto da peça fica abaixo da origem (m, positivo): no lodo, a origem fica isto acima do chão. */
  readonly keel: number;
  /** A inclinação de quando assenta no lodo (rad), uma para cada. */
  readonly leanX: number;
  readonly leanZ: number;
  readonly seed: number;
  readonly pos: THREE.Vector3;
  yaw: number;
  /** De 0 (boiando) a 1 (no lodo), suavizado. */
  rest: number;
  tiltX: number;
  tiltZ: number;
}

const current = new Perlin(4711);
const euler = new THREE.Euler(0, 0, 0, 'YXZ');
const quat = new THREE.Quaternion();
const damp = (k: number, dt: number): number => 1 - Math.exp(-k * dt);

/**
 * Objetos que boiam: barris, caixotes, tábuas, a jangadinha. Sobem e descem com a maré e a onda
 * (a mesma `heightAt` do shader da água), inclinam com a onda, derivam devagar numa corrente de
 * Perlin presa ao lugar de cada um e, quando a água baixa, assentam no lodo meio tortos.
 *
 * Cada um é um corpo cinemático com uma caixa: a Nagi pode subir na jangada e nas tábuas.
 * Os corpos são movidos em `fixedUpdate` (antes do passo da física) e o visual copia em `sync`.
 */
export class Floaters {
  readonly object = new THREE.Group();
  private readonly list: Floater[] = [];

  constructor(
    model: BuildingModel | null,
    spots: readonly FloaterSpot[],
    private readonly physics: Physics,
    private readonly world: FloaterWorld,
  ) {
    this.object.name = 'floaters';
    if (!model) return;
    spots.forEach((spot, i) => {
      const piece = model.pieces.get(spot.piece);
      if (!piece) return;
      const holder = new THREE.Group();
      holder.name = spot.piece;
      const visual = piece.visual.clone();
      visual.position.set(0, 0, 0);
      holder.add(visual);
      this.object.add(holder);
      const { min, max } = piece.box;
      const o = piece.visual.position;
      const y0 = world.heightAt(spot.x, spot.z) - (min.y - o.y);
      const body = physics.world.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(spot.x, y0, spot.z));
      // A colisão do `_col` (sólidos convexos); sem ela, a caixa do visual
      const hulls = (piece.collision?.hulls ?? []).map((points) => RAPIER.ColliderDesc.convexHull(points)).filter((d) => d !== null);
      if (hulls.length) for (const desc of hulls) physics.world.createCollider(desc, body);
      else
        physics.world.createCollider(
          RAPIER.ColliderDesc.cuboid((max.x - min.x) / 2, (max.y - min.y) / 2, (max.z - min.z) / 2).setTranslation(
            (max.x + min.x) / 2 - o.x,
            (max.y + min.y) / 2 - o.y,
            (max.z + min.z) / 2 - o.z,
          ),
          body,
        );
      const seed = i * 7.31 + 3.3;
      this.list.push({
        holder,
        body,
        home: { x: spot.x, z: spot.z },
        leash: spot.leash ?? 6,
        keel: Math.max(0, o.y - min.y),
        leanX: 0.14 * current.noise2(seed, 1.7),
        leanZ: 0.14 * current.noise2(seed, 8.1),
        seed,
        pos: new THREE.Vector3(spot.x, y0, spot.z),
        yaw: spot.yaw ?? 0,
        rest: 1,
        tiltX: 0,
        tiltZ: 0,
      });
    });
    this.sync();
  }

  /** Quantos há (testes). */
  get count(): number {
    return this.list.length;
  }

  /** Onde está cada um (testes e debug). */
  positions(): THREE.Vector3[] {
    return this.list.map((f) => f.pos.clone());
  }

  /** Antes do passo da física: decide onde cada um vai estar. */
  fixedUpdate(dt: number, time: number): void {
    for (const f of this.list) this.move(f, dt, time);
  }

  /** Depois do passo da física: o visual vai para onde o corpo foi. */
  sync(): void {
    for (const f of this.list) {
      const t = f.body.translation();
      const r = f.body.rotation();
      f.holder.position.set(t.x, t.y, t.z);
      f.holder.quaternion.set(r.x, r.y, r.z, r.w);
    }
  }

  dispose(): void {
    for (const f of this.list) this.physics.world.removeRigidBody(f.body);
    this.list.length = 0;
    this.object.removeFromParent();
  }

  private move(f: Floater, dt: number, time: number): void {
    const pos = f.pos;
    const world = this.world;
    const surface = world.surfaceAt(pos.x, pos.z, time);
    const bed = world.heightAt(pos.x, pos.z) + f.keel;
    const floating = surface !== null && surface > bed + 0.02;
    f.rest += ((floating ? 0 : 1) - f.rest) * damp(2.5, dt);

    if (floating) {
      // Deriva: a corrente é um campo de Perlin que muda devagar; longe de casa, ela puxa de volta
      const a = current.noise2(time * 0.015 + f.seed, f.seed * 0.37) * Math.PI * 2;
      let vx = Math.sin(a) * 0.12;
      let vz = Math.cos(a) * 0.12;
      const hx = f.home.x - pos.x;
      const hz = f.home.z - pos.z;
      const away = Math.hypot(hx, hz);
      if (away > f.leash * 0.5) {
        const pull = Math.min(1, (away - f.leash * 0.5) / (f.leash * 0.5)) * 0.2;
        vx += (hx / away) * pull;
        vz += (hz / away) * pull;
      }
      const nx = pos.x + vx * dt;
      const nz = pos.z + vz * dt;
      // Não encalha sozinho: só vai aonde ainda boia
      const there = world.surfaceAt(nx, nz, time);
      if (there !== null && there > world.heightAt(nx, nz) + f.keel + 0.05) {
        pos.x = nx;
        pos.z = nz;
      }
      f.yaw += current.noise2(time * 0.03, f.seed) * 0.08 * dt;
      // Inclina com a onda (a diferença de altura da água de um lado e do outro)
      const e = 0.6;
      const sx = (world.surfaceAt(pos.x + e, pos.z, time) ?? surface) - (world.surfaceAt(pos.x - e, pos.z, time) ?? surface);
      const sz = (world.surfaceAt(pos.x, pos.z + e, time) ?? surface) - (world.surfaceAt(pos.x, pos.z - e, time) ?? surface);
      f.tiltX += (Math.atan2(sz, 2 * e) * 3 - f.tiltX) * damp(3, dt);
      f.tiltZ += (-Math.atan2(sx, 2 * e) * 3 - f.tiltZ) * damp(3, dt);
    } else {
      f.tiltX += (0 - f.tiltX) * damp(2, dt);
      f.tiltZ += (0 - f.tiltZ) * damp(2, dt);
    }

    // Boiando, a origem fica na linha d'água; no lodo, a quilha no chão
    const target = floating ? surface : bed;
    pos.y += (target - pos.y) * damp(floating ? 4 : 2, dt);
    euler.set(f.tiltX + f.leanX * f.rest, f.yaw, f.tiltZ + f.leanZ * f.rest);
    quat.setFromEuler(euler);
    f.body.setNextKinematicTranslation(pos);
    f.body.setNextKinematicRotation(quat);
  }
}
