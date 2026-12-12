import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { Perlin } from '../core/noise';
import { cellRandom } from '../core/random';
import type { GrassDensity } from '../core/settings';
import { applyRetroMaterials, lightBothSides } from '../render/retro-material';
import { applyGrassWind, grassReach } from '../render/wind';
import { cover, groveAt, trailAt } from './ground-cover';
import { anchoredCells, cellStart } from './scatter-grid';
import type { Terrain } from './terrain';
import { distanceToSite, type Site } from './village-layout';

export const GRASS_MODEL_URL = '/assets/models/grass.glb';

/**
 * Peças do grass.glb (tools/blender/build-grass.py): tufos baixos, que cobrem o chão de grama, e
 * capim alto, que nasce em manchas nos campos abertos. `budget`: triângulos por peça.
 */
export const GRASS_PIECES = {
  tuft_a: { tall: false, budget: 20 },
  tuft_b: { tall: false, budget: 20 },
  tuft_c: { tall: false, budget: 20 },
  tall_a: { tall: true, budget: 30 },
  tall_b: { tall: true, budget: 30 },
} as const;

export type GrassPieceId = keyof typeof GRASS_PIECES;
export const GRASS_PIECE_IDS = Object.keys(GRASS_PIECES) as GrassPieceId[];
const TUFTS = GRASS_PIECE_IDS.filter((p) => !GRASS_PIECES[p].tall);
const TALLS = GRASS_PIECE_IDS.filter((p) => GRASS_PIECES[p].tall);

/** Lado de um bloco de grama (m): cada bloco é recortado pela câmera e pela distância por inteiro. */
export const GRASS_BLOCK = 32;
/** Lado da célula do sorteio (m): no máximo um tufo por célula. */
export const GRASS_CELL = 0.6;

export interface GrassSpot {
  piece: GrassPieceId;
  x: number;
  y: number;
  z: number;
  yaw: number;
  scale: number;
  /** Ordem de corte: com menos densidade, ficam os de número menor. De 0 a 1. */
  rank: number;
}

export interface GrassScatterOptions {
  /** Quanto o chão é de grama em cada vértice do terreno (o primeiro peso da malha do chão), de 0 a 1. */
  grassWeight: (vertex: number) => number;
  /** Quanto de água tem acima do ponto (m). */
  waterDepth: (x: number, y: number, z: number) => number;
  sites: readonly Site[];
  /** Caminhos do mapa (0 a 1). Sem isto, as trilhas de ruído. */
  trailAt?: (x: number, z: number) => number;
  /** Multiplica a quantidade (1 = a de Minasoko; 0 = nenhuma). */
  density?: number;
  /** Quanto capim alto o mapa tem (1 = o de Minasoko; 0 = nenhum). */
  tall?: number;
  salt?: number;
}

/** Campos de capim alto: manchas largas, fora dos bosques. */
const meadow = new Perlin(313);

export function meadowAt(x: number, z: number): number {
  return smoothstep(0.16, 0.3, meadow.fbm2(x * 0.018 + 5, z * 0.018 + 5, 3)) * (1 - smoothstep(0.35, 0.6, groveAt(x, z)));
}

/**
 * Onde nasce a grama. O sorteio depende só da posição. Ela segue o chão: nasce onde a malha do
 * terreno pinta grama, e não nasce em caminho, terreno de construção, água, areia, rocha nem
 * ladeira forte.
 */
