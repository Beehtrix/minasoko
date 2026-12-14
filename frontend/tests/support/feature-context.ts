import * as THREE from 'three';
import type { Physics } from '../../src/core/physics';
import { GAME_ITEMS, registerItems } from '../../src/data/items';
import { Inventory } from '../../src/inventory/inventory';
import type { StandGesture } from '../../src/player/nagi-clips';
import type { FeatureContext } from '../../src/world/map-features';
import type { MapDefinition } from '../../src/world/maps/map-definition';
import { PickupLedger } from '../../src/world/pickups';
import type { SitePiece } from '../../src/world/village-layout';
import { WaterLevels } from '../../src/world/water-levels';

/** O que a feature fez com o jogo emprestado: avisos, falas, gestos, sons e saves. */
export interface FeatureLog {
  notes: string[];
  lines: string[];
  acts: { gesture: StandGesture; held: string | null }[];
  shots: string[];
  sounds: string[];
  saves: number;
}

/**
 * Um FeatureContext de mentira para testar as features dos mapas sem montar o mundo: a física é a
 * de verdade (colisores), o mapa é só a definição, e as peças colocadas vêm de `objects`. O gesto
 * da Nagi roda o efeito na hora.
 */
export function fakeFeatureContext(opts: {
  def: MapDefinition;
  physics: Physics;
  objects?: Map<SitePiece, THREE.Object3D>;
  depthAt?: (x: number, y: number, z: number) => number;
}): { ctx: FeatureContext; log: FeatureLog; feet: THREE.Vector3; ledger: PickupLedger; inventory: Inventory; waters: WaterLevels } {
  // O catálogo do jogo (a chave do templo, os mizugumo), como o main registra ao começar
  registerItems(GAME_ITEMS);
  const log: FeatureLog = { notes: [], lines: [], acts: [], shots: [], sounds: [], saves: 0 };
  const feet = new THREE.Vector3();
  const ledger = new PickupLedger();
  const inventory = new Inventory();
  const waters = new WaterLevels(opts.def.id, opts.def.waters ?? []);
  const objects = opts.objects ?? new Map();
  const world = {
    def: opts.def,
    pieceObject: (p: SitePiece) => objects.get(p),
    waterDepthAt: opts.depthAt ?? (() => 0),
  };
  const ctx = {
    world,
    physics: opts.physics,
    player: { feet },
    mogu: null,
    ride: null,
    inventory,
    ledger,
    waters,
    sounds: { training: (kind: string) => void log.sounds.push(kind), templeDoor: (kind: string) => void log.sounds.push(kind) },
    ambience: { shot: (kind: string) => void log.shots.push(kind) },
    hearing: { x: 0, z: 0, right: { x: 1, z: 0 } },
    playing: true,
    nagiAct: (gesture: StandGesture, _target: unknown, effect: () => void, held: string | null = null) => {
      log.acts.push({ gesture, held });
      effect();
    },
    notify: (text: string) => void log.notes.push(text),
    say: (line: string) => void log.lines.push(line),
    confirm: () => {},
    save: () => void log.saves++,
    receiveStrike: () => false,
  } as unknown as FeatureContext;
  return { ctx, log, feet, ledger, inventory, waters };
}
