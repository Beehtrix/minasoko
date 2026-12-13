import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { GameState } from '../src/core/game-state';
import { Physics } from '../src/core/physics';
import type { BuildingModel } from '../src/world/buildings';
import { TREE_VARIANTS, type TreeModels } from '../src/world/forest';
import { playerConfig } from '../src/data/config';
import { GateWatch, gateArrival, gateSiteOf, inGateZone } from '../src/world/gates';
import { HOME_MAP, MAPS, getMap } from '../src/world/maps';
import { riverX } from '../src/world/maps/iwane';
import type { TerrainTextures } from '../src/world/terrain-mesh';
import { buildMapMarks, footprintCorners, markKind, siteLabel, type Footprint } from '../src/world/map-marks';
import { fromSite } from '../src/world/village-layout';
import { WorldLevel, buildWorldGround, waterDepth } from '../src/world/world-level';

/** Um pinheiro de mentira: só as três variações que a floresta procura no .glb. */
function fakePine(): TreeModels {
  const scene = new THREE.Group();
  for (const variant of TREE_VARIANTS) {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(1, 4, 1), new THREE.MeshLambertMaterial());
    mesh.name = `pine_${variant}`;
    scene.add(mesh);
  }
  return { pine: { scene } as unknown as GLTF };
}

/** Uma construção de mentira para cada modelo do mapa: um cubo com colisão, em todas as peças. */
function fakeBuildings(models: Map<string, Set<string>>): BuildingModel[] {
  const cube = new THREE.BoxGeometry(2, 2, 2);
  const hull = Float32Array.from(cube.getAttribute('position').array);
  return [...models].map(([name, pieces]) => ({
    name,
    pieces: new Map(
      [...pieces].map((piece) => [
        piece,
        { name: piece, visual: new THREE.Mesh(cube, new THREE.MeshLambertMaterial()), collision: { hulls: [hull], loose: null }, box: new THREE.Box3() },
      ]),
    ),
  }));
}

/** As texturas do chão, com os normal maps como o jogo carrega (o descarte tem de dar conta deles). */
function fakeTextures(): TerrainTextures {
  const four = () => ({ grass: new THREE.Texture(), dirt: new THREE.Texture(), rock: new THREE.Texture(), sand: new THREE.Texture() });
  return { ...four(), normals: four() };
}

describe('portões', () => {
  it('só dispara ao entrar na zona, e quem chega por um portão não volta sem sair dela', () => {
    const def = MAPS.iwane;
    const gate = def.gates[0];
    const site = gateSiteOf(def, gate);
    const behind = { x: site.x - Math.sin(site.yaw) * 3, z: site.z - Math.cos(site.yaw) * 3 };
    const arrival = gateArrival(site);

    // Andando de dentro do mapa até atrás do torii: dispara uma vez
    const walking = new GateWatch(def);
    expect(walking.update(arrival.x, arrival.z)).toBeNull();
    expect(walking.update(behind.x, behind.z)).toBe(gate);
    expect(walking.update(behind.x, behind.z)).toBeNull();

    // Aparecendo já dentro da zona: nada, até sair e voltar
    const landed = new GateWatch(def);
    expect(landed.update(behind.x, behind.z)).toBeNull();
    expect(landed.update(arrival.x, arrival.z)).toBeNull();
    expect(landed.update(behind.x, behind.z)).toBe(gate);
  });

  it('a viagem só começa jogando e só termina de volta no jogo', () => {
    const game = new GameState();
    expect(game.set('travel')).toBe(false); // do título não se viaja
    game.set('playing');
    expect(game.set('travel')).toBe(true);
    expect(game.playing).toBe(false);
    expect(game.set('paused')).toBe(false); // nem pausa no meio da viagem
    expect(game.set('title')).toBe(false);
    expect(game.set('playing')).toBe(true);
  });

  it('as três províncias ficam em linha: Minasoko, Iwane, Homura (e o templo, pela porta afundada de Minasoko)', () => {
    const torii = (id: string): string[] => MAPS[id].gates.filter((g) => g.kind !== 'door').map((g) => g.to.map);
    expect(torii('minasoko')).toEqual(['iwane']);
    expect(MAPS.minasoko.gates.filter((g) => g.kind === 'door').map((g) => g.to.map)).toEqual(['templo']);
    expect(torii('iwane').sort()).toEqual(['homura', 'minasoko']);
    expect(torii('homura')).toEqual(['iwane']);
    expect(MAPS.templo.gates.map((g) => g.to.map)).toEqual(['minasoko']);
  });

  it('em Iwane, o leito seco do rio liga os dois portões a pé', async () => {
    const def = MAPS.iwane;
    const physics = await Physics.create();
    const ground = buildWorldGround(physics, def);
    // De um portão ao outro (eles ficam a 24 m das bordas norte e sul do mapa de 640 m)
    for (let z = 294; z >= -294; z -= 2) {
      const x = riverX(z);
      const y = ground.terrain.heightAt(x, z);
      expect(ground.terrain.slopeAt(x, z), `z=${z}`).toBeLessThan(25);
      expect(waterDepth(def.waters, ground.waterMasks, ground.terrain, x, y, z), `z=${z}`).toBeLessThan(playerConfig.wadeDepth);
    }
  });
});