export function scatterGrass(terrain: Terrain, opts: GrassScatterOptions): GrassSpot[] {
  const spots: GrassSpot[] = [];
  const amount = opts.density ?? 1;
  if (amount <= 0) return spots;
  const trail = opts.trailAt ?? trailAt;
  const salt = (opts.salt ?? 0) * 16 + 900;
  const across = anchoredCells(terrain.minX, terrain.maxX, GRASS_CELL);
  const down = anchoredCells(terrain.minZ, terrain.maxZ, GRASS_CELL);
  const yards = opts.sites.map((site) => ({ site, reach: Math.hypot(site.halfX, site.halfZ) + 6 }));
  const weight = (x: number, z: number): number => {
    // Interpola o peso de grama entre os quatro vértices da célula do terreno
    const gx = Math.min(terrain.cells - 1e-6, Math.max(0, (x - terrain.minX) / terrain.step));
    const gz = Math.min(terrain.cells - 1e-6, Math.max(0, (z - terrain.minZ) / terrain.step));
    const ix = Math.floor(gx);
    const iz = Math.floor(gz);
    const fx = gx - ix;
    const fz = gz - iz;
    const a = opts.grassWeight(terrain.index(ix, iz)) * (1 - fx) + opts.grassWeight(terrain.index(ix + 1, iz)) * fx;
    const b = opts.grassWeight(terrain.index(ix, iz + 1)) * (1 - fx) + opts.grassWeight(terrain.index(ix + 1, iz + 1)) * fx;
    return a * (1 - fz) + b * fz;
  };

  for (let cz = down.from; cz < down.to; cz++) {
    for (let cx = across.from; cx < across.to; cx++) {
      const x = cellStart(cx + cellRandom(cx, cz, salt + 1), GRASS_CELL);
      const z = cellStart(cz + cellRandom(cx, cz, salt + 2), GRASS_CELL);
      const green = weight(x, z);
      if (green < 0.5) continue;
      // Mais rala em manchas, e rareando onde o chão começa a virar terra
      const patch = 0.62 + 0.38 * smoothstep(-0.35, 0.2, cover.fbm2(x * 0.07 + 40, z * 0.07 + 40, 2));
      if (cellRandom(cx, cz, salt + 3) > amount * smoothstep(0.5, 0.88, green) * patch) continue;
      const path = trail(x, z);
      if (path > 0.1) continue;
      if (terrain.slopeAt(x, z) > 36) continue;
      // Só os terrenos por perto entram na conta: além de 6 m, tanto faz a distância
      let yard = Infinity;
      for (const { site, reach } of yards) {
        if (Math.abs(x - site.x) > reach || Math.abs(z - site.z) > reach) continue;
        yard = Math.min(yard, distanceToSite(site, x, z));
      }
      if (yard < 0.7) continue;
      const y = terrain.heightAt(x, z);
      if (opts.waterDepth(x, y, z) > 0) continue;

      const high = (opts.tall ?? 1) * meadowAt(x, z);
      const isTall = high > 0 && path < 0.02 && yard > 5 && green > 0.8 && cellRandom(cx, cz, salt + 7) < 0.7 * high;
      const list = isTall ? TALLS : TUFTS;
      spots.push({
        piece: list[Math.min(list.length - 1, Math.floor(cellRandom(cx, cz, salt + 4) * list.length))],
        x,
        y,
        z,
        yaw: cellRandom(cx, cz, salt + 5) * Math.PI * 2,
        scale: (isTall ? 0.8 : 0.62) + 0.45 * cellRandom(cx, cz, salt + 6),
        rank: cellRandom(cx, cz, salt + 8),
      });
    }
  }
  return spots;
}

/** Lado da célula do índice de capim alto (m). */
const TALL_CELL = 2;

/**
 * Onde tem capim alto, para a furtividade: os tufos altos do mesmo sorteio da grama, numa grade de
 * células de 2 m. Vale a grama sorteada, não a desenhada (a opção "Grama" não muda o esconderijo).
 */
export class TallGrassIndex {
  private readonly cells = new Map<string, { x: number; z: number }[]>();

  constructor(spots: readonly GrassSpot[]) {
    for (const s of spots) {
      if (!GRASS_PIECES[s.piece].tall) continue;
      const key = `${Math.floor(s.x / TALL_CELL)},${Math.floor(s.z / TALL_CELL)}`;
      let list = this.cells.get(key);
      if (!list) this.cells.set(key, (list = []));
      list.push({ x: s.x, z: s.z });
    }
  }

  /** Tem tufo alto a até `reach` m de (x, z)? (`reach` até 2 m.) */
  near(x: number, z: number, reach: number): boolean {
    const cx = Math.floor(x / TALL_CELL);
    const cz = Math.floor(z / TALL_CELL);
    const r2 = reach * reach;
    for (let iz = cz - 1; iz <= cz + 1; iz++) {
      for (let ix = cx - 1; ix <= cx + 1; ix++) {
        for (const s of this.cells.get(`${ix},${iz}`) ?? []) {
          if ((s.x - x) ** 2 + (s.z - z) ** 2 <= r2) return true;
        }
      }
    }
    return false;
  }
}

