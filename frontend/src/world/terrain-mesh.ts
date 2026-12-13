import * as THREE from 'three';
import { loadSharedTexture } from '../core/assets';
import { cover as tint, trailAt } from './ground-cover';
import { yardAt } from './village-layout';
import type { Terrain } from './terrain';

export interface TerrainTextures {
  grass: THREE.Texture;
  dirt: THREE.Texture;
  rock: THREE.Texture;
  sand: THREE.Texture;
  /** Normal maps das quatro (o relevo pequeno do chão). Sem eles, o chão é liso. */
  normals?: { grass: THREE.Texture; dirt: THREE.Texture; rock: THREE.Texture; sand: THREE.Texture };
}

/** Todas as texturas do chão, normal maps inclusive (para descartar ao trocar de mapa). */
export function terrainTextureList(t: TerrainTextures): THREE.Texture[] {
  const list = [t.grass, t.dirt, t.rock, t.sand];
  if (t.normals) list.push(t.normals.grass, t.normals.dirt, t.normals.rock, t.normals.sand);
  return list;
}

/** Margem de um lago: perto da água o chão vira lama. */
export interface LakeShore {
  mask: Uint8Array;
  level: number;
}

/** O que muda no chão de um mapa para outro. Sem nada, é o chão verde de Minasoko. */
export interface GroundLook {
  /** Cor que multiplica o chão todo (poeira, cinza). */
  tint?: THREE.ColorRepresentation;
  /** A grama vira esta textura, menos em manchas: `grassKeep` (0 a 1) é quanto sobra dela. */
  grassTo?: 'dirt' | 'rock' | 'sand';
  grassKeep?: number;
}

/** Quantos metros cada textura cobre antes de repetir. */
const TILE = { grass: 5, dirt: 4, rock: 7, sand: 5 };

/** Carrega as quatro texturas e os normal maps gerados por tools/blender/build-terrain-textures.py. */
export async function loadTerrainTextures(): Promise<TerrainTextures> {
  const load = async (file: string, color: boolean): Promise<THREE.Texture> => {
    // PNG no dev, WebP no build (core/assets.ts)
    const t = await loadSharedTexture(`terrain-${file}`);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    if (color) t.colorSpace = THREE.SRGBColorSpace; // o normal map é dado, não cor
    t.anisotropy = 4; // sem isto o chão vira um borrão quando visto rasante
    return t;
  };
  const names = ['grass', 'dirt', 'rock', 'sand'];
  const [grass, dirt, rock, sand, gN, dN, rN, sN] = await Promise.all([
    ...names.map((n) => load(n, true)),
    ...names.map((n) => load(`${n}-normal`, false)),
  ]);
  return { grass, dirt, rock, sand, normals: { grass: gN, dirt: dN, rock: rN, sand: sN } };
}

/**
 * Malha do terreno. Cada vértice recebe um peso para cada textura (grama, terra, rocha, areia),
 * decidido por altura e inclinação, e uma cor que varia com Perlin noise para a repetição da
 * textura não aparecer. A luz é a mesma dos outros modelos (difusa, sem brilho).
 */
