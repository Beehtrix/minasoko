import * as THREE from 'three';
import type GUI from 'lil-gui';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { Assets } from '../core/assets';
import type { Physics } from '../core/physics';
import { RetroSky } from '../render/retro-sky';
import { RetroWater } from '../render/retro-water';
import { wind } from '../render/wind';
import { Forest, PINE_MODEL_URL, addTreeColliders, scatterPines, type TreeSpot } from './forest';
import type { Level } from './level';
import { Terrain } from './terrain';
import { createTerrainMesh, loadTerrainTextures, type TerrainTextures } from './terrain-mesh';
import { LAKE, SEA_LEVEL, WORLD_SIZE, terrainHeight } from './terrain-shape';

/** Células por lado do terreno (2 m cada). */
const CELLS = 128;
const FOG_COLOR = '#b7c6cf';
/** O que a água reflete: um tom entre o horizonte e o alto do céu. */
const SKY_REFLECTION = '#8eaecb';
/** De onde vem a luz: sol de fim de tarde, a sudoeste. */
const SUN_DIR = new THREE.Vector3(-0.6, 0.58, 0.5).normalize();

/** Chão do recorte de mundo: grade, colisão e onde cada água chega. Não desenha nada. */
export interface WorldGround {
  terrain: Terrain;
  spawn: THREE.Vector3;
  seaMask: Uint8Array;
  lakeMask: Uint8Array;
  pines: TreeSpot[];
}

export function buildWorldGround(physics: Physics): WorldGround {
  const terrain = new Terrain(WORLD_SIZE, CELLS, terrainHeight);
  terrain.addCollider(physics);
  const spawn = flattestSpot(terrain, 4, 26, 12);
  spawn.y = terrain.heightAt(spawn.x, spawn.z) + 0.05;
  const pines = scatterPines(terrain, {
    seaLevel: SEA_LEVEL,
    waterDepth: (x, y, z) => worldWaterDepth(terrain, x, y, z),
    clearings: [{ x: spawn.x, z: spawn.z, radius: 7 }],
  });
  addTreeColliders(physics, pines);
  return {
    terrain,
    spawn,
    pines,
    seaMask: terrain.flood(SEA_LEVEL, 0, WORLD_SIZE / 2 - 4),
    lakeMask: terrain.flood(LAKE.level, LAKE.x, LAKE.z),
  };
}

/** O ponto mais plano num quadrado de lado 2 × `reach` em volta de (x, z): bom lugar para nascer. */
function flattestSpot(terrain: Terrain, x: number, z: number, reach: number): THREE.Vector3 {
  const best = new THREE.Vector3(x, 0, z);
  let bestSlope = Infinity;
  for (let dz = -reach; dz <= reach; dz += 2) {
    for (let dx = -reach; dx <= reach; dx += 2) {
      const slope = terrain.slopeAt(x + dx, z + dz);
      if (slope < bestSlope) {
        bestSlope = slope;
        best.set(x + dx, 0, z + dz);
      }
    }
  }
  return best;
}

/**
 * Quanto de água tem acima do ponto (m). Zero ou negativo = fora d'água.
 * Considera o nível parado; a onda (centímetros) fica para quando houver nado e boia.
 */
export function worldWaterDepth(terrain: Terrain, x: number, y: number, z: number): number {
  if (!terrain.contains(x, z)) return SEA_LEVEL - y;
  const ground = terrain.heightAt(x, z);
  // O lago fica numa bacia acima do mar: só conta dentro da região dele
  if (ground < LAKE.level && Math.hypot(x - LAKE.x, z - LAKE.z) < LAKE.radius * 1.5) return LAKE.level - y;
  if (ground < SEA_LEVEL) return SEA_LEVEL - y;
  return 0;
}

/**
 * Recorte de mundo no estilo retrô realista: montanhas ao norte, lago numa bacia, morro a leste,
 * praia e mar ao sul, pinheiros-negros atrás da praia. Relevo, texturas, ondas, nuvens, vento e a
 * distribuição das árvores saem de Perlin noise.
 * Abrir com ?scene=world.
 */
export class WorldLevel implements Level {
  readonly root = new THREE.Group();
  readonly spawn: THREE.Vector3;
  readonly terrain: Terrain;
  readonly sea: RetroWater;
  readonly lake: RetroWater;
  private readonly sky: RetroSky;
  private readonly sun: THREE.DirectionalLight;
  private readonly ambient: THREE.HemisphereLight;
  private readonly fog: THREE.Fog;
  private readonly focus = new THREE.Vector3();
  private readonly forward = new THREE.Vector3();