describe('mapas', () => {
  it('o mapa inicial existe, e um id desconhecido cai nele', () => {
    expect(MAPS[HOME_MAP]).toBeDefined();
    expect(getMap('não existe').id).toBe(HOME_MAP);
    expect(getMap(null).id).toBe(HOME_MAP);
    for (const [id, def] of Object.entries(MAPS)) expect(def.id).toBe(id);
  });

  for (const def of Object.values(MAPS)) {
    describe(def.name, () => {
      it('a Nagi nasce em chão seco e nenhuma construção fica debaixo d\'água', async () => {
        const physics = await Physics.create();
        const ground = buildWorldGround(physics, def);
        const depth = (x: number, y: number, z: number): number => waterDepth(def.waters, ground.waterMasks, ground.terrain, x, y, z);
        expect(depth(ground.spawn.x, ground.spawn.y, ground.spawn.z)).toBeLessThanOrEqual(0);
        expect(ground.terrain.slopeAt(ground.spawn.x, ground.spawn.z)).toBeLessThan(20);
        // (as salas alagadas do templo ficam debaixo d'água de propósito: tests/temple-map.test.ts)
        for (const site of def.sites.filter((s) => !s.flooded)) {
          const y = def.siteHeight(site);
          for (const [sx, sz] of [[0, 0], [1, 1], [-1, 1], [1, -1], [-1, -1]]) {
            const p = fromSite(site, sx * site.halfX, sz * site.halfZ);
            expect(ground.terrain.contains(p.x, p.z), site.name).toBe(true);
            expect(depth(p.x, y, p.z), site.name).toBeLessThanOrEqual(0);
          }
        }
      });

      it('os portões levam a um portão que traz de volta, e dá para chegar e sair a pé', async () => {
        const physics = await Physics.create();
        const ground = buildWorldGround(physics, def);
        const depth = (x: number, z: number): number =>
          waterDepth(def.waters, ground.waterMasks, ground.terrain, x, ground.terrain.heightAt(x, z), z);
        expect(def.gates.length).toBeGreaterThan(0);
        for (const gate of def.gates) {
          const target = MAPS[gate.to.map];
          expect(target, `${gate.id} leva a um mapa que existe`).toBeDefined();
          const back = target.gates.find((g) => g.id === gate.to.gate);
          expect(back, `${gate.id} chega num portão que existe`).toBeDefined();
          expect(back!.to).toEqual({ map: def.id, gate: gate.id });

          const site = gateSiteOf(def, gate);
          // Um torii, ou a porta do templo (`kind: 'door'`)
          const piece = gate.kind === 'door' ? 'temple-door' : 'torii';
          expect(site.pieces.some((p) => p.model === piece), `tem ${piece}`).toBe(true);
          const arrival = gateArrival(site);
          // Quem chega fica fora da zona de travessia (senão voltaria na hora), no seco e no plano
          expect(inGateZone(site, arrival.x, arrival.z)).toBe(false);
          expect(depth(arrival.x, arrival.z)).toBeLessThanOrEqual(0);
          expect(ground.terrain.slopeAt(arrival.x, arrival.z)).toBeLessThan(10);
          // Olha para dentro do mapa: três passos à frente continua dentro e longe da zona
          const ahead = { x: arrival.x + Math.sin(arrival.facing) * 3, z: arrival.z + Math.cos(arrival.facing) * 3 };
          expect(ground.terrain.contains(ahead.x, ahead.z)).toBe(true);
          expect(inGateZone(site, ahead.x, ahead.z)).toBe(false);
          // A zona fica logo atrás do torii, em chão nivelado
          const behind = { x: site.x - Math.sin(site.yaw) * 3, z: site.z - Math.cos(site.yaw) * 3 };
          expect(inGateZone(site, behind.x, behind.z)).toBe(true);
          expect(ground.terrain.slopeAt(behind.x, behind.z)).toBeLessThan(10);
        }
      });

      it('toda água alcança algum chão', async () => {
        const physics = await Physics.create();
        const ground = buildWorldGround(physics, def);
        def.waters.forEach((water, i) => {
          expect(ground.waterMasks[i].some((v) => v === 1), water.name).toBe(true);
        });
      });

      it('descartar o mapa devolve a física e a cena ao que eram', async () => {
        const physics = await Physics.create();
        const scene = new THREE.Scene();
        const models = new Map<string, Set<string>>();
        for (const site of def.sites) {
          for (const p of site.pieces) models.set(p.model, (models.get(p.model) ?? new Set()).add(p.piece));
        }
        // Um colisor que não é do mapa (como o da Nagi) tem de sobreviver ao descarte
        physics.addFixedBox(new THREE.Vector3(1, 1, 1), new THREE.Vector3(0, 500, 0));
        const before = physics.world.colliders.len();

        const level = new WorldLevel(def, physics, scene, fakeTextures(), fakePine(), fakeBuildings(models));
        scene.add(level.root);
        // Terreno, árvores e pelo menos um sólido por peça de construção
        const pieces = def.sites.reduce((n, s) => n + s.pieces.length, 0);
        expect(physics.world.colliders.len()).toBeGreaterThan(before + pieces);
        // E cada peça deixa a planta para o mapa do menu
        expect(level.footprints).toHaveLength(pieces);
        expect(scene.fog).toBeInstanceOf(THREE.Fog);

        level.dispose();
        expect(physics.world.colliders.len()).toBe(before);
        expect(scene.children).not.toContain(level.root);

        // E outro pode entrar no lugar
        const again = new WorldLevel(def, physics, scene, fakeTextures(), fakePine(), fakeBuildings(models));
        expect(again.spawn.distanceTo(level.spawn)).toBeLessThan(1e-6);
        again.dispose();
        expect(physics.world.colliders.len()).toBe(before);
      });
    });
  }
});