export function createTerrainMesh(
  terrain: Terrain,
  textures: TerrainTextures,
  opts: {
    seaLevel: number;
    /** Até onde a maré alta chega (m): abaixo disso o chão fica molhado, escuro e com lodo. */
    tideHigh?: number;
    lakes?: LakeShore[];
    /** Chão batido em volta das construções (0 a 1). Sem isto, o da vila de Minasoko. */
    yardAt?: (x: number, z: number) => number;
    /** Caminhos de terra (0 a 1). Sem isto, as trilhas de ruído. */
    trailAt?: (x: number, z: number) => number;
    look?: GroundLook;
  },
): THREE.Mesh {
  const yardOf = opts.yardAt ?? yardAt;
  const trailOf = opts.trailAt ?? trailAt;
  const look = opts.look ?? {};
  const tone = new THREE.Color(look.tint ?? '#ffffff');
  const swap = look.grassTo ? { dirt: 1, rock: 2, sand: 3 }[look.grassTo] : 0;
  const weights = [0, 0, 0, 0];
  const { side, cells } = terrain;
  const count = side * side;
  const positions = new Float32Array(count * 3);
  const normals = new Float32Array(count * 3);
  const splat = new Float32Array(count * 4);
  const colors = new Float32Array(count * 3);
  const lakes = (opts.lakes ?? []).map((l) => ({ level: l.level, near: dilate(terrain, l.mask, 3) }));

  for (let iz = 0; iz < side; iz++) {
    for (let ix = 0; ix < side; ix++) {
      const i = terrain.index(ix, iz);
      const x = terrain.coordX(ix);
      const z = terrain.coordZ(iz);
      const h = terrain.heights[i];
      positions.set([x, h, z], i * 3);
      const n = terrain.vertexNormal(ix, iz);
      normals.set(n, i * 3);
      const slope = (Math.acos(n[1]) * 180) / Math.PI;

      // Pesos: rocha no íngreme, areia na praia e no fundo do mar, terra em manchas e ladeiras
      const patch = tint.fbm2(x * 0.045, z * 0.045, 3);
      let rock = smoothstep(33, 43, slope + patch * 6);
      // Nas encostas menos empinadas, manchas de mato tomam conta da rocha
      const moss = tint.fbm2(x * 0.03 + 50, z * 0.03 + 50, 3);
      rock *= 1 - 0.7 * smoothstep(-0.05, 0.3, moss) * (1 - smoothstep(40, 54, slope));
      let sand = 1 - smoothstep(opts.seaLevel + 0.9, opts.seaLevel + 2.2, h + patch * 0.8);
      // Terra: ladeiras, poucas manchas e trilhas finas (onde um ruído largo cruza o zero)
      const trail = trailOf(x, z);
      // ...e o chão batido em volta das construções
      const yard = yardOf(x, z) * (0.75 + 0.25 * patch);
      // Com caminhos desenhados, as manchas soltas quase somem: terra batida é sinal de caminho
      const drawn = opts.trailAt !== undefined;
      let dirt = Math.max(smoothstep(21, 31, slope), smoothstep(0.34, 0.5, patch) * (drawn ? 0.25 : 0.7), trail * (drawn ? 1 : 0.9), yard);
      let shade = 1;
      if (opts.tideHigh !== undefined) {
        // A faixa que a maré cobre: areia escura de molhada, com lodo nas partes planas
        const wet = 1 - smoothstep(opts.tideHigh - 0.2, opts.tideHigh + 0.15, h + patch * 0.15);
        const mud = 0.6 * wet * (1 - smoothstep(8, 18, slope)) * smoothstep(-0.2, 0.25, patch + 0.1);
        dirt = Math.max(dirt, mud);
        sand *= 1 - mud;
        shade *= 1 - 0.3 * wet;
      }
      for (const lake of lakes) {
        if (lake.near[i] === 0) continue;
        const mud = 1 - smoothstep(lake.level + 0.15, lake.level + 0.9, h);
        dirt = Math.max(dirt, mud);
        sand *= 1 - mud;
        rock *= 1 - mud * 0.7;
        shade = Math.min(shade, 1 - 0.3 * mud); // lama molhada é mais escura
      }
      sand *= 1 - rock;
      dirt *= (1 - rock) * (1 - sand);
      const grass = Math.max(0, 1 - rock - sand - dirt);
      weights[0] = grass;
      weights[1] = dirt;
      weights[2] = rock;
      weights[3] = sand;
      if (swap) {
        // Mapas secos: a grama só sobra em manchas (as mesmas do mato que cobre a rocha)
        const kept = (look.grassKeep ?? 0) * smoothstep(-0.1, 0.25, moss);
        const gone = grass * (1 - kept);
        weights[0] -= gone;
        weights[swap] += gone;
      }
      splat.set(weights, i * 4);

      // Cor: manchas largas mais claras e amareladas, outras mais escuras e frias
      // Na rocha, faixas horizontais (camadas) que ondulam um pouco
      const strata = 0.1 * rock * tint.noise2(h * 0.22 + tint.noise2(x * 0.03, z * 0.03) * 2, 5.5);
      const m = (0.9 + 0.2 * tint.fbm2(x * 0.02 + 30, z * 0.02, 3) + strata) * shade;
      const warm = 0.05 * tint.noise2(x * 0.012, z * 0.012 + 60);
      colors.set([m * (1 + warm) * tone.r, m * tone.g, m * (1 - warm * 1.5) * tone.b], i * 3);
    }
  }

  // Dois triângulos por célula, cortados pela mesma diagonal da colisão
  const attributes = {
    position: new THREE.BufferAttribute(positions, 3),
    normal: new THREE.BufferAttribute(normals, 3),
    color: new THREE.BufferAttribute(colors, 3),
    splat: new THREE.BufferAttribute(splat, 4),
  };
  // A malha "terrain" guarda os dados do chão inteiro (quem espalha a grama lê os pesos dela), mas
  // não desenha nada: quem desenha são os pedaços, um por quadra, para a câmera só pagar pelo chão
  // que está na frente dela.
  const geo = new THREE.BufferGeometry();
  for (const [name, attribute] of Object.entries(attributes)) geo.setAttribute(name, attribute);
  geo.computeBoundingSphere();
  const mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ visible: false }));
  mesh.name = 'terrain';

  const material = terrainMaterial(textures);
  for (let cz = 0; cz < cells; cz += TERRAIN_CHUNK) {
    for (let cx = 0; cx < cells; cx += TERRAIN_CHUNK) {
      const x1 = Math.min(cells, cx + TERRAIN_CHUNK);
      const z1 = Math.min(cells, cz + TERRAIN_CHUNK);
      const index = new Uint32Array((x1 - cx) * (z1 - cz) * 6);
      let k = 0;
      let low = Infinity;
      let high = -Infinity;
      for (let iz = cz; iz < z1; iz++) {
        for (let ix = cx; ix < x1; ix++) {
          const a = terrain.index(ix, iz);
          const b = terrain.index(ix + 1, iz);
          const c = terrain.index(ix, iz + 1);
          const d = terrain.index(ix + 1, iz + 1);
          index.set([a, c, b, b, c, d], k);
          k += 6;
          for (const v of [a, b, c, d]) {
            low = Math.min(low, terrain.heights[v]);
            high = Math.max(high, terrain.heights[v]);
          }
        }
      }
      const part = new THREE.BufferGeometry();
      for (const [name, attribute] of Object.entries(attributes)) part.setAttribute(name, attribute);
      part.setIndex(new THREE.BufferAttribute(index, 1));
      // O contorno é só o do pedaço (o padrão mediria todos os vértices, que são os do mapa inteiro)
      part.boundingBox = new THREE.Box3(
        new THREE.Vector3(terrain.coordX(cx), low, terrain.coordZ(cz)),
        new THREE.Vector3(terrain.coordX(x1), high, terrain.coordZ(z1)),
      );
      part.boundingSphere = part.boundingBox.getBoundingSphere(new THREE.Sphere());
      const chunk = new THREE.Mesh(part, material);
      chunk.name = `terrain-${cx / TERRAIN_CHUNK}-${cz / TERRAIN_CHUNK}`;
      chunk.receiveShadow = true;
      mesh.add(chunk);
    }
  }
  return mesh;
}

