import * as THREE from 'three';

/**
 * Material retrô realista (era PS2): só luz difusa e a textura pintada, sem brilho e sem contorno.
 * Os .glb do Blender chegam com material PBR; `applyRetroMaterials` troca por este.
 */
export interface RetroOptions {
  map?: THREE.Texture | null;
  color?: THREE.ColorRepresentation;
  side?: THREE.Side;
  /** Recorte por alfa (folhagem em placas). */
  alphaTest?: number;
  /** Relevo fino assado (personagens detalhados); a luz continua só difusa. */
  normalMap?: THREE.Texture | null;
  normalScale?: THREE.Vector2;
}

export function retroMaterial(opts: RetroOptions = {}): THREE.MeshLambertMaterial {
  const map = opts.map ?? null;
  if (map) {
    map.colorSpace = THREE.SRGBColorSpace;
    map.magFilter = THREE.LinearFilter;
    map.minFilter = THREE.LinearMipmapLinearFilter;
    map.anisotropy = 1;
  }
  const material = new THREE.MeshLambertMaterial({
    map,
    color: opts.color ?? 0xffffff,
    side: opts.side ?? THREE.FrontSide,
    alphaTest: opts.alphaTest ?? 0,
  });
  if (opts.normalMap) {
    material.normalMap = opts.normalMap;
    // O GLTFLoader já ajusta o sinal de normalScale conforme o modelo traz ou não tangentes
    if (opts.normalScale) material.normalScale.copy(opts.normalScale);
  }
  return material;
}

/** Troca os materiais de um modelo carregado pelos materiais retrô, mantendo as texturas. */
export function applyRetroMaterials(root: THREE.Object3D): void {
  const cache = new Map<THREE.Material, THREE.Material>();
  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;
    const convert = (m: THREE.Material): THREE.Material => {
      let out = cache.get(m);
      if (!out) {
        const std = m as THREE.MeshStandardMaterial;
        out = retroMaterial({
          map: std.map,
          color: std.map ? 0xffffff : std.color,
          side: m.side,
          alphaTest: m.alphaTest,
          normalMap: std.normalMap,
          normalScale: std.normalScale,
        });
        out.name = m.name;
        cache.set(m, out);
      }
      return out;
    };
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(convert) : convert(mesh.material);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    repairTangents(mesh.geometry);
  });
}

/**
 * Tangentes nulas viram NaN no shader do normal map, e o triângulo inteiro sai preto. O exportador
 * do Blender às vezes soma tangentes opostas num vértice (placas de folhagem espelhadas que dividem
 * o mesmo ponto) e grava zero. Aqui cada tangente nula é refeita pelos triângulos que usam o
 * vértice, pela direção em que o U da textura cresce, e endireitada contra a normal.
 */
export function repairTangents(geometry: THREE.BufferGeometry): number {
  const tangent = geometry.getAttribute('tangent') as THREE.BufferAttribute | undefined;
  const position = geometry.getAttribute('position');
  const normal = geometry.getAttribute('normal');
  const uv = geometry.getAttribute('uv');
  if (!tangent || !position || !normal || !uv) return 0;
  const broken = new Set<number>();
  for (let i = 0; i < tangent.count; i++) {
    if (Math.hypot(tangent.getX(i), tangent.getY(i), tangent.getZ(i)) < 1e-4) broken.add(i);
  }
  if (broken.size === 0) return 0;
  const sum = new Map<number, THREE.Vector3>();
  const sign = new Map<number, number>();
  const index = geometry.getIndex();
  const count = index ? index.count : position.count;
  const vert = (k: number): number => (index ? index.getX(k) : k);
  const p = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
  const e1 = new THREE.Vector3();
  const e2 = new THREE.Vector3();
  const t = new THREE.Vector3();
  const b = new THREE.Vector3();
  for (let k = 0; k + 2 < count; k += 3) {
    const tri = [vert(k), vert(k + 1), vert(k + 2)];
    if (!tri.some((v) => broken.has(v))) continue;
    tri.forEach((v, j) => p[j].fromBufferAttribute(position, v));
    e1.subVectors(p[1], p[0]);
    e2.subVectors(p[2], p[0]);
    const du1 = uv.getX(tri[1]) - uv.getX(tri[0]);
    const dv1 = uv.getY(tri[1]) - uv.getY(tri[0]);
    const du2 = uv.getX(tri[2]) - uv.getX(tri[0]);
    const dv2 = uv.getY(tri[2]) - uv.getY(tri[0]);
    const det = du1 * dv2 - du2 * dv1;
    if (Math.abs(det) < 1e-12) continue;
    t.copy(e1).multiplyScalar(dv2).addScaledVector(e2, -dv1).divideScalar(det);
    b.copy(e2).multiplyScalar(du1).addScaledVector(e1, -du2).divideScalar(det);
    for (const v of tri) {
      if (!broken.has(v)) continue;
      const acc = sum.get(v) ?? new THREE.Vector3();
      acc.add(t);
      sum.set(v, acc);
      const n = new THREE.Vector3().fromBufferAttribute(normal, v);
      sign.set(v, new THREE.Vector3().crossVectors(n, t).dot(b) < 0 ? -1 : 1);
    }
  }
  const n = new THREE.Vector3();
  let fixed = 0;
  for (const v of broken) {
    n.fromBufferAttribute(normal, v).normalize();
    const acc = sum.get(v);
    if (acc) acc.addScaledVector(n, -n.dot(acc));
    // Sem triângulo útil, qualquer direção perpendicular à normal serve (o relevo ali é mínimo)
    if (!acc || acc.lengthSq() < 1e-12) {
      t.set(1, 0, 0).addScaledVector(n, -n.x);
      if (t.lengthSq() < 1e-6) t.set(0, 0, 1).addScaledVector(n, -n.z);
    } else t.copy(acc);
    t.normalize();
    tangent.setXYZW(v, t.x, t.y, t.z, sign.get(v) ?? 1);
    fixed++;
  }
  tangent.needsUpdate = true;
  return fixed;
}

/**
 * Folhagem em placas: a luz bate igual na frente e no verso. Sem isto, quem olha a copa por baixo
 * vê o verso das placas com a normal invertida, quase preto.
 */
export function lightBothSides<T extends THREE.Material>(material: T): T {
  const previous = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    previous.call(material, shader, renderer);
    // O three inverte a normal no verso (normal *= faceDirection); multiplicar de novo desfaz. Com
    // normal map, a base tangente também foi invertida (e montada com a normal invertida): desfaz
    // nela também, senão o verso da placa volta a ficar escuro.
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <normal_fragment_begin>',
      /* glsl */ `#include <normal_fragment_begin>
      #ifdef DOUBLE_SIDED
        normal *= faceDirection;
        #ifdef USE_NORMALMAP_TANGENTSPACE
          tbn *= faceDirection;
        #endif
      #endif`,
    );
  };
  const key = material.customProgramCacheKey.bind(material);
  material.customProgramCacheKey = () => `${key()}|both-sides`;
  material.needsUpdate = true;
  return material;
}