  static async load(physics: Physics, scene: THREE.Scene, assets: Assets): Promise<WorldLevel> {
    const [textures, pine] = await Promise.all([loadTerrainTextures(), assets.loadGLTF(PINE_MODEL_URL)]);
    return new WorldLevel(physics, scene, textures, pine);
  }

  constructor(physics: Physics, scene: THREE.Scene, textures: TerrainTextures, pine: GLTF) {
    const ground = buildWorldGround(physics);
    this.terrain = ground.terrain;
    this.spawn = ground.spawn;

    this.fog = new THREE.Fog(FOG_COLOR, 45, 330);
    scene.fog = this.fog;
    scene.background = new THREE.Color(FOG_COLOR);

    this.root.add(
      createTerrainMesh(this.terrain, textures, {
        seaLevel: SEA_LEVEL,
        lakes: [{ mask: ground.lakeMask, level: LAKE.level }],
      }),
    );

    // Mar: índigo, com ondas que lavam a praia. Lago: azul-esverdeado e calmo.
    this.sea = new RetroWater(this.terrain, {
      level: SEA_LEVEL,
      mask: ground.seaMask,
      shallow: '#3f8f93',
      deep: '#1d3558',
      sky: SKY_REFLECTION,
      reflect: 0.6,
      deepAt: 3.2,
      waveHeight: 0.14,
      waveLength: 22,
      waveSpeed: 0.4,
      foam: 0.2,
      horizon: 900,
      seed: 4242,
    });
    this.lake = new RetroWater(this.terrain, {
      level: LAKE.level,
      mask: ground.lakeMask,
      shallow: '#4d8f7f',
      deep: '#1f4a4c',
      sky: SKY_REFLECTION,
      reflect: 0.4,
      deepAt: 2.4,
      waveHeight: 0.03,
      waveLength: 10,
      waveSpeed: 0.3,
      rippleSize: 1.0,
      foam: 0.05,
      foamStrength: 0.3,
      seed: 777,
    });
    this.root.add(this.sea.mesh, this.lake.mesh);

    this.root.add(new Forest(pine, ground.pines).object);

    this.sky = new RetroSky({
      zenith: '#4f7fb8',
      horizon: FOG_COLOR,
      cloud: '#f1ece2',
      sun: '#ffe2ae',
      sunDir: SUN_DIR,
      cloudiness: 0.45,
    });
    this.root.add(this.sky.mesh);

    this.ambient = new THREE.HemisphereLight('#c3d3e8', '#7a735c', 1.45);
    this.sun = new THREE.DirectionalLight('#ffe6c0', 2.2);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    const c = this.sun.shadow.camera;
    c.left = c.bottom = -40;
    c.right = c.top = 40;
    c.near = 1;
    c.far = 220;
    this.sun.shadow.bias = -0.0006;
    this.sun.shadow.normalBias = 0.06;
    this.root.add(this.ambient, this.sun, this.sun.target);
    this.aimSun(this.spawn);
  }

  sync(): void {}

  update(_frameDt: number, time: number, camera: THREE.Camera): void {
    wind.uWindTime.value = time;
    this.sea.update(time);
    this.lake.update(time);
    this.sky.update(time, camera);
    // A sombra cobre só a região em volta de onde a câmera olha
    camera.getWorldDirection(this.forward);
    camera.getWorldPosition(this.focus).addScaledVector(this.forward, 12);
    this.aimSun(this.focus);
  }

  waterDepthAt(x: number, y: number, z: number): number {
    return worldWaterDepth(this.terrain, x, y, z);
  }

  addDebug(gui: GUI): void {
    const f = gui.addFolder('Mundo');
    f.add(this.sun, 'intensity', 0, 5).name('Sol');
    f.add(this.ambient, 'intensity', 0, 4).name('Luz ambiente');
    f.add(this.fog, 'far', 80, 600).name('Névoa (distância)');
    f.add(this.sky.uniforms.uCloudiness, 'value', 0, 1).name('Nuvens');
    f.add(wind.uWindStrength, 'value', 0, 4).name('Vento');
    f.add(this.sea.uniforms.uWaveHeight, 'value', 0, 0.6).name('Ondas do mar (m)');
    f.add(this.lake.uniforms.uWaveHeight, 'value', 0, 0.2).name('Ondas do lago (m)');
  }

  private aimSun(focus: THREE.Vector3): void {
    // Arredonda para a sombra não tremer quando a câmera anda
    const x = Math.round(focus.x);
    const z = Math.round(focus.z);
    const y = this.terrain.heightAt(x, z);
    this.sun.target.position.set(x, y, z);
    this.sun.position.set(x, y, z).addScaledVector(SUN_DIR, 110);
  }
}