/** Lado de um pedaço do chão, em células da grade (32 células de 2 m = 64 m). */
const TERRAIN_CHUNK = 32;

/** Quanto o normal map inclina a luz do chão (1 = o relevo da textura como foi gerado). */
const BUMP = 1;

/**
 * Material difuso (Lambert) com a mistura das quatro texturas no lugar do mapa de cor. Com os normal
 * maps, a normal do chão também é a mistura das quatro: a grama, a terra e a areia projetadas de
 * cima (x e z do mundo são o U e o V da textura) e a rocha dos três lados, como a cor dela.
 */
function terrainMaterial(tex: TerrainTextures): THREE.Material {
  const mat = new THREE.MeshLambertMaterial({ vertexColors: true });
  if (tex.normals) mat.defines = { TERRAIN_NORMALS: '' };
  mat.onBeforeCompile = (shader) => {
    if (tex.normals) {
      shader.uniforms.nGrass = { value: tex.normals.grass };
      shader.uniforms.nDirt = { value: tex.normals.dirt };
      shader.uniforms.nRock = { value: tex.normals.rock };
      shader.uniforms.nSand = { value: tex.normals.sand };
      shader.uniforms.uBump = { value: BUMP };
    }
    shader.uniforms.tGrass = { value: tex.grass };
    shader.uniforms.tDirt = { value: tex.dirt };
    shader.uniforms.tRock = { value: tex.rock };
    shader.uniforms.tSand = { value: tex.sand };
    shader.uniforms.uTile = { value: new THREE.Vector4(1 / TILE.grass, 1 / TILE.dirt, 1 / TILE.rock, 1 / TILE.sand) };
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        /* glsl */ `#include <common>
        attribute vec4 splat;
        varying vec4 vSplat;
        varying vec3 vTerrainPos;
        varying vec3 vTerrainNormal;`,
      )
      .replace(
        '#include <begin_vertex>',
        /* glsl */ `#include <begin_vertex>
        vSplat = splat;
        vTerrainPos = position; // a malha fica na origem: posição local = posição no mundo
        vTerrainNormal = normal;`,
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        /* glsl */ `#include <common>
        uniform sampler2D tGrass, tDirt, tRock, tSand;
        uniform vec4 uTile;
        varying vec4 vSplat;
        varying vec3 vTerrainPos;
        varying vec3 vTerrainNormal;
        #ifdef TERRAIN_NORMALS
        uniform sampler2D nGrass, nDirt, nRock, nSand;
        uniform float uBump;
        vec2 terrainBump(sampler2D s, vec2 uv) { return texture2D(s, uv).xy * 2.0 - 1.0; }
        #endif`,
      )
      .replace(
        '#include <normal_fragment_maps>',
        /* glsl */ `#include <normal_fragment_maps>
        #ifdef TERRAIN_NORMALS
        normal = normalize((viewMatrix * vec4(terrainN, 0.0)).xyz);
        #endif`,
      )
      .replace(
        '#include <map_fragment>',
        /* glsl */ `
        // Cada textura é lida em duas escalas e misturada: de longe a repetição não vira xadrez
        vec2 tp = vTerrainPos.xz;
        vec2 far = tp * 0.23 + 0.37;
        vec3 grass = mix(texture2D(tGrass, tp * uTile.x).rgb, texture2D(tGrass, far * uTile.x).rgb, 0.35);
        vec3 dirt = mix(texture2D(tDirt, tp * uTile.y).rgb, texture2D(tDirt, far * uTile.y).rgb, 0.4);
        vec3 sand = mix(texture2D(tSand, tp * uTile.w).rgb, texture2D(tSand, far * uTile.w).rgb, 0.3);
        // Rocha projetada de três lados, para não esticar nos paredões
        vec3 w = pow(abs(normalize(vTerrainNormal)), vec3(4.0));
        w /= w.x + w.y + w.z;
        vec3 rp = vTerrainPos * uTile.z;
        vec3 rock = texture2D(tRock, rp.zy).rgb * w.x + texture2D(tRock, rp.xz).rgb * w.y + texture2D(tRock, rp.xy).rgb * w.z;
        rock = mix(rock, texture2D(tRock, rp.xz * 0.21 + rp.y * 0.13).rgb, 0.35);
        diffuseColor.rgb *= grass * vSplat.x + dirt * vSplat.y + rock * vSplat.z + sand * vSplat.w;
        #ifdef TERRAIN_NORMALS
        // O relevo de cada textura soma à normal da malha (mistura UDN): nas duas escalas, como a cor
        vec2 flatBump = mix(terrainBump(nGrass, tp * uTile.x), terrainBump(nGrass, far * uTile.x), 0.35) * vSplat.x
          + mix(terrainBump(nDirt, tp * uTile.y), terrainBump(nDirt, far * uTile.y), 0.4) * vSplat.y
          + mix(terrainBump(nSand, tp * uTile.w), terrainBump(nSand, far * uTile.w), 0.3) * vSplat.w;
        vec2 bx = terrainBump(nRock, rp.zy);
        vec2 by = terrainBump(nRock, rp.xz);
        vec2 bz = terrainBump(nRock, rp.xy);
        vec3 rockBump = vec3(0.0, bx.y, bx.x) * w.x + vec3(by.x, 0.0, by.y) * w.y + vec3(bz.x, bz.y, 0.0) * w.z;
        vec3 terrainN = normalize(normalize(vTerrainNormal) + uBump * (vec3(flatBump.x, 0.0, flatBump.y) + rockBump * vSplat.z));
        #endif`,
      );
  };
  return mat;
}

/** Aumenta a máscara em `n` vértices para todos os lados. */
function dilate(terrain: Terrain, mask: Uint8Array, n: number): Uint8Array {
  let cur = mask;
  for (let pass = 0; pass < n; pass++) {
    const next = cur.slice();
    for (let iz = 0; iz < terrain.side; iz++) {
      for (let ix = 0; ix < terrain.side; ix++) {
        if (cur[terrain.index(ix, iz)] === 0) continue;
        for (let dz = -1; dz <= 1; dz++) {
          for (let dx = -1; dx <= 1; dx++) {
            const nx = ix + dx;
            const nz = iz + dz;
            if (nx >= 0 && nz >= 0 && nx < terrain.side && nz < terrain.side) next[terrain.index(nx, nz)] = 1;
          }
        }
      }
    }
    cur = next;
  }
  return cur;
}

function smoothstep(e0: number, e1: number, x: number): number {
  const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0)));
  return t * t * (3 - 2 * t);
}