/** Fração dos tufos desenhada e alcance (m) em cada opção de "Grama" das configurações. */
const DENSITY: Record<GrassDensity, { keep: number; far: number }> = {
  off: { keep: 0, far: 0 },
  low: { keep: 0.5, far: 58 },
  high: { keep: 1, far: 82 },
};

interface Block {
  group: THREE.Group;
  x: number;
  z: number;
  key: string;
  /** Os tufos do bloco, por peça, já na ordem de corte. */
  pieces: Map<GrassPieceId, GrassSpot[]>;
  /** As malhas, só enquanto o bloco está perto da câmera. */
  meshes: THREE.InstancedMesh[] | null;
}

/** Quantos blocos, no máximo, ganham malha num mesmo quadro (o resto fica para os seguintes). */
const BUILDS_PER_FRAME = 3;
/** Um bloco perde as malhas quando fica a mais disto (m) além do alcance. */
const KEEP_BEYOND = GRASS_BLOCK * 2;

/**
 * Desenha a grama em blocos: cada bloco tem uma malha instanciada por peça, com o seu contorno, e
 * só é desenhado se estiver na frente da câmera e perto dela. As malhas de um bloco só existem
 * enquanto ele está por perto: num mapa grande, a grama longe não ocupa memória de vídeo.
 * O vento é o do mundo; a cor de cada tufo acompanha as manchas claras e escuras do chão (a mesma
 * conta de terrain-mesh.ts).
 */
export class Grass {
  readonly object = new THREE.Group();
  private readonly blocks: Block[] = [];
  private far = DENSITY.high.far;
  private keep = DENSITY.high.keep;
  private readonly eye = new THREE.Vector3();
  private readonly lastEye = new THREE.Vector3(Infinity, 0, 0);
  private readonly sources = new Map<GrassPieceId, THREE.Mesh>();
  private material: THREE.Material | null = null;
  private readonly tone: THREE.Color;
  private readonly total: number;
  /** Onde tem capim alto (para a furtividade). */
  readonly tall: TallGrassIndex;

  constructor(gltf: GLTF | null, spots: GrassSpot[], tint: THREE.ColorRepresentation = '#ffffff') {
    this.object.name = 'grass';
    this.tall = new TallGrassIndex(spots);
    this.tone = new THREE.Color(tint);
    this.total = gltf ? spots.length : 0;
    if (!gltf || spots.length === 0) return;
    applyRetroMaterials(gltf.scene);
    for (const piece of GRASS_PIECE_IDS) {
      const source = gltf.scene.getObjectByName(piece) as THREE.Mesh | undefined;
      if (!source?.isMesh) throw new Error(`Peça "${piece}" não encontrada em ${GRASS_MODEL_URL}`);
      this.sources.set(piece, source);
    }
    const base = this.sources.get('tuft_a')!.material as THREE.MeshLambertMaterial;
    const material = applyGrassWind(lightBothSides(base.clone()));
    material.side = THREE.DoubleSide;
    this.material = material;

    // Separa por bloco e por peça; dentro de cada peça, na ordem de corte
    const byBlock = new Map<string, Map<GrassPieceId, GrassSpot[]>>();
    for (const s of spots) {
      const key = `${Math.floor(s.x / GRASS_BLOCK)},${Math.floor(s.z / GRASS_BLOCK)}`;
      let pieces = byBlock.get(key);
      if (!pieces) byBlock.set(key, (pieces = new Map()));
      let list = pieces.get(s.piece);
      if (!list) pieces.set(s.piece, (list = []));
      list.push(s);
    }
    for (const [key, pieces] of byBlock) {
      const [bx, bz] = key.split(',').map(Number);
      for (const list of pieces.values()) list.sort((a, b) => a.rank - b.rank);
      const block: Block = { group: new THREE.Group(), x: (bx + 0.5) * GRASS_BLOCK, z: (bz + 0.5) * GRASS_BLOCK, key, pieces, meshes: null };
      block.group.visible = false;
      this.blocks.push(block);
      this.object.add(block.group);
    }
  }

  /** Quantos tufos existem (com a densidade no máximo). */
  get count(): number {
    return this.total;
  }

