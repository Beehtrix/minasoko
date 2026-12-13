import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import type { Hit } from '../src/combat/targets';
import { Physics } from '../src/core/physics';
import { placeBuilding, type BuildingPiece } from '../src/world/buildings';
import { gateSiteOf } from '../src/world/gates';
import { LANTERN_BARREL, LanternFlames, lanternConfig, lanternTargets, lightCircles, siteLanterns } from '../src/world/lanterns';
import { MAPS } from '../src/world/maps';
import type { MapDefinition } from '../src/world/maps/map-definition';
import { distanceToPath } from '../src/world/paths';
import { fromSite, paperLantern, type Site } from '../src/world/village-layout';
import { bounds, glbExists, modelPath, readGlb, triangleCount } from './support/glb';

/**
 * As lanternas de papel penduradas (chōchin): o barril é um nó à parte no .glb, elas ficam nos
 * mapas perto dos portões e das rondas, viram alvo da corda e, cortadas, só um barril aparece:
 * o do poste some e uma cópia dele cai.
 */
const STEP = 1 / 60;
const HIT: Hit = { damage: 1, dirX: 0, dirZ: 1, knockback: 2, lift: 0, finisher: false, x: 0, y: 1.6, z: 0, attack: null };
const PATH = modelPath('paper-lantern');

describe.skipIf(!glbExists(PATH))('paper-lantern.glb: o barril à parte', () => {
  it('o barril é um nó filho do poste, na mesma origem; a colisão continua só o poste', () => {
    const glb = readGlb(PATH);
    const post = glb.json.nodes.find((n: any) => n.name === 'paper-lantern');
    const barrel = glb.json.nodes.findIndex((n: any) => n.name === LANTERN_BARREL);
    expect(barrel).toBeGreaterThanOrEqual(0);
    expect(post.children).toContain(barrel);
    expect(glb.json.nodes[barrel].translation ?? [0, 0, 0]).toEqual([0, 0, 0]);
    expect(triangleCount(glb, LANTERN_BARREL)).toBeGreaterThan(300);
    // Pende na ponta do braço (0,55 m), da boca de baixo (1,45 m) até a argola da tampa
    const box = bounds(glb, LANTERN_BARREL);
    expect((box.min[0] + box.max[0]) / 2).toBeCloseTo(0.55, 2);
    expect((box.min[2] + box.max[2]) / 2).toBeCloseTo(0, 2);
    expect(box.min[1]).toBeGreaterThan(1.35);
    expect(box.max[1]).toBeLessThan(2.1);
    // O poste (sem o barril) não chega perto da lanterna
    expect(bounds(glb, 'paper-lantern').max[1]).toBeGreaterThan(2.4);
    expect(triangleCount(glb, 'paper-lantern_col')).toBeLessThanOrEqual(160);
    expect(bounds(glb, 'paper-lantern_col').max[0]).toBeLessThan(0.2);
  });
});

// As dungeons (o templo afundado) não têm lanternas de papel: só as de pedra, de descanso
describe.each(Object.values(MAPS).filter((m) => !m.dungeon))('lanternas de papel em $name', (def: MapDefinition) => {
  const papers = (): ReturnType<typeof siteLanterns> => siteLanterns(def.sites, def.siteHeight).filter((l) => l.kind === 'paper');

  it('há algumas, e cada uma vira alvo da corda (acesa, pendurada)', () => {
    const list = papers();
    expect(list.length).toBeGreaterThanOrEqual(def.id === 'minasoko' ? 6 : 2);
    expect(list.length).toBeLessThanOrEqual(10);
    const targets = lanternTargets(list, () => {});
    expect(targets).toHaveLength(list.length);
    for (const [i, t] of targets.entries()) {
      expect(t.alive).toBe(true);
      expect(t.lockable).toBe(false);
      // O cordão fica ao alcance: o alvo vai do fundo do barril até o gancho, acima da cabeça
      expect(t.position.y - list[i].ground).toBeCloseTo(1.62 - lanternConfig.cutBelow, 5);
      expect(list[i].piece?.model).toBe('paper-lantern');
    }
  });

  it('o portão de cada mapa tem um par delas, junto das sentinelas', () => {
    // Só os torii: a porta de uma dungeon (o templo afundado, na ilhota da maré) não tem guarda nem lanterna
    for (const gate of def.gates.filter((g) => g.kind !== 'door')) {
      const site = gateSiteOf(def, gate);
      expect(site.pieces.filter((p) => p.model === 'paper-lantern'), gate.site).toHaveLength(2);
    }
  });

  it('os postes ficam no chão nivelado do terreno e fora dos caminhos', () => {
    for (const site of def.sites) {
      for (const p of site.pieces) {
        if (p.model !== 'paper-lantern') continue;
        expect(p.ground, site.name).toBeUndefined();
        expect(Math.abs(p.dx ?? 0), site.name).toBeLessThanOrEqual(site.halfX);
        expect(Math.abs(p.dz ?? 0), site.name).toBeLessThanOrEqual(site.halfZ);
        const at = fromSite(site, p.dx ?? 0, p.dz ?? 0);
        for (const path of def.paths ?? []) {
          expect(distanceToPath(path, at.x, at.z) - path.width / 2, `${site.name} x ${path.name}`).toBeGreaterThan(1.2);
        }
      }
    }
  });
});

