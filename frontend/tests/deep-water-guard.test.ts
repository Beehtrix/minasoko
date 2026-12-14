import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { RAPIER } from '../src/core/physics';
import { playerConfig as cfg } from '../src/data/config';
import { DeepWaterGuard } from '../src/player/deep-water-guard';
import type { PlayerController } from '../src/player/player-controller';
import { PlayerSim } from './support/player-sim';

/**
 * O "último lugar seco" (player/deep-water-guard.ts) com uma Nagi de mentira: só os pés, o chão e
 * o teletransporte. A água é um plano em `water.level` (sobe quando o teste manda), sobre um piso
 * em y = 0 até x = 10 e um fosso fundo depois.
 */
function setup(opts: { spawn?: THREE.Vector3; startLevel?: number } = {}) {
  const water = { level: opts.startLevel ?? -1 };
  const depthAt = (_x: number, y: number): number => Math.max(0, water.level - y);
  const fake = {
    state: 'move',
    grounded: true,
    onWater: false,
    feet: new THREE.Vector3(0, 0, 0),
    onMover: false,
    teleports: [] as THREE.Vector3[],
    standingOnMover(): boolean {
      return this.onMover;
    },
    teleport(p: THREE.Vector3): void {
      this.feet.copy(p);
      this.teleports.push(p.clone());
    },
  };
  const player = fake as unknown as PlayerController & typeof fake;
  const guard = new DeepWaterGuard({ spawn: opts.spawn ?? new THREE.Vector3(0, 0, 0), waterDepthAt: depthAt }, player);
  /** Ela pisa em (x, y, z) e a guarda roda um passo. */
  const stand = (x: number, y: number, z = 0) => {
    player.feet.set(x, y, z);
    return guard.fixedUpdate();
  };
  return { water, player, guard, stand };
}

describe('DeepWaterGuard: o lugar seco é conferido', () => {
  it('guarda o lugar seco em que ela pisa', () => {
    const { guard, stand } = setup();
    expect(stand(3, 0)).toBe('safe');
    expect(guard.onDryGround).toBe(true);
    expect(guard.safe.x).toBe(3);
  });

  it('água que sobe sobre o lugar seco: volta para a reserva seca, não para a água funda', () => {
    const { water, player, guard, stand } = setup();
    const lantern = new THREE.Vector3(-20, 5, 0);
    guard.setFallbacks(() => [lantern, null]);
    stand(5, 0);
    // O salão enche: 1,9 m sobre o piso
    water.level = 1.9;
    expect(stand(5, -0.5)).toBe('returned');
    expect(player.feet.x).toBe(-20);
    expect(player.feet.y).toBe(5);
    // No passo seguinte ela está seca: nada de afundar de novo
    expect(stand(player.feet.x, player.feet.y)).toBe('safe');
  });

  it('a água subindo aos poucos nunca a deixa em loop de volta para o fundo', () => {
    const { water, player, guard, stand } = setup();
    guard.setFallbacks(() => [new THREE.Vector3(-30, 6, 0)]);
    let returns = 0;
    for (let i = 0; i < 300; i++) {
      water.level = -1 + i * 0.01; // sobe até 2 m
      // Ela fica andando no piso enquanto dá; quando volta, fica no lugar para onde voltou
      const at = player.teleports.length ? player.feet.clone() : new THREE.Vector3(5, 0, 0);
      if (stand(at.x, at.y) === 'returned') returns++;
    }
    expect(returns).toBe(1);
    expect(player.feet.x).toBe(-30);
    expect(guard.safe.x).toBe(-30);
  });

  it('nenhuma reserva seca: segue para a próxima da lista (a partida do mapa)', () => {
    const { water, player, guard, stand } = setup();
    guard.setFallbacks(() => [new THREE.Vector3(-20, 0.5, 0), new THREE.Vector3(40, 8, 0)]);
    stand(5, 0);
    water.level = 2;
    expect(stand(5, -0.5)).toBe('returned');
    expect(player.feet.x).toBe(40);
  });

  it('`safe` (o que o jogo salva) também é conferido', () => {
    const { water, guard, stand } = setup();
    guard.setFallbacks(() => [new THREE.Vector3(-20, 5, 0)]);
    stand(5, 0);
    water.level = 1;
    expect(guard.safe.x).toBe(-20);
  });

  it('setLevel com a partida na água: vale a reserva', () => {
    const { guard } = setup({ startLevel: 3 });
    guard.setFallbacks(() => [new THREE.Vector3(-20, 5, 0)]);
    guard.setLevel({ spawn: new THREE.Vector3(1, 0, 1), waterDepthAt: (_x, y) => Math.max(0, 3 - y) });
    expect(guard.safe.x).toBe(-20);
  });

  it('setLevel com a partida seca: ela vale', () => {
    const { guard } = setup();
    guard.setFallbacks(() => [new THREE.Vector3(-20, 5, 0)]);
    guard.setLevel({ spawn: new THREE.Vector3(1, 0, 1), waterDepthAt: () => 0 });
    expect(guard.safe.x).toBe(1);
  });
});

describe('DeepWaterGuard: onde não se guarda o lugar seco', () => {
  it('em cima do que boia (jangada) não guarda', () => {
    const { player, guard, stand } = setup();
    stand(2, 0);
    player.onMover = true;
    expect(stand(8, 0.4)).toBe('safe');
    expect(guard.onDryGround).toBe(false);
    expect(guard.safe.x).toBe(2);
  });

  it('sobre a água (mizugumo) ou montada: "safe", mas não é chão seco para o ponto de retorno', () => {
    const { player, guard, stand } = setup({ startLevel: 0.5 });
    stand(2, 0.5);
    expect(guard.onDryGround).toBe(true);
    player.onWater = true;
    expect(stand(6, 0.5)).toBe('safe');
    expect(guard.onDryGround).toBe(false);
    player.onWater = false;
    player.state = 'ride';
    expect(stand(7, 0)).toBe('safe');
    expect(guard.onDryGround).toBe(false);
  });

  it('no raso (acima de safeSpotDepth) não guarda', () => {
    const { water, guard, stand } = setup();
    stand(2, 0);
    water.level = cfg.safeSpotDepth + 0.1;
    stand(4, 0);
    expect(guard.onDryGround).toBe(false);
  });
});

describe('PlayerController.standingOnMover (física real)', () => {
  it('na jangada (corpo cinemático) sim; no chão fixo, não', async () => {
    const sim = await PlayerSim.create();
    const world = sim.physics.world;
    // Uma "jangada": caixa cinemática de 2 x 0,2 x 2 com o topo em y = 0,4, longe dos muros
    const body = world.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(6, 0.3, -6));
    world.createCollider(RAPIER.ColliderDesc.cuboid(1, 0.1, 1), body);
    sim.placeAt(-5, 4);
    sim.step(0.3);
    expect(sim.player.grounded).toBe(true);
    expect(sim.player.standingOnMover()).toBe(false);
    sim.placeAt(6, -6, 0.4);
    sim.step(0.3);
    expect(sim.player.grounded).toBe(true);
    expect(sim.player.standingOnMover()).toBe(true);
  });
});