  /** Quantos blocos estão com as malhas montadas agora. */
  get builtBlocks(): number {
    return this.blocks.reduce((n, b) => n + (b.meshes ? 1 : 0), 0);
  }

  /** Opção "Grama" das configurações. */
  setDensity(density: GrassDensity): void {
    const { keep, far } = DENSITY[density];
    this.far = far;
    this.keep = keep;
    this.object.visible = keep > 0;
    for (const block of this.blocks) for (const mesh of block.meshes ?? []) mesh.count = Math.ceil((mesh.userData.total as number) * keep);
  }

  /** Todo frame: esconde os blocos longe da câmera, monta os que chegaram perto e solta os que ficaram para trás. */
  update(camera: THREE.Camera): void {
    if (!this.object.visible) return;
    grassReach.uGrassFar.value = this.far;
    camera.getWorldPosition(this.eye);
    // A câmera pulou (viagem, renascer): monta tudo em volta de uma vez, sem a grama surgir aos poucos
    if (this.lastEye.distanceTo(this.eye) > GRASS_BLOCK) this.warm(this.eye);
    this.lastEye.copy(this.eye);
    const reach = this.far + GRASS_BLOCK * 0.71;
    // Os mais próximos primeiro: são os que a câmera vê antes
    let budget = BUILDS_PER_FRAME;
    const waiting: { block: Block; d: number }[] = [];
    for (const block of this.blocks) {
      const d = Math.hypot(block.x - this.eye.x, block.z - this.eye.z);
      block.group.visible = d < reach && block.meshes !== null;
      if (d < reach && !block.meshes) waiting.push({ block, d });
      else if (d > reach + KEEP_BEYOND && block.meshes) this.drop(block);
    }
    if (waiting.length === 0) return;
    waiting.sort((a, b) => a.d - b.d);
    for (const { block } of waiting) {
      if (budget-- <= 0) break;
      this.build(block);
      block.group.visible = true;
    }
  }

  /** Monta de uma vez tudo o que está ao alcance de `eye` (ao carregar o mapa, para a grama não surgir aos poucos). */
  warm(eye: THREE.Vector3): void {
    const reach = this.far + GRASS_BLOCK * 0.71;
    for (const block of this.blocks) {
      if (!block.meshes && Math.hypot(block.x - eye.x, block.z - eye.z) < reach) this.build(block);
    }
  }

  private build(block: Block): void {
    block.meshes = [];
    for (const [piece, list] of block.pieces) {
      const mesh = new THREE.InstancedMesh(this.sources.get(piece)!.geometry, this.material!, list.length);
      list.forEach((s, i) => {
        position.set(s.x, s.y, s.z);
        quaternion.setFromAxisAngle(up, s.yaw);
        scale.set(s.scale, s.scale * (0.85 + 0.3 * s.rank), s.scale);
        mesh.setMatrixAt(i, matrix.compose(position, quaternion, scale));
        const m = 0.9 + 0.2 * cover.fbm2(s.x * 0.02 + 30, s.z * 0.02, 3) + 0.1 * (s.rank - 0.5);
        const warm = 0.05 * cover.noise2(s.x * 0.012, s.z * 0.012 + 60);
        mesh.setColorAt(i, color.setRGB(m * (1 + warm) * this.tone.r, m * this.tone.g, m * (1 - warm * 1.5) * this.tone.b));
      });
      mesh.instanceMatrix.needsUpdate = true;
      mesh.computeBoundingSphere();
      mesh.userData.total = list.length;
      mesh.count = Math.ceil(list.length * this.keep);
      mesh.name = `grass-${piece}-${block.key}`;
      mesh.castShadow = false;
      mesh.receiveShadow = true;
      block.meshes.push(mesh);
      block.group.add(mesh);
    }
  }

  private drop(block: Block): void {
    for (const mesh of block.meshes ?? []) {
      block.group.remove(mesh);
      mesh.dispose();
    }
    block.meshes = null;
    block.group.visible = false;
  }
}

const matrix = new THREE.Matrix4();
const position = new THREE.Vector3();
const quaternion = new THREE.Quaternion();
const scale = new THREE.Vector3();
const up = new THREE.Vector3(0, 1, 0);
const color = new THREE.Color();

function smoothstep(e0: number, e1: number, x: number): number {
  const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0)));
  return t * t * (3 - 2 * t);
}