describe.skipIf(!glbExists(PATH))('a corda cortada solta o barril de verdade', () => {
  let piece: BuildingPiece;
  let physics: Physics;

  beforeAll(async () => {
    const bytes = readFileSync(PATH);
    const gltf = await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '');
    const visual = gltf.scene.getObjectByName('paper-lantern')!;
    piece = { name: 'paper-lantern', visual, collision: null, box: new THREE.Box3().setFromObject(visual) };
    physics = await Physics.create();
  });

  /** Um terreno com uma lanterna girada, posta como o world-level.ts põe: poste, LOD e tudo. */
  function scene() {
    const site: Site = { name: 'teste', x: 10, z: -4, yaw: 0.7, halfX: 3, halfZ: 3, blend: 2, pieces: [paperLantern(1, -0.5, 0.4)] };
    const ground = 2;
    const [lantern] = siteLanterns([site], () => ground);
    const at = fromSite(site, 1, -0.5);
    const post = placeBuilding(piece, physics, new THREE.Vector3(at.x, ground, at.z), site.yaw + 0.4);
    post.updateMatrixWorld(true);
    const flames = new LanternFlames([lantern], (l) => (l.piece === site.pieces[0] ? post : undefined));
    return { lantern, post, flames, ground };
  }

  it('o barril do poste fica onde a chama está (de perto e de longe, no LOD)', () => {
    const { lantern, post } = scene();
    const barrels = post.getObjectsByProperty('name', LANTERN_BARREL);
    expect(barrels).toHaveLength(2);
    for (const b of barrels) {
      const c = new THREE.Box3().setFromObject(b).getCenter(new THREE.Vector3());
      expect(Math.hypot(c.x - lantern.x, c.z - lantern.z)).toBeLessThan(0.02);
      expect(c.y).toBeGreaterThan(lantern.y);
      expect(c.y).toBeLessThan(lantern.y + 0.2);
    }
  });

  it('cortada: o barril some do poste, uma cópia só cai e tomba, e a luz apaga', () => {
    const { lantern, post, flames, ground } = scene();
    const [target] = lanternTargets([lantern], (l) => void (l.lit = false));
    expect(target.takeHit(HIT)).toBe(true);
    const material = (post.getObjectByName(LANTERN_BARREL)!.children[0] as THREE.Mesh).material as THREE.Material;
    const disposed = vi.spyOn(material, 'dispose');
    for (let i = 0; i < 180; i++) flames.update(STEP, i * STEP);

    // O do poste sumiu (as duas cópias do LOD); o que cai é a cópia do de verdade, não um barril simples
    for (const b of post.getObjectsByProperty('name', LANTERN_BARREL)) expect(b.visible).toBe(false);
    const falling = flames.object.getObjectsByProperty('name', 'lantern-falling');
    expect(falling).toHaveLength(1);
    const copy = falling[0].getObjectByName(LANTERN_BARREL)!;
    expect(copy.visible).toBe(true);
    expect(falling[0].getObjectsByProperty('type', 'Mesh').some((m) => (m as THREE.Mesh).geometry instanceof THREE.LatheGeometry)).toBe(false);
    // Deitado no chão, debaixo de onde pendia
    expect(falling[0].rotation.z).toBeCloseTo(Math.PI / 2, 5);
    flames.object.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(falling[0]);
    expect(box.min.y).toBeGreaterThan(ground - 0.1);
    expect(box.min.y).toBeLessThan(ground + 0.1);
    expect(box.max.y - box.min.y).toBeLessThan(0.5);
    const c = box.getCenter(new THREE.Vector3());
    expect(Math.hypot(c.x - lantern.x, c.z - lantern.z)).toBeLessThan(0.45);

    // Apagada: sem luz no chão, sem chama nem halo
    expect(lantern.lit).toBe(false);
    expect(lightCircles([lantern])).toHaveLength(0);
    expect(flames.object.children.filter((o) => (o as THREE.Sprite).isSprite && o.visible)).toHaveLength(0);

    // Liberar o fogo não libera o material do poste (a cópia o divide com ele)
    flames.dispose();
    expect(disposed).not.toHaveBeenCalled();
  });
});
