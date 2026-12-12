import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { repairTangents } from '../src/render/retro-material';

/** Um quadrado deitado no chão, com o U crescendo para +x: a tangente certa é (1, 0, 0). */
function quad(tangents: number[]): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 1, 0, 0, 1, 0, -1, 0, 0, -1], 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0], 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2));
  g.setAttribute('tangent', new THREE.Float32BufferAttribute(tangents, 4));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  return g;
}

describe('repairTangents', () => {
  it('refaz a tangente nula pela direção do U, perpendicular à normal', () => {
    const g = quad([1, 0, 0, 1, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1]);
    expect(repairTangents(g)).toBe(1);
    const t = g.getAttribute('tangent');
    expect(t.getX(1)).toBeCloseTo(1);
    expect(t.getY(1)).toBeCloseTo(0);
    expect(t.getZ(1)).toBeCloseTo(0);
    expect(Math.abs(t.getW(1))).toBe(1);
  });

  it('não mexe nas tangentes boas', () => {
    const g = quad([1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1]);
    expect(repairTangents(g)).toBe(0);
  });
});
