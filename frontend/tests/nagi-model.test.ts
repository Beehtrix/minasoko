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

/**
 * A Nagi do jogo e a HD do inventário (`build-nagi.py -- --hd`): mesmo esqueleto, orçamentos próprios.
 * A HD leva ~90 mil triângulos (forma de perto: anatomia, vincos, juntas) e atlas de 8192 px; o teto do arquivo é o medido, com folga.
 */
const HD_MAX_MB = 12; // medido: 9,0 MB (87.144 triângulos, cor e normal em WebP de 8192 px)
const VERSIONS = [
  { file: 'nagi.glb', minTriangles: 0, maxTriangles: 12000, maxMB: 3 },
  { file: 'nagi-hd.glb', minTriangles: 80000, maxTriangles: 100000, maxMB: HD_MAX_MB },
];

describe.each(VERSIONS)('$file (gerado por tools/blender/build-nagi.py)', ({ file, minTriangles, maxTriangles, maxMB }) => {
  const path = fileURLToPath(new URL(`../public/assets/models/${file}`, import.meta.url));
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

  it(`respeita o orçamento: ${minTriangles} a ${maxTriangles} triângulos e arquivo abaixo de ${maxMB} MB`, () => {
    const primitive = gltf.meshes[0].primitives[0];
    const triangles = gltf.accessors[primitive.indices].count / 3;
    expect(triangles).toBeGreaterThanOrEqual(minTriangles);
    expect(triangles).toBeLessThanOrEqual(maxTriangles);
    expect(readFileSync(path).length).toBeLessThan(maxMB * 1024 * 1024);
  });

  it('leva o normal map e as tangentes que ele usa', () => {
    const primitive = gltf.meshes[0].primitives[0];
    expect(primitive.attributes.TANGENT).toBeDefined();
    expect(gltf.materials[primitive.material].normalTexture).toBeDefined();
  });
});
