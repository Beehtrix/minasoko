import * as THREE from 'three';
import type { RAPIER } from '../core/physics';
import { gateSiteOf } from './gates';
import type { FeatureContext, FeatureInteraction, MapFeature } from './map-features';
import type { Gate, MapDefinition } from './maps/map-definition';
import type { PickupLedger } from './pickups';
import { lidAngle } from './tide-chest';
import { pivotNodes } from './tide-bells';
import { fromSite, type Site, type SitePiece } from './village-layout';

/**
 * As portas do templo (temple-door.glb, tools/blender/build-temple-door.py) como portões entre
 * mapas (`Gate.kind: 'door'`, world/gates.ts). Fechada, um colisor no vão barra a passagem e o
 * portão não deixa atravessar; com o item da fechadura (`Gate.lock`, que fica com a Nagi) as folhas
 * giram para dentro e ela fica aberta para sempre (registro de itens pegos, vai no save). Porta sem
 * fechadura (a de dentro do templo) já está aberta.
 *
 * Sem o .glb (ou sem os nós), tudo funciona igual: só não há folha para girar.
 */
export const TEMPLE_DOOR = {
  piece: 'temple-door',
  /** O vão livre da moldura (m): o colisor da porta fechada o ocupa, com esta espessura. */
  gap: { width: 3.2, height: 3.6, thick: 0.4 },
  /**
   * As folhas giram em y nas dobradiças dos lados (x = ∓1,6, z = 0 no espaço da peça). `sign`: o
   * lado do giro que leva a ponta da folha para dentro (−z).
   */
  leaves: [
    { node: 'temple-door_leaf_l', x: -1.6, y: 0, z: 0, sign: 1 },
    { node: 'temple-door_leaf_r', x: 1.6, y: 0, z: 0, sign: -1 },
  ],
  /** A fechadura de bronze no meio: some quando abre. */
  lock: 'temple-door_lock',
  /** Folha aberta (graus) e quanto leva para abrir (s): pesada, com o tranco do baú no começo. */
  open: 92,
  openTime: 1.6,
  /** A Nagi fica a isto (m) à frente do meio da porta. */
  stand: 1.3,
  /** Até onde (m) do lugar dela o botão oferece "Abrir a porta". */
  reach: 1.7,
  label: 'Abrir a porta',
  locked: 'Está trancada.',
  opened: 'A chave gira. A porta cede.',
};

/** Uma porta do templo num mapa: o portão, o terreno e a peça (null se o terreno não tem a porta). */
export interface TempleDoor {
  gate: Gate;
  site: Site;
  piece: SitePiece | null;
  /** O meio do vão, no chão (m). */
  x: number;
  y: number;
  z: number;
  yaw: number;
  /** Onde a Nagi fica para abrir (do lado de dentro do mapa, à frente). */
  stand: { x: number; z: number };
}

/** As portas do templo de um mapa: os portões `kind: 'door'`. */
export function templeDoors(def: MapDefinition): TempleDoor[] {
  return def.gates
    .filter((g) => g.kind === 'door')
    .map((gate) => {
      const site = gateSiteOf(def, gate);
      const piece = site.pieces.find((p) => p.model === TEMPLE_DOOR.piece) ?? null;
      const at = fromSite(site, piece?.dx ?? 0, piece?.dz ?? 0);
      const yaw = site.yaw + (piece?.dyaw ?? 0);
      return {
        gate,
        site,
        piece,
        x: at.x,
        y: piece?.y ?? def.siteHeight(site),
        z: at.z,
        yaw,
        stand: { x: at.x + Math.sin(yaw) * TEMPLE_DOOR.stand, z: at.z + Math.cos(yaw) * TEMPLE_DOOR.stand },
      };
    });
}

/** A porta deste portão está aberta? Sem fechadura, sempre; trancada, só depois de aberta (registro). */
export function doorOpen(gate: Gate, ledger: PickupLedger, now = Date.now()): boolean {
  if (gate.kind !== 'door' || !gate.lock) return true;
  return ledger.isTaken(gate.lock.key, now);
}

/** Uma porta montada: as folhas, a fechadura, o colisor do vão e o tempo da abertura. */
interface DoorRig {
  door: TempleDoor;
  leaves: { pivot: THREE.Object3D; sign: number }[];
  locks: THREE.Object3D[];
  collider: RAPIER.Collider | null;
  /** Segundos desde que começou a abrir; −1 = fechada. */
  t: number;
}

/**
 * A feature das portas (world/map-features.ts): monta o colisor de cada porta trancada, oferece
 * "Abrir a porta", barra o portão enquanto fechada e segue o registro a cada quadro (continuar um
 * jogo com a porta aberta, ou o debug fechando de novo).
 */
export class TempleDoors implements MapFeature {
  readonly id = 'templo-portas';
  private rigs: DoorRig[] = [];

