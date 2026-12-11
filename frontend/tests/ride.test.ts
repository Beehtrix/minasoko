import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import type { Input } from '../src/core/input';
import { PHYSICS_STEP } from '../src/data/config';
import { Mogu, moguConfig } from '../src/companion/mogu';
import { Ride, rideConfig } from '../src/companion/ride';
import { DeepWaterGuard, type WaterOutcome } from '../src/player/deep-water-guard';
import { LAKE, lakeDistance } from '../src/world/terrain-shape';
import { buildWorldGround, worldWaterDepth, type WorldGround } from '../src/world/world-level';
import { PlayerSim } from './support/player-sim';

/**
 * Resgate e montaria (companion/ride.ts) no lago de Minasoko, com a física real: a Nagi animada,
 * o Mogu, o guarda da água funda e a montaria, na mesma ordem do jogo (main.ts).
 * Câmera em yaw 0: para ir na direção (dx, dz), move(dx, -dz).
 */
let sim: PlayerSim;
let ground: WorldGround;
let mogu: Mogu;
let ride: Ride;
let guard: DeepWaterGuard;
let time = 0;
let last: WaterOutcome = 'safe';
let seated = false;
/** Pior giro de osso da Nagi de um passo para o outro (graus), e onde. */
const worst = { deg: 0, at: '' };
const prev = new Map<string, THREE.Quaternion>();

const depthAt = (x: number, y: number, z: number): number => worldWaterDepth(ground.terrain, x, y, z);
const heightAt = (x: number, z: number): number => ground.terrain.heightAt(x, z);

function step(seconds: number, each?: () => void): void {
  const player = sim.player;
  for (let i = 0; i < Math.round(seconds / PHYSICS_STEP); i++) {
    time += PHYSICS_STEP;
    each?.();
    ride.preStep(PHYSICS_STEP, sim.input, 0);
    player.fixedUpdate(PHYSICS_STEP, sim.input as unknown as Input, 0);
    mogu.fixedUpdate(PHYSICS_STEP, player.feet, player.facing);
    ride.seat(PHYSICS_STEP);
    sim.physics.step(PHYSICS_STEP);
    player.postPhysics();
    mogu.postPhysics();
    const outcome = guard.fixedUpdate();
    if (outcome !== 'safe') last = outcome;
    if (ride.mounted !== seated) {
      seated = ride.mounted;
      if (seated) sim.animator!.sitDown();
      else sim.animator!.leaveSeat();
    }
    player.render(1);
    sim.animator!.update(PHYSICS_STEP, player);
    mogu.render(1, PHYSICS_STEP, time, player.object.position);
    for (const [name, bone] of Object.entries(sim.nagi!.bones)) {
      const before = prev.get(name);
      if (before) {
        const deg = THREE.MathUtils.radToDeg(before.angleTo(bone.quaternion));
        if (deg > worst.deg) Object.assign(worst, { deg, at: `${name} ${ride.state} t=${time.toFixed(2)}` });
      }
      prev.set(name, (before ?? new THREE.Quaternion()).copy(bone.quaternion));
    }
  }
}

/** Um ponto na reta do centro do lago para o leste, a `k` do centro (1 = a margem). */
function lakeEast(k: number): THREE.Vector3 {
  // anda do centro para o leste até lakeDistance chegar a k
  let x = LAKE.x;
  while (lakeDistance(x, LAKE.z) < k && x < LAKE.x + 80) x += 0.1;
  return new THREE.Vector3(x, heightAt(x, LAKE.z), LAKE.z);
}

/** Leva a Nagi andando direto até (x, z) por até `seconds` (para no caminho se chegar). */
function steerTo(x: number, z: number): void {
  const f = sim.player.feet;
  const d = Math.hypot(x - f.x, z - f.z) || 1;
  sim.move((x - f.x) / d, -(z - f.z) / d);
}

beforeAll(async () => {
  sim = await PlayerSim.create({
    animated: true,
    level: (physics) => {
      ground = buildWorldGround(physics);
      return { spawn: ground.spawn, sync: () => {} };
    },
  });
  const world = { waterDepth: depthAt };
  mogu = new Mogu(sim.physics, world, ground.spawn.clone(), null, sim.player.collider);
  ride = new Ride(sim.player, mogu, world);
  guard = new DeepWaterGuard({ spawn: ground.spawn, waterDepthAt: depthAt }, sim.player, ride);
  step(0.3);
});