describe('marcas do mapa do menu', () => {
  const box = { minX: -2, maxX: 2, minZ: -1, maxZ: 1 };
  const piece = (extra: Partial<Footprint> = {}): Footprint => ({ site: 's', model: 'house-minka', piece: 'house-minka', x: 10, z: 20, yaw: 0, ...box, ...extra });

  it('a planta gira com a peça, como fromSite', () => {
    expect(footprintCorners(piece()).map(([x, z]) => [x, z])).toEqual([
      [8, 19],
      [12, 19],
      [12, 21],
      [8, 21],
    ]);
    const site = { name: 's', x: 10, z: 20, yaw: Math.PI / 2, halfX: 1, halfZ: 1, blend: 1, pieces: [] };
    const turned = footprintCorners(piece({ yaw: Math.PI / 2 }));
    const expected = [
      [-2, -1],
      [2, -1],
      [2, 1],
      [-2, 1],
    ].map(([lx, lz]) => fromSite(site, lx, lz));
    turned.forEach(([x, z], i) => {
      expect(x).toBeCloseTo(expected[i].x, 9);
      expect(z).toBeCloseTo(expected[i].z, 9);
    });
  });

  it('separa construção, ponte e miudeza', () => {
    expect(markKind(piece())).toBe('building');
    expect(markKind(piece({ model: 'bridge', piece: 'bridge-flat' }))).toBe('bridge');
    expect(markKind(piece({ model: 'stone-lantern', piece: 'stone-lantern' }))).toBe('small');
    expect(markKind(piece({ minX: -0.5, maxX: 0.5, minZ: -0.5, maxZ: 0.5 }))).toBe('small');
  });

  it('o nome do terreno sai com maiúscula, troca pelo do mapa ou some', () => {
    const site = { name: 'casa do chefe', x: 0, z: 0, yaw: 0, halfX: 1, halfZ: 1, blend: 1, pieces: [] };
    expect(siteLabel(site)).toBe('Casa do chefe');
    expect(siteLabel({ ...site, mapLabel: 'solar' })).toBe('Solar');
    expect(siteLabel({ ...site, mapLabel: false })).toBeNull();
  });

  for (const def of Object.values(MAPS)) {
    it(`${def.name}: portões apontam para fora e levam a um mapa que existe; os lugares ficam no mapa`, () => {
      const marks = buildMapMarks(def, [piece()], (id) => MAPS[id]);
      expect(marks.gates).toHaveLength(def.gates.length);
      for (const gate of marks.gates) {
        expect(Object.values(MAPS).some((m) => m.name === gate.name && m.kanji === gate.kanji)).toBe(true);
        expect(Math.hypot(gate.out.x, gate.out.z)).toBeCloseTo(1, 6);
        // Sair leva para mais perto da borda do mapa
        const mid = def.center ?? { x: 0, z: 0 };
        const edge = (x: number, z: number): number => def.size / 2 - Math.max(Math.abs(x - mid.x), Math.abs(z - mid.z));
        expect(edge(gate.x + gate.out.x * 5, gate.z + gate.out.z * 5)).toBeLessThan(edge(gate.x, gate.z));
      }
      expect(def.places?.length).toBeGreaterThan(0);
      for (const label of marks.labels) {
        expect(Math.abs(label.x - (def.center?.x ?? 0)), label.text).toBeLessThan(def.size / 2);
        expect(Math.abs(label.z - (def.center?.z ?? 0)), label.text).toBeLessThan(def.size / 2);
      }
      // O terreno do portão não leva nome próprio: o portão já mostra o destino
      const gateSites = new Set(def.gates.map((g) => g.site));
      expect(marks.labels.filter((l) => l.rank === 'site')).toHaveLength(def.sites.filter((s) => !gateSites.has(s.name) && siteLabel(s)).length);
    });
  }
});
