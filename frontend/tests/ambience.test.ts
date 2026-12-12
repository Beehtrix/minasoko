import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { SHOTS, falloff, panOf, type Hearing } from '../src/core/ambience';
import { Physics } from '../src/core/physics';
import { VillageSounds } from '../src/villagers/village-sounds';
import { Villagers } from '../src/villagers';
import { MINASOKO } from '../src/world/maps/minasoko';
import { bellsOf, cascadesOf, nearestSpot, shoreline, streamSpot } from '../src/world/soundscape';
import { LAKE, WEST_STREAM_CHANNEL } from '../src/world/terrain-shape';
import { buildWorldGround, groundObstacles, waterDepth, type WorldGround } from '../src/world/world-level';

let ground: WorldGround;

beforeAll(async () => {
  ground = buildWorldGround(await Physics.create(), MINASOKO);
});

describe('volume e lado', () => {
  it('cheio perto, nada longe, caindo sem degrau', () => {
    expect(falloff(1, 2, 20)).toBe(1);
    expect(falloff(20, 2, 20)).toBe(0);
    expect(falloff(30, 2, 20)).toBe(0);
    let last = 1;
    for (let d = 2; d <= 20; d += 0.5) {
      const v = falloff(d, 2, 20);
      expect(v).toBeLessThanOrEqual(last);
      last = v;
    }
  });

  it('à direita de quem ouve, puxa para a direita; em frente, no meio', () => {
    const h: Hearing = { x: 0, z: 0, rightX: 1, rightZ: 0 };
    expect(panOf(h, 10, 0)).toBeGreaterThan(0.5);
    expect(panOf(h, -10, 0)).toBeLessThan(-0.5);
    expect(Math.abs(panOf(h, 0, -10))).toBeLessThan(0.01);
  });

  it('o sino se ouve de longe; o trabalho dos aldeões, só de perto', () => {
    expect(SHOTS.bell.max).toBeGreaterThan(150);
    for (const kind of ['broom', 'hoe', 'pulley', 'net', 'step'] as const) expect(SHOTS[kind].max).toBeLessThanOrEqual(20);
  });
});

describe('onde ficam as fontes em Minasoko', () => {
  it('a beira do mar e do lago, as cascatinhas do riacho e a torre do sino', () => {
    const sea = MINASOKO.waters.findIndex((w) => w.open);
    const lake = MINASOKO.waters.findIndex((w) => w.muddy);
    const seaShore = shoreline(ground.terrain, ground.waterMasks[sea]);
    const lakeShore = shoreline(ground.terrain, ground.waterMasks[lake]);
    expect(seaShore.length).toBeGreaterThan(40);
    expect(lakeShore.length).toBeGreaterThan(20);
    // Do centro do lago, a beira dele fica a menos de um raio; a do mar, bem mais longe
    expect(nearestSpot(lakeShore, LAKE.x, LAKE.z)!.d).toBeLessThan(LAKE.radius * 1.3);
    expect(nearestSpot(seaShore, LAKE.x, LAKE.z)!.d).toBeGreaterThan(30);
    expect(cascadesOf([WEST_STREAM_CHANNEL])).toHaveLength(WEST_STREAM_CHANNEL.pools.length);
    // O sino da vila e o do santuário da mata
    expect(bellsOf(MINASOKO.sites)).toHaveLength(2);
  });

  it('o som do riacho vem do ponto do canal mais perto, entre os poços e a foz', () => {
    const p = WEST_STREAM_CHANNEL.pointAt(40);
    const spot = streamSpot([WEST_STREAM_CHANNEL], p.x + 3, p.z);
    expect(spot!.d).toBeLessThan(3.5);
    expect(streamSpot([], 0, 0)).toBeNull();
  });
});

describe('o trabalho dos aldeões', () => {
  it('em um minuto de vila, ouve-se vassoura, enxada, roldana, fardo e passos', () => {
    const villagers = new Villagers(
      {},
      {
        terrain: ground.terrain,
        waterDepth: (x, y, z) => waterDepth(MINASOKO.waters, ground.waterMasks, ground.terrain, x, y, z),
        sites: MINASOKO.sites,
        ...groundObstacles(ground),
        posts: MINASOKO.villagers ?? [],
      },
    );
    const tracker = new VillageSounds();
    const heard = new Map<string, number>();
    const far = new THREE.Vector3(500, 0, 500);
    for (let t = 0; t < 60; t += 1 / 30) {
      villagers.update(1 / 30, t, far);
      for (const s of tracker.update(villagers.villagers)) heard.set(s.kind, (heard.get(s.kind) ?? 0) + 1);
    }
    for (const kind of ['broom', 'hoe', 'pulley', 'bale', 'step']) expect(heard.get(kind) ?? 0, kind).toBeGreaterThan(0);
    // Uma varrida por golpe de vassoura, não um som por quadro
    expect(heard.get('broom')!).toBeLessThan(60 * 2 * 2);
  });
});