/** Nagi parada em (x, z) e o Mogu no chão perto dela, com o prato `dish`; esquece o que veio antes. */
function setup(nagi: THREE.Vector3, moguAt: THREE.Vector3, dish = 1): void {
  ride.reset();
  sim.move(0, 0);
  sim.input.sprint = false;
  sim.pressed.clear();
  sim.player.teleport(nagi.clone().setY(nagi.y + 0.05));
  const depth = Math.max(0, depthAt(moguAt.x, moguAt.y, moguAt.z));
  mogu.place(moguAt.clone().setY(moguAt.y + (depth > moguConfig.floatLine ? depth - moguConfig.floatLine : 0.05)));
  mogu.dish = dish;
  last = 'safe';
  prev.clear();
}

describe('resgate e montaria', () => {
  it('na água funda, com o Mogu perto e água no prato, ele a busca e ela vai nas costas dele', () => {
    // Ela entrou no lago andando; ele vem nadando atrás dela
    const shore = lakeEast(1.3);
    setup(shore, lakeEast(0.8));
    step(0.5);
    // Ela cai num ponto fundo do lago
    const deep = lakeEast(0.55);
    expect(LAKE.level - deep.y).toBeGreaterThan(1.5);
    sim.player.teleport(deep.clone().setY(deep.y + 0.05));
    step(0.1);
    expect(last).toBe('rescued');
    expect(ride.state).toBe('boarding');
    expect(mogu.dish).toBeLessThan(1 - rideConfig.rescueCost + 0.05);
    step(rideConfig.rescueTime + 0.3);
    expect(ride.state).toBe('riding');
    expect(sim.player.state).toBe('ride');
    expect(mogu.swimming).toBe(true);
    // Sentada no casco, acima da água
    expect(sim.player.feet.y).toBeGreaterThan(LAKE.level - 0.1);
    expect(sim.player.feet.y).toBeLessThan(LAKE.level + 0.4);
    expect(ride.rescues).toBe(1);
  });

  it('montada, os comandos guiam os dois pela água, e ela fica sentada fora d\'água', () => {
    const from = sim.player.feet.clone();
    const center = new THREE.Vector3(LAKE.x, 0, LAKE.z);
    let lowest = Infinity;
    step(4, () => {
      steerTo(center.x, center.z);
      lowest = Math.min(lowest, sim.player.feet.y);
      expect(sim.player.state).toBe('ride');
    });
    expect(Math.hypot(sim.player.feet.x - from.x, sim.player.feet.z - from.z)).toBeGreaterThan(8);
    expect(lowest).toBeGreaterThan(LAKE.level - 0.1);
    expect(mogu.swimming).toBe(true);
    // Ela vai no assento: quase em cima dele
    expect(Math.hypot(sim.player.feet.x - mogu.feet.x, sim.player.feet.z - mogu.feet.z)).toBeLessThan(0.4);
    // Na água o prato enche
    expect(mogu.dish).toBeGreaterThan(0.9);
  });

  it('empurrando contra a margem ela desce no seco, e o Mogu volta a segui-la', () => {
    const shore = lakeEast(1.4);
    step(25, () => {
      if (ride.mounted) steerTo(shore.x, shore.z);
      else sim.move(0, 0);
    });
    expect(ride.state).toBe('off');
    expect(mogu.ridden).toBe(false);
    expect(sim.player.state).toBe('move');
    expect(sim.player.grounded).toBe(true);
    const f = sim.player.feet;
    expect(depthAt(f.x, f.y, f.z)).toBeLessThan(rideConfig.landDepth + 0.05);
    step(6);
    expect(Math.hypot(mogu.feet.x - f.x, mogu.feet.z - f.z)).toBeLessThan(moguConfig.far + 0.5);
  });

  it('com o prato quase seco, ou com ele longe, ela volta sozinha para a margem', () => {
    const shore = lakeEast(1.3);
    const deep = lakeEast(0.55);
    // Longe = além do alcance do resgate, mas sem ter ficado para trás (aí ele reaparece junto dela)
    for (const [dish, away] of [[0.1, new THREE.Vector3(1.5, 0, 0)], [1, new THREE.Vector3(0, 0, 22)]] as const) {
      const at = shore.clone().add(away);
      setup(shore, at.setY(heightAt(at.x, at.z)), dish);
      step(0.6);
      sim.player.teleport(deep.clone().setY(deep.y + 0.05));
      step(0.1);
      expect(last).toBe('returned');
      expect(ride.state).toBe('off');
      expect(sim.player.state).toBe('move');
      expect(Math.hypot(sim.player.feet.x - shore.x, sim.player.feet.z - shore.z)).toBeLessThan(2);
    }
  });

  it('com o Mogu nadando ao lado, ela pode subir nas costas dele', () => {
    // Ela no raso, ele um pouco mais para dentro, onde já nada
    let wade = lakeEast(1.3);
    for (let k = 1.3; k > 0.4; k -= 0.01) {
      const p = lakeEast(k);
      if (LAKE.level - p.y > 0.5) break;
      wade = p;
    }
    let swim = wade;
    for (let x = wade.x; x > wade.x - 4; x -= 0.1) {
      const y = heightAt(x, wade.z);
      if (LAKE.level - y > moguConfig.rideMinDepth + 0.15) {
        swim = new THREE.Vector3(x, y, wade.z);
        break;
      }
    }
    expect(Math.hypot(swim.x - wade.x, swim.z - wade.z)).toBeLessThan(rideConfig.mountReach);
    setup(wade, swim);
    step(0.4);
    expect(mogu.swimming).toBe(true);
    expect(ride.canMount()).toBe(true);
    // Quem decide que o Interagir é para subir é o jogo (ui/interaction.ts, no main)
    expect(ride.mount()).toBe(true);
    // Ela sobe: ele afunda um pouco com o peso
    expect(mogu.act).toBe('carry');
    step(0.1);
    expect(ride.state).toBe('boarding');
    step(rideConfig.boardTime + 0.3);
    expect(ride.state).toBe('riding');
    expect(mogu.dish).toBeGreaterThan(0.95); // subir por vontade não gasta o prato
    // Pular perto do seco também desce
    sim.press('jump');
    step(0.1);
    expect(ride.state).toBe('off');
    // Ela desce: ele acena com a cabeça
    expect(mogu.act).toBe('nod');
    step(0.4);
    expect(sim.player.state).toBe('move');
  });

  it('montada: ele olha para trás de vez em quando e, nas curvas, vira (ela se segura)', () => {
    const deep = lakeEast(0.55);
    setup(lakeEast(1.3), lakeEast(0.8));
    step(0.4);
    sim.player.teleport(deep.clone().setY(deep.y + 0.05));
    step(rideConfig.rescueTime + 0.5);
    expect(ride.state).toBe('riding');
    // A cabeça dele em relação ao corpo: olhando por cima do ombro, passa de 30° (deitado nadando)
    let lookedBack = 0;
    let turning = 0;
    const center = new THREE.Vector3(LAKE.x, 0, LAKE.z);
    let angle = 0;
    step(14, () => {
      // Em círculo pelo meio do lago
      angle += PHYSICS_STEP * 0.9;
      steerTo(center.x + Math.cos(angle) * 8, center.z + Math.sin(angle) * 8);
      const head = new THREE.Vector3(0, 0, 1).applyQuaternion(mogu.figure.bones.head.getWorldQuaternion(new THREE.Quaternion()));
      const body = new THREE.Vector3(Math.sin(mogu.facing), 0, Math.cos(mogu.facing));
      lookedBack = Math.max(lookedBack, Math.acos(THREE.MathUtils.clamp((head.x * body.x + head.z * body.z) / (Math.hypot(head.x, head.z) || 1), -1, 1)));
      turning = Math.max(turning, Math.abs(mogu.turnRate));
    });
    expect(THREE.MathUtils.radToDeg(lookedBack)).toBeGreaterThan(30);
    expect(turning).toBeGreaterThan(0.3);
  });

  it('subir e descer não fazem a pose da Nagi estalar', () => {
    expect(worst.deg, `pior giro: ${worst.at}`).toBeLessThan(30);
  });
});
