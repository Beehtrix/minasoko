import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import skeleton from '../src/data/nagi-skeleton.json';
import { NAGI_BONES } from '../src/player/nagi-model';

/** Lê só o bloco JSON de um .glb (sem carregar malha nem textura). */
function readGlbJson(path: string): any {
  const buf = readFileSync(path);
  expect(buf.toString('latin1', 0, 4)).toBe('glTF');
  const length = buf.readUInt32LE(12);
  return JSON.parse(buf.toString('utf8', 20, 20 + length));
}

describe('nagi.glb (gerado por tools/blender/build-nagi.py)', () => {
  const path = fileURLToPath(new URL('../public/assets/models/nagi.glb', import.meta.url));
  const gltf = readGlbJson(path);
  const nodes: any[] = gltf.nodes;
  const parentOf = new Map<number, number>();
  nodes.forEach((n, i) => (n.children ?? []).forEach((c: number) => parentOf.set(c, i)));

  it('tem todos os ossos que as animações usam, mais o do olhar', () => {
    const names = nodes.map((n) => n.name);
    for (const bone of [...NAGI_BONES, 'headLook']) expect(names).toContain(bone);
  });

  it('bate com nagi-skeleton.json: mesma hierarquia e posições, sem rotação de descanso', () => {
    for (const bone of skeleton.bones) {
      const index = nodes.findIndex((n) => n.name === bone.name);
      const node = nodes[index];
      const t = node.translation ?? [0, 0, 0];
      bone.position.forEach((v, k) => expect(t[k]).toBeCloseTo(v, 3));
      const r = node.rotation ?? [0, 0, 0, 1];
      [0, 0, 0, 1].forEach((v, k) => expect(Math.abs(r[k])).toBeCloseTo(v, 4));
      if (bone.parent) expect(nodes[parentOf.get(index)!].name).toBe(bone.parent);
    }
  });

  it('respeita o orçamento: até 12.000 triângulos e arquivo abaixo de 3 MB', () => {
    const primitive = gltf.meshes[0].primitives[0];
    const triangles = gltf.accessors[primitive.indices].count / 3;
    expect(triangles).toBeLessThanOrEqual(12000);
    expect(readFileSync(path).length).toBeLessThan(3 * 1024 * 1024);
  });

  it('leva o normal map e as tangentes que ele usa', () => {
    const primitive = gltf.meshes[0].primitives[0];
    expect(primitive.attributes.TANGENT).toBeDefined();
    expect(gltf.materials[primitive.material].normalTexture).toBeDefined();
  });
});
