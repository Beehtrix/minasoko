import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { DistantBackdrop, backdropGroundLevel, type MapBounds } from '../src/render/distant-backdrop';
import { MAPS } from '../src/world/maps';
import type { MapDefinition } from '../src/world/maps/map-definition';

function boundsOf(def: MapDefinition): MapBounds {
  const half = def.size / 2;
  const mid = def.center ?? { x: 0, z: 0 };
  return { minX: mid.x - half, maxX: mid.x + half, minZ: mid.z - half, maxZ: mid.z + half };
}

function backdropOf(def: MapDefinition): { bounds: MapBounds; groundY: number; backdrop: DistantBackdrop } {
  const bounds = boundsOf(def);
  const groundY = backdropGroundLevel(bounds, def.heightAt, def.backdrop?.closed ?? false);
  const backdrop = new DistantBackdrop({ ...def.backdrop, bounds, groundY, haze: '#b7c6cf', sunDir: new THREE.Vector3(0, 1, 0) });
  return { bounds, groundY, backdrop };
}

function positionsOf(object: THREE.Object3D): THREE.Vector3[] {
  const attr = (object as THREE.Mesh).geometry.getAttribute('position');
  return Array.from({ length: attr.count }, (_, i) => new THREE.Vector3().fromBufferAttribute(attr, i));
}

describe('pano de fundo', () => {
  for (const def of Object.values(MAPS)) {
    describe(def.name, () => {
      const { bounds, groundY, backdrop } = backdropOf(def);
      const ground = backdrop.object.getObjectByName('far-ground')!;

      it('nada do pano de fundo aparece dentro do retângulo do mapa', () => {
        // Uma folga de 1 mm: os vértices de dentro do chão distante ficam em cima da borda
        const inside = (p: THREE.Vector3): boolean =>
          p.x > bounds.minX + 1e-3 && p.x < bounds.maxX - 1e-3 && p.z > bounds.minZ + 1e-3 && p.z < bounds.maxZ - 1e-3;
        for (const name of ['far-ground', 'hills-near', 'hills-far']) {
          expect(positionsOf(backdrop.object.getObjectByName(name)!).filter(inside), name).toEqual([]);
        }
        // O pé do monte pode entrar (o vulcão de Homura continua a encosta do mapa), mas enterrado
        const mount = backdrop.object.getObjectByName('mount');
        for (const p of mount ? positionsOf(mount).filter(inside) : []) {
          expect(p.y, `monte em (${p.x}, ${p.z})`).toBeLessThan(def.heightAt(p.x, p.z) - 2);
        }
      });

      it('o chão distante fica escondido atrás da borda', () => {
        expect(groundY).toBeLessThanOrEqual(13);
        const onBorder = positionsOf(ground).filter(
          (p) => Math.abs(Math.min(p.x - bounds.minX, bounds.maxX - p.x, p.z - bounds.minZ, bounds.maxZ - p.z)) < 1e-3,
        );
        expect(onBorder.length).toBeGreaterThan(20);
        for (const p of onBorder) {
          expect(p.y, `(${p.x}, ${p.z})`).toBeLessThan(def.heightAt(p.x, p.z) - 2);
        }
      });
    });
  }

  it('em Minasoko o chão distante não existe ao sul, onde é mar', () => {
    const { bounds, backdrop } = backdropOf(MAPS.minasoko);
    const south = bounds.maxZ - 64;
    const ground = positionsOf(backdrop.object.getObjectByName('far-ground')!);
    expect(ground.filter((p) => p.z > south && p.x >= bounds.minX && p.x <= bounds.maxX)).toEqual([]);
  });
});