  load(ctx: FeatureContext): void {
    this.unload(ctx);
    for (const door of templeDoors(ctx.world.def)) {
      const holder = door.piece ? ctx.world.pieceObject(door.piece) : undefined;
      const rig: DoorRig = {
        door,
        leaves: holder ? TEMPLE_DOOR.leaves.flatMap((l) => pivotNodes(holder, l).map((pivot) => ({ pivot, sign: l.sign }))) : [],
        locks: holder ? holder.getObjectsByProperty('name', TEMPLE_DOOR.lock) : [],
        collider: null,
        t: -1,
      };
      // Começa fechada (o registro do save ainda pode chegar): `update` abre o que já foi aberto
      if (door.gate.lock) rig.collider = addGapCollider(ctx, door);
      else rig.t = TEMPLE_DOOR.openTime;
      pose(rig);
      this.rigs.push(rig);
    }
  }

  unload(ctx: FeatureContext): void {
    for (const rig of this.rigs) removeCollider(ctx, rig);
    this.rigs = [];
  }

  update(ctx: FeatureContext, dt: number): void {
    const now = Date.now();
    for (const rig of this.rigs) {
      const open = doorOpen(rig.door.gate, ctx.ledger, now);
      if (open) {
        removeCollider(ctx, rig);
        // Aberta pelo save (ou pelo debug): já fica aberta, sem animar
        if (rig.t < 0) rig.t = TEMPLE_DOOR.openTime;
        else if (rig.t < TEMPLE_DOOR.openTime) rig.t = Math.min(TEMPLE_DOOR.openTime, rig.t + dt);
      } else {
        // Fechada de novo (jogo novo, debug): folhas no lugar, fechadura de volta, vão barrado
        rig.t = -1;
        if (!rig.collider) rig.collider = addGapCollider(ctx, rig.door);
      }
      pose(rig);
    }
  }

  interaction(ctx: FeatureContext): FeatureInteraction | null {
    const feet = ctx.player.feet;
    const now = Date.now();
    let best: DoorRig | null = null;
    let bestD = TEMPLE_DOOR.reach;
    for (const rig of this.rigs) {
      if (rig.t >= 0 || doorOpen(rig.door.gate, ctx.ledger, now)) continue;
      const d = Math.hypot(rig.door.stand.x - feet.x, rig.door.stand.z - feet.z);
      if (d <= bestD) [best, bestD] = [rig, d];
    }
    if (!best) return null;
    const rig = best;
    const { door } = rig;
    return {
      stand: door.stand,
      at: new THREE.Vector3(door.x, door.y + 2.4, door.z),
      look: new THREE.Vector3(door.x, door.y + 1.4, door.z),
      label: TEMPLE_DOOR.label,
      run: () => this.tryOpen(ctx, rig),
    };
  }

  gateOpen(ctx: FeatureContext, gate: Gate): boolean {
    return doorOpen(gate, ctx.ledger);
  }

  /** "Abrir a porta": com a chave, ela a põe na fechadura e as folhas giram; sem, está trancada. */
  private tryOpen(ctx: FeatureContext, rig: DoorRig): void {
    const lock = rig.door.gate.lock;
    if (!lock || rig.t >= 0) return;
    if (!ctx.inventory.has(lock.item)) {
      ctx.sounds.training('rattle', 0.6);
      ctx.notify(TEMPLE_DOOR.locked);
      return;
    }
    ctx.nagiAct(
      'give',
      rig.door,
      () => {
        if (rig.t >= 0) return;
        ctx.ledger.claim(lock.key);
        rig.t = 0;
        removeCollider(ctx, rig);
        pose(rig);
        ctx.sounds.training('rattle', 1);
        ctx.confirm();
        ctx.notify(TEMPLE_DOOR.opened);
        ctx.save();
      },
      lock.item,
    );
  }
}

/** Põe as folhas e a fechadura no tempo da abertura. */
function pose(rig: DoorRig): void {
  const angle = rig.t < 0 ? 0 : (lidAngle(rig.t, TEMPLE_DOOR.open, TEMPLE_DOOR.openTime) * Math.PI) / 180;
  for (const leaf of rig.leaves) leaf.pivot.rotation.y = angle * leaf.sign;
  for (const lock of rig.locks) lock.visible = rig.t < 0;
}

/** O colisor do vão: uma tábua do tamanho do vão, girada com a porta. */
function addGapCollider(ctx: FeatureContext, door: TempleDoor): RAPIER.Collider {
  const { width, height, thick } = TEMPLE_DOOR.gap;
  const quat = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), door.yaw);
  return ctx.physics.addFixedBox(new THREE.Vector3(width, height, thick), new THREE.Vector3(door.x, door.y + height / 2, door.z), quat);
}

function removeCollider(ctx: FeatureContext, rig: { collider: RAPIER.Collider | null }): void {
  if (!rig.collider) return;
  // O mundo pode já ter levado o colisor junto (física recriada): só tira o que ainda existe
  if (ctx.physics.world.getCollider(rig.collider.handle)) ctx.physics.remove([rig.collider]);
  rig.collider = null;
}

/** A feature registrada em world/game-features.ts. */
export const TEMPLE_DOORS = new TempleDoors();
