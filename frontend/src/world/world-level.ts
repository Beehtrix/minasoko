import * as THREE from 'three';
import type GUI from 'lil-gui';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { Assets } from '../core/assets';
import { RAPIER, type Physics } from '../core/physics';
import type { GrassDensity } from '../core/settings';
import { disposeObject } from '../render/dispose';
import { RetroSky } from '../render/retro-sky';
import { RetroWater } from '../render/retro-water';
import { wind } from '../render/wind';
import { Animals, loadAnimalModels, type AnimalModels, type Obstacle } from '../wildlife/animals';
import { Enemies, loadEnemyModels, type EnemyModels } from '../enemies';
import { Villagers, loadVillagerModels, type VillagerModels } from '../villagers';
import { gateSiteOf } from './gates';
import { Birds, loadBirdModels, type BirdModels } from '../wildlife/birds';
import { Carps, loadCarpModel } from '../wildlife/carps';
import { Forest, TREE_SPECIES, addTreeColliders, loadTreeModels, scatterTrees, type TreeModels, type TreeSpot } from './forest';
import { GRASS_MODEL_URL, Grass, scatterGrass } from './grass';
import type { Level } from './level';
import { Rocks, addRockColliders, loadRockModels, rockShape, scatterRocks, type RockModels, type RockSpot } from './rocks';
import type { MapDefinition, WaterBody } from './maps/map-definition';
import { MINASOKO } from './maps/minasoko';
import { Terrain } from './terrain';
import { createTerrainMesh, loadTerrainTextures, terrainTextureList, type TerrainTextures } from './terrain-mesh';
import { yardOf } from './site-leveling';
import { siteTraining, type TrainingSpot } from '../combat/training-yard';
import { fromSite, type Site, type SitePiece } from './village-layout';
import { LanternFlames, siteLanterns, type Lantern } from './lanterns';
import { bellsOf, cascadesOf, shoreline, type SoundMap } from './soundscape';
import { loadBuilding, placeBuilding, type BuildingModel } from './buildings';
import type { Footprint } from './map-marks';
import { tideConfig } from '../data/config';
import { Floaters } from './floaters';
import { tideMarks } from '../render/tide-marks';
import { TideBellRig, siteTideBells, type TideBell } from './tide-bells';
import { TideChestRig, siteTideChests, type TideChest } from './tide-chest';
import { DistantBackdrop, backdropGroundLevel, mountModelOf, mountModelUrl, type MountModel } from '../render/distant-backdrop';

/** Chão de um mapa: grade, colisão e onde cada água chega. Não desenha nada. */
export interface WorldGround {
  terrain: Terrain;
  spawn: THREE.Vector3;
  /** Uma máscara por água do mapa, na mesma ordem de `def.waters` (ver Terrain.flood). */
  waterMasks: Uint8Array[];
  trees: TreeSpot[];
  rocks: RockSpot[];
}

/** Monta o chão de um mapa: terreno, árvores e pedras, com os colisores. Sem `def`, o de Minasoko. */
export function buildWorldGround(physics: Physics, def: MapDefinition = MINASOKO): WorldGround {
  const terrain = new Terrain(def.size, def.cells, def.heightAt, def.center);
  terrain.addCollider(physics);
  const spawn = flattestSpot(terrain, def.spawnNear.x, def.spawnNear.z, 2);
  spawn.y = terrain.heightAt(spawn.x, spawn.z) + 0.05;
  const waterMasks = def.waters.map((w) => waterMask(terrain, w));
  const trees = scatterTrees(terrain, {
    seaLevel: def.seaLevel,
    waterDepth: (x, y, z) => waterDepth(def.waters, waterMasks, terrain, x, y, z),
    clearings: worldClearings(spawn, def),
    trailAt: def.trailAt,
    ...def.trees,
  });
  addTreeColliders(physics, trees);
  const rocks = scatterRocks(terrain, {
    seaLevel: def.seaLevel,
    waterDepth: (x, y, z) => waterDepth(def.waters, waterMasks, terrain, x, y, z),
    clearings: worldClearings(spawn, def),
    trees,
    trailAt: def.trailAt,
    ...def.rocks,
  });
  addRockColliders(physics, rocks);
  return { terrain, spawn, trees, rocks, waterMasks };
}

/**
 * Até onde uma água chega: o chão abaixo do nível ligado à fonte (Terrain.flood) e, se ela diz onde
 * fica (`covers`), só ali. Os poços de um riacho ficam cada um no seu trecho do canal.
 */
function waterMask(terrain: Terrain, water: WaterBody): Uint8Array {
  // A água da maré chega até onde a alta leva; a controlada, até o nível mais alto dela
  const top = water.control ? water.control.max : water.level + (water.tidal ? tideConfig.high : 0);
  const mask = terrain.flood(top, water.source.x, water.source.z);
  if (!water.covers) return mask;
  for (let i = 0; i < mask.length; i++) {
    if (!mask[i]) continue;
    const ix = i % (terrain.cells + 1);
    const iz = (i - ix) / (terrain.cells + 1);
    if (!water.covers(terrain.coordX(ix), terrain.coordZ(iz))) mask[i] = 0;
  }
  return mask;
}

/**
 * Altura da base de uma peça que fica fora do chão nivelado: a absoluta (`y`), ou o relevo natural
 * no ponto de apoio dela (`ground`). `null` para as peças comuns, que ficam na altura do terreno.
 */
export function pieceHeight(terrain: Terrain, site: Site, p: SitePiece): number | null {
  if (p.y !== undefined) return p.y;
  if (!p.ground) return null;
  const c = Math.cos(p.dyaw ?? 0);
  const s = Math.sin(p.dyaw ?? 0);
  const [gx, gz] = p.ground;
  const at = fromSite(site, (p.dx ?? 0) + gx * c + gz * s, (p.dz ?? 0) - gx * s + gz * c);
  return terrain.heightAt(at.x, at.z);
}

/** Onde não nasce árvore: em volta do spawn e no chão nivelado das construções (com folga). */
export function worldClearings(spawn: THREE.Vector3, def: MapDefinition = MINASOKO): { x: number; z: number; radius: number }[] {
  return [
    { x: spawn.x, z: spawn.z, radius: 7 },
    ...def.clearings,
    ...def.sites.map((s) => ({ x: s.x, z: s.z, radius: Math.hypot(s.halfX, s.halfZ) + 2.5 })),
  ];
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
 * `masks`: o alcance de cada água (WorldGround.waterMasks), para as que não dizem onde ficam.
 * `tide`: a maré agora (world/tide.ts), somada ao nível das águas `tidal`; sem isto, o mar médio.
 * `levels`: o nível agora de cada água (mesma ordem de `waters`), lido só nas controladas
 * (`control`, world/water-levels.ts); sem isto, elas ficam no `level`.
 */
export function waterDepth(
  waters: WaterBody[],
  masks: Uint8Array[] | null,
  terrain: Terrain,
  x: number,
  y: number,
  z: number,
  tide = 0,
  levels?: ArrayLike<number>,
): number {
  if (!terrain.contains(x, z)) {
    const open = waters.find((w) => w.open);
    return open ? levelOf(open, tide) - y : 0;
  }
  const ground = terrain.heightAt(x, z);
  for (let i = 0; i < waters.length; i++) {
    const water = waters[i];
    const level = water.control && levels ? levels[i] : levelOf(water, tide);
    if (ground >= level) continue;
    if (water.covers ? water.covers(x, z) : masks !== null && floods(terrain, masks[i], x, z)) return level - y;
  }
  return 0;
}

/** O nível de uma água com a maré `tide`. */
export function levelOf(water: WaterBody, tide: number): number {
  return water.tidal ? water.level + tide : water.level;
}

/** A inundação desta máscara chega à célula de (x, z)? */
function floods(terrain: Terrain, mask: Uint8Array, x: number, z: number): boolean {
  const ix = Math.min(terrain.cells - 1, Math.max(0, Math.floor((x - terrain.minX) / terrain.step)));
  const iz = Math.min(terrain.cells - 1, Math.max(0, Math.floor((z - terrain.minZ) / terrain.step)));
  return (
    mask[terrain.index(ix, iz)] + mask[terrain.index(ix + 1, iz)] + mask[terrain.index(ix, iz + 1)] + mask[terrain.index(ix + 1, iz + 1)] > 0
  );
}

/** As máscaras de Minasoko de cada terreno, feitas na primeira consulta (worldWaterDepth). */
const minasokoMasks = new WeakMap<Terrain, Uint8Array[]>();

/** Profundidade da água em Minasoko (lago e mar), só com o terreno; `tide`: a maré agora. */
export function worldWaterDepth(terrain: Terrain, x: number, y: number, z: number, tide = 0): number {
  let masks = minasokoMasks.get(terrain);
  if (!masks) {
    masks = MINASOKO.waters.map((w) => waterMask(terrain, w));
    minasokoMasks.set(terrain, masks);
  }
  return waterDepth(MINASOKO.waters, masks, terrain, x, y, z, tide);
}

/** Altura do que houver em (x, z) visto de cima (telhado, pedra, chão); `null` fora de tudo. */
export function topAt(physics: Physics, x: number, z: number): number | null {
  const hit = physics.world.castRay(new RAPIER.Ray({ x, y: 400, z }, { x: 0, y: -1, z: 0 }), 800, true);
  return hit ? 400 - hit.timeOfImpact : null;
}

/** Troncos e pedras que bloqueiam, como círculos no chão: o que os animais contornam. */
export function groundObstacles(ground: WorldGround): { trees: Obstacle[]; rocks: Obstacle[] } {
  return {
    trees: ground.trees.map((t) => ({ x: t.x, z: t.z, radius: TREE_SPECIES[t.species].trunk.radius * t.scale })),
    rocks: ground.rocks.filter((r) => rockShape(r).hulls.length > 0).map((r) => ({ x: r.x, z: r.z, radius: rockShape(r).radius * r.scale })),
  };
}

const scratchColor = new THREE.Color();

/**
 * Um mapa do mundo aberto, no estilo retrô realista, montado a partir de uma definição
 * (world/maps): relevo, águas, árvores, construções, céu, luz e pano de fundo. Relevo, texturas,
 * ondas, nuvens, vento e a distribuição das árvores saem de Perlin noise.
 * `dispose()` tira tudo do mundo, para outro mapa entrar no lugar.
 */
export class WorldLevel implements Level {
  readonly root = new THREE.Group();
  readonly spawn: THREE.Vector3;
  readonly terrain: Terrain;
  /** Uma por água da definição, na mesma ordem. */
  readonly waters: RetroWater[];
  private readonly ground: WorldGround;
  private readonly grass: Grass;
  private readonly forest: Forest;
  private readonly rocks: Rocks;
  readonly birds: Birds;
  readonly animals: Animals;
  /** As carpas da água que o mapa indicar (`def.carps`); sem isso, nenhuma. */
  readonly carps: Carps | null = null;
  readonly enemies: Enemies;
  readonly villagers: Villagers;
  /** As lanternas com fogo (as de pedra e as de papel penduradas): acesas, apagadas pelo jato do Mogu, reacesas pela Nagi; as de papel também se cortam. */
  readonly lanterns: Lantern[];
  /** Onde ficam os bonecos de treino (o main monta o pátio: combat/training-yard.ts). */
  readonly training: TrainingSpot[];
  /** A planta de cada peça colocada, para o mapa do menu. */
  readonly footprints: Footprint[] = [];
  private readonly flames: LanternFlames;
  /** O que boia (world/floaters.ts). */
  readonly floaters: Floaters;
  /** Os sinos da maré (world/tide-bells.ts): a Nagi puxa a corda e a maré vira. */
  readonly tideBells: TideBell[];
  private readonly bellRig: TideBellRig;
  /** Os baús que só abrem na maré baixa (world/tide-chest.ts). */
  readonly tideChests: TideChest[];
  private readonly chestRig: TideChestRig;
  /** O Object3D de cada peça colocada (o holder de `placeBuilding`): as features animam os nós. */
  private readonly placed = new Map<SitePiece, THREE.Object3D>();
  /** Onde ficam as fontes dos sons do lugar (core/ambience.ts). */
  readonly sounds: SoundMap;
  private readonly sky: RetroSky;
  private readonly sun: THREE.DirectionalLight;
  private readonly ambient: THREE.HemisphereLight;
  private readonly fog: THREE.Fog;
  private readonly backdrop: DistantBackdrop;
  private readonly sunDir: THREE.Vector3;
  private readonly colliders: RAPIER.Collider[];
  private debugFolder: GUI | null = null;
  private duskAmount = 0;
  /**
   * A maré agora (world/tide.ts): o main passa a cada quadro (`setTide`). Enquanto o mapa se monta,
   * vale a alta: rotas de quem anda e poleiros nascem onde a água nunca chega.
   */
  private tideLevel = tideConfig.high;
  /** O nível agora de cada água controlada (mesma ordem de `def.waters`; as outras ficam no `level`). */
  private readonly levels: Float64Array;
  /** A beira do mar em alguns níveis da maré (para o som das ondas seguir a água). */
  private readonly seaShores: { level: number; points: { x: number; z: number }[] }[];
  private readonly focus = new THREE.Vector3();
  private readonly forward = new THREE.Vector3();
  private readonly eye = new THREE.Vector3();

  static async load(def: MapDefinition, physics: Physics, scene: THREE.Scene, assets: Assets): Promise<WorldLevel> {
    const names = [...new Set(def.sites.flatMap((s) => s.pieces.map((p) => p.model)))];
    const mountName = def.backdrop?.mount?.model;
    const [textures, trees, rocks, grass, birds, animals, enemies, villagers, carps, mount, flotsam, ...models] = await Promise.all([
      loadTerrainTextures(),
      loadTreeModels((url) => assets.loadGLTF(url)),
      loadRockModels((url) => assets.loadGLTF(url)),
      assets.loadGLTF(GRASS_MODEL_URL).catch((err) => {
        console.warn('A grama não carregou', err);
        return null;
      }),
      loadBirdModels((url) => assets.loadGLTF(url)),
      loadAnimalModels((url) => assets.loadGLTF(url)),
      loadEnemyModels((url) => assets.loadGLTF(url)),
      def.villagers?.length ? loadVillagerModels((url) => assets.loadGLTF(url)) : {},
      def.carps ? loadCarpModel((url) => assets.loadGLTF(url)) : null,
      // Sem o modelo, o monte do horizonte sai na malha simples
      mountName
        ? assets.loadGLTF(mountModelUrl(mountName)).then(
            (gltf) => mountModelOf(gltf.scene),
            (err) => {
              console.warn(`O monte "${mountName}" não carregou`, err);
              return null;
            },
          )
        : null,
      // O que boia: sem o modelo, nada boia (o resto do mapa entra igual)
      def.floaters?.length
        ? loadBuilding(assets, 'flotsam').catch((err) => {
            console.warn('O flotsam não carregou', err);
            return null;
          })
        : null,
      // Uma construção que ainda não foi gerada não derruba o mundo: só fica faltando
      ...names.map((name) =>
        loadBuilding(assets, name).catch((err) => {
          console.warn(`Construção "${name}" não carregou`, err);
          return null;
        }),
      ),
    ]);
    return new WorldLevel(def, physics, scene, textures, trees, models.filter((m): m is BuildingModel => m !== null), rocks, grass, birds, animals, enemies, villagers, carps, mount, flotsam);
  }

  constructor(
    readonly def: MapDefinition,
    private readonly physics: Physics,
    private readonly scene: THREE.Scene,
    private readonly textures: TerrainTextures,
    trees: TreeModels,
    buildings: BuildingModel[] = [],
    rocks: RockModels = {},
    grass: GLTF | null = null,
    birds: BirdModels = {},
    animals: AnimalModels = {},
    enemies: EnemyModels = {},
    villagers: VillagerModels = {},
    carps: GLTF | null = null,
    mountModel: MountModel | null = null,
    flotsam: BuildingModel | null = null,
  ) {
    const day = def.mood.day;
    this.tideLevel = def.waters.some((w) => w.tidal) ? tideConfig.high : 0;
    // As águas controladas começam no `start` (o main passa o nível do WaterLevels logo depois)
    this.levels = Float64Array.from(def.waters, (w) => (w.control ? Math.min(w.control.max, Math.max(w.control.min, w.control.start ?? w.level)) : w.level));
    // Tudo o que este construtor põe na física é deste mapa, e sai junto com ele
    const mark = physics.mark();
    const ground = buildWorldGround(physics, def);
    this.ground = ground;
    this.terrain = ground.terrain;
    this.spawn = ground.spawn;
    this.sunDir = day.sunDir.clone();

    this.fog = new THREE.Fog(day.fog, def.fog.near, def.fog.far);
    scene.fog = this.fog;
    scene.background = new THREE.Color(day.fog);

    const terrainMesh = createTerrainMesh(this.terrain, textures, {
      seaLevel: def.seaLevel,
      tideHigh: def.waters.some((w) => w.tidal) ? def.seaLevel + tideConfig.high : undefined,
      lakes: def.waters.flatMap((w, i) => (w.muddy ? [{ mask: ground.waterMasks[i], level: w.level }] : [])),
      yardAt: (x, z) => yardOf(def.sites, x, z),
      trailAt: def.trailAt,
      look: def.ground,
    });
    this.root.add(terrainMesh);

    this.waters = def.waters.map(
      (w, i) => new RetroWater(this.terrain, { ...w.look, level: w.level, mask: ground.waterMasks[i], sky: w.glow ?? day.reflection }),
    );
    for (const water of this.waters) this.root.add(water.mesh);

    this.forest = new Forest(trees, ground.trees);
    this.rocks = new Rocks(rocks, ground.rocks);
    this.root.add(this.forest.object, this.rocks.object);

    // Grama: nasce onde a malha do chão pinta grama (o primeiro dos quatro pesos de cada vértice)
    const splat = terrainMesh.geometry.getAttribute('splat');
    this.grass = new Grass(
      grass,
      grass
        ? scatterGrass(this.terrain, {
            grassWeight: (vertex) => splat.getX(vertex),
            waterDepth: (x, y, z) => waterDepth(def.waters, ground.waterMasks, this.terrain, x, y, z, this.tideLevel, this.levels),
            sites: def.sites,
            trailAt: def.trailAt,
            ...def.grass,
          })
        : [],
      def.ground?.tint,
    );
    this.grass.warm(ground.spawn);
    this.root.add(this.grass.object);

    // Construções: cada peça no chão nivelado do seu terreno
    const placed = this.placed;
    for (const site of def.sites) {
      const y = def.siteHeight(site);
      for (const p of site.pieces) {
        const piece = buildings.find((b) => b.name === p.model)?.pieces.get(p.piece);
        if (!piece) continue;
        const at = fromSite(site, p.dx ?? 0, p.dz ?? 0);
        const yaw = site.yaw + (p.dyaw ?? 0);
        const holder = placeBuilding(piece, physics, new THREE.Vector3(at.x, pieceHeight(this.terrain, site, p) ?? y, at.z), yaw);
        this.root.add(holder);
        placed.set(p, holder);
        // A caixa foi medida com a peça onde ela estava no .glb; colocada, ela fica na origem
        const o = piece.visual.position;
        const { min, max } = piece.box;
        this.footprints.push({ site: site.name, model: p.model, piece: p.piece, x: at.x, z: at.z, yaw, minX: min.x - o.x, maxX: max.x - o.x, minZ: min.z - o.z, maxZ: max.z - o.z });
      }
    }
    this.colliders = physics.collidersSince(mark);
    // O que boia: corpos próprios, fora da lista de colisores fixos (saem em `dispose`)
    this.floaters = new Floaters(flotsam, def.floaters ?? [], physics, {
      heightAt: (x, z) => this.terrain.heightAt(x, z),
      surfaceAt: (x, z, time) => this.surfaceAt(x, z, time),
    });
    this.root.add(this.floaters.object);

    this.lanterns = siteLanterns(def.sites, def.siteHeight);
    this.tideBells = siteTideBells(def.sites, def.siteHeight);
    this.bellRig = new TideBellRig(this.tideBells, (b) => placed.get(b.piece));
    this.tideChests = siteTideChests(def.id, def.sites, def.siteHeight);
    this.chestRig = new TideChestRig(this.tideChests, (c) => placed.get(c.piece));
    this.training = siteTraining(def.sites, def.siteHeight);
    const streams = def.streams ?? [];
    const shoreOf = (pick: (w: WaterBody) => boolean): { x: number; z: number }[] =>
      def.waters.flatMap((w, i) => (pick(w) ? shoreline(this.terrain, ground.waterMasks[i]) : []));
    // O mar com maré: a beira em cinco níveis, da baixa à alta; a de agora entra em `setTide`
    this.seaShores = def.waters.flatMap((w, i) =>
      w.open && w.tidal
        ? [0, 0.25, 0.5, 0.75, 1].map((k) => {
            const level = tideConfig.low + (tideConfig.high - tideConfig.low) * k;
            const high = ground.waterMasks[i];
            const mask = high.map((v, j) => (v && this.terrain.heights[j] < w.level + level ? 1 : 0));
            return { level, points: shoreline(this.terrain, mask) };
          })
        : [],
    );
    this.sounds = {
      streams,
      cascades: cascadesOf(streams),
      seaShore: shoreOf((w) => !!w.open),
      lakeShore: shoreOf((w) => !!w.muddy),
      bells: bellsOf(def.sites),
    };
    // A lanterna de papel cortada solta o barril do próprio poste
    this.flames = new LanternFlames(this.lanterns, (l) => (l.piece ? placed.get(l.piece) : undefined));
    this.root.add(this.flames.object);

    this.birds = new Birds(birds, {
      terrain: this.terrain,
      waterDepth: (x, y, z) => waterDepth(def.waters, ground.waterMasks, this.terrain, x, y, z, this.tideLevel, this.levels),
      sites: def.sites,
      boulders: ground.rocks.filter((r) => r.kind === 'boulder'),
      topAt: (x, z) => topAt(physics, x, z),
      ...def.birds,
    });
    this.root.add(this.birds.object);

    this.animals = new Animals(animals, {
      terrain: this.terrain,
      waterDepth: (x, y, z) => waterDepth(def.waters, ground.waterMasks, this.terrain, x, y, z, this.tideLevel, this.levels),
      sites: def.sites,
      ...groundObstacles(ground),
      seaLevel: def.seaLevel,
      avoid: [{ x: this.spawn.x, z: this.spawn.z, radius: 30 }],
      ...def.animals,
    });
    this.root.add(this.animals.object);

    const carpWater = def.carps ? def.waters.findIndex((w) => w.name === def.carps!.water) : -1;
    if (def.carps && carpWater >= 0) {
      const water = def.waters[carpWater];
      const mask = ground.waterMasks[carpWater];
      this.carps = new Carps(carps, {
        terrain: this.terrain,
        level: water.level,
        covers: water.covers ?? ((x, z) => floods(this.terrain, mask, x, z)),
        count: def.carps.count,
        salt: def.carps.salt,
      });
      this.root.add(this.carps.object);
    }

    this.enemies = new Enemies(enemies, {
      terrain: this.terrain,
      waterDepth: (x, y, z) => waterDepth(def.waters, ground.waterMasks, this.terrain, x, y, z, this.tideLevel, this.levels),
      sites: def.sites,
      gates: def.gates.map((gate) => gateSiteOf(def, gate)),
      ...groundObstacles(ground),
      spawn: this.spawn,
      ...def.enemies,
    }, physics);
    this.root.add(this.enemies.object);

    this.villagers = new Villagers(villagers, {
      terrain: this.terrain,
      waterDepth: (x, y, z) => waterDepth(def.waters, ground.waterMasks, this.terrain, x, y, z, this.tideLevel, this.levels),
      sites: def.sites,
      ...groundObstacles(ground),
      posts: def.villagers ?? [],
    });
    this.root.add(this.villagers.object);

    const bounds = this.terrain.bounds;
    const groundY = backdropGroundLevel(bounds, (x, z) => this.terrain.heightAt(x, z), def.backdrop?.closed ?? false);
    this.backdrop = new DistantBackdrop({ ...def.backdrop, bounds, groundY, haze: day.fog, sunDir: day.sunDir, mountModel });
    this.root.add(this.backdrop.object);

    this.sky = new RetroSky({
      zenith: day.zenith,
      horizon: day.fog,
      cloud: day.cloud,
      sun: day.sunDisc,
      sunDir: day.sunDir,
      cloudiness: day.cloudiness,
    });
    this.root.add(this.sky.mesh);

    this.ambient = new THREE.HemisphereLight(day.ambientSky, day.ambientGround, day.ambientIntensity);
    this.sun = new THREE.DirectionalLight(day.sunColor, day.sunIntensity);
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
    // Montado o mapa, a maré começa no mar médio até o main dizer onde ela está
    this.setTide(0);
    for (const w of def.waters) if (w.control) this.setWaterLevel(w.control.id, this.levels[def.waters.indexOf(w)]);
    // A marca da maré nas construções: até onde a alta chega neste mapa
    tideMarks.uTideHigh.value = this.tidal ? def.seaLevel + tideConfig.high : -1000;
  }

  /**
   * Tira o mapa do mundo: sai da cena, remove os colisores e libera malhas, materiais, sombra e
   * as texturas do chão. Os modelos (.glb) e os materiais das construções ficam: são do jogo todo.
   */
  dispose(): void {
    this.root.removeFromParent();
    this.flames.dispose();
    this.physics.remove(this.colliders);
    this.colliders.length = 0;
    this.enemies.dispose();
    this.floaters.dispose();
    disposeObject(this.root);
    for (const texture of terrainTextureList(this.textures)) texture.dispose();
    this.sun.dispose();
    this.debugFolder?.destroy();
    this.debugFolder = null;
  }

  fixedUpdate(dt: number, time: number): void {
    this.floaters.fixedUpdate(dt, time);
  }

  sync(): void {
    // Os pousos são achados por raio, e a física só responde a raios depois de um passo
    this.birds.settle();
    this.floaters.sync();
  }

  /** A superfície da água em (x, z) agora, com a maré e a onda; null onde não tem água. */
  surfaceAt(x: number, z: number, time: number): number | null {
    const i = this.waterIndexAt(x, z);
    return i < 0 ? null : this.waters[i].heightAt(x, z, time);
  }

  /** Qual água (índice de `def.waters`) cobre (x, z) agora; -1 se nenhuma. */
  private waterIndexAt(x: number, z: number): number {
    const { waters } = this.def;
    if (!this.terrain.contains(x, z)) return waters.findIndex((w) => w.open);
    const ground = this.terrain.heightAt(x, z);
    for (let i = 0; i < waters.length; i++) {
      const water = waters[i];
      if (ground >= this.levelAt(i)) continue;
      if (water.covers ? water.covers(x, z) : floods(this.terrain, this.ground.waterMasks[i], x, z)) return i;
    }
    return -1;
  }

  update(frameDt: number, time: number, camera: THREE.Camera, player?: THREE.Vector3): void {
    wind.uWindTime.value = time;
    for (const water of this.waters) water.update(time);
    this.sky.update(time, camera);
    this.grass.update(camera);
    // A sombra cobre só a região em volta de onde a câmera olha
    camera.getWorldDirection(this.forward);
    camera.getWorldPosition(this.focus).addScaledVector(this.forward, 12);
    this.aimSun(this.focus);
    camera.getWorldPosition(this.eye);
    // Além da névoa nada aparece: mata e pedras de lá nem entram no desenho
    this.forest.update(this.eye, this.fog.far);
    this.rocks.update(this.eye, this.fog.far);
    this.birds.update(frameDt, time, player ?? null, this.eye);
    this.animals.update(frameDt, time, player ?? null, this.eye);
    this.carps?.update(frameDt, time, player ?? null, this.eye);
    this.enemies.update(frameDt, time, this.eye, player ?? null);
    this.villagers.update(frameDt, time, player ?? null, this.eye);
    this.flames.update(frameDt, time);
    this.bellRig.update(frameDt);
    this.chestRig.update(frameDt);
  }

  /** A Nagi começou a puxar a corda deste sino da maré: o badalo e o sino balançam. */
  ringTideBell(bell: TideBell): void {
    this.bellRig.ring(bell);
  }

  /** Este sino ainda está balançando (não dá para puxar de novo)? */
  tideBellSwinging(bell: TideBell): boolean {
    return this.bellRig.swinging(bell);
  }

  /** A Nagi abriu este baú: a tampa sobe. */
  openTideChest(chest: TideChest): void {
    this.chestRig.open(chest);
  }

  /** Põe a tampa no estado do save, sem animar: aberta (se já não estiver abrindo) ou fechada. */
  holdTideChest(chest: TideChest, open: boolean): void {
    this.chestRig.hold(chest, open);
  }

  /**
   * O Object3D colocado desta peça (portas, sinos de comporta, baús: as features giram os nós dele);
   * undefined se o .glb da construção não carregou.
   */
  pieceObject(piece: SitePiece): THREE.Object3D | undefined {
    return this.placed.get(piece);
  }

  /** A peça com este `tag` (SitePiece.tag) no mapa, o terreno dela e o Object3D colocado (se houver). */
  pieceByTag(tag: string): { site: Site; piece: SitePiece; object: THREE.Object3D | undefined } | null {
    for (const site of this.def.sites) {
      const piece = site.pieces.find((p) => p.tag === tag);
      if (piece) return { site, piece, object: this.placed.get(piece) };
    }
    return null;
  }

  /** Opção "Grama" das configurações. */
  setGrass(density: GrassDensity): void {
    this.grass.setDensity(density);
  }

  /** Nível de qualidade: as árvores projetam sombra ou não. */
  setTreeShadows(on: boolean): void {
    this.forest.setShadows(on);
  }

  /** Nível de qualidade: multiplica a distância até onde animais, aves e aldeões são desenhados. */
  setWildlifeRange(factor: number): void {
    this.animals.range = factor;
    this.birds.range = factor;
    if (this.carps) this.carps.range = factor;
    this.villagers.range = factor;
  }

  /** A maré agora (m acima ou abaixo do mar médio): move as águas `tidal` e a profundidade. */
  setTide(level: number): void {
    this.tideLevel = level;
    this.waters.forEach((water, i) => {
      if (this.def.waters[i].tidal) water.tide = level;
    });
    if (this.seaShores.length) {
      let best = this.seaShores[0];
      for (const shore of this.seaShores) if (Math.abs(shore.level - level) < Math.abs(best.level - level)) best = shore;
      this.sounds.seaShore = best.points;
    }
  }

  /**
   * O nível agora de uma água controlada (`control.id`, world/water-levels.ts): move a malha dela e a
   * profundidade. O main passa o do `WaterLevels` a cada quadro.
   */
  setWaterLevel(id: string, level: number): void {
    const i = this.def.waters.findIndex((w) => w.control?.id === id);
    if (i < 0) return;
    this.levels[i] = level;
    this.waters[i].tide = level - this.def.waters[i].level;
  }

  /** O nível agora da água `i` de `def.waters` (maré e controle somados). */
  levelAt(i: number): number {
    const water = this.def.waters[i];
    return water.control ? this.levels[i] : levelOf(water, this.tideLevel);
  }

  /** O mapa tem maré? */
  get tidal(): boolean {
    return this.def.waters.some((w) => w.tidal);
  }

  waterDepthAt(x: number, y: number, z: number): number {
    return waterDepth(this.def.waters, this.ground.waterMasks, this.terrain, x, y, z, this.tideLevel, this.levels);
  }

  /** A profundidade com uma maré qualquer (o mapa do menu desenha o mar médio e o lodo da alta). */
  waterDepthAtTide(x: number, y: number, z: number, tide: number): number {
    return waterDepth(this.def.waters, this.ground.waterMasks, this.terrain, x, y, z, tide, this.levels);
  }

  /** Tem capim alto (do sorteio da grama) a até `reach` m de (x, z)? Para a furtividade (world/stealth.ts). */
  tallGrassAt(x: number, z: number, reach = 0.75): boolean {
    return this.grass.tall.near(x, z, reach);
  }

  /**
   * A luz de fundo agora, para a furtividade: 1 de dia; no crepúsculo cai na proporção do sol e do
   * céu do `def.mood`. (Ainda não há noite: no jogo é sempre 1.)
   */
  ambientLight(): number {
    const day = this.def.mood.day;
    const full = day.sunIntensity + day.ambientIntensity;
    if (full <= 0) return 1;
    return THREE.MathUtils.clamp((this.sun.intensity + this.ambient.intensity) / full, 0, 1);
  }

  /** Quanto do crepúsculo já entrou: 0 = a luz de dia do jogo, 1 = crepúsculo (tela de início). */
  get dusk(): number {
    return this.duskAmount;
  }

  /** Leva a luz do mundo do dia (0) ao crepúsculo (1). Pode ser chamado todo frame. */
  setDusk(amount: number): void {
    const t = THREE.MathUtils.clamp(amount, 0, 1);
    if (t === this.duskAmount) return;
    this.duskAmount = t;
    const { day, dusk } = this.def.mood;
    const mix = (target: THREE.Color, key: 'fog' | 'zenith' | 'cloud' | 'sunDisc' | 'reflection' | 'sunColor' | 'ambientSky' | 'ambientGround' | 'backdrop'): void => {
      target.set(day[key]).lerp(scratchColor.set(dusk[key]), t);
    };
    const num = (key: 'sunIntensity' | 'ambientIntensity' | 'cloudiness'): number => THREE.MathUtils.lerp(day[key], dusk[key], t);
    mix(this.fog.color, 'fog');
    if (this.scene.background instanceof THREE.Color) this.scene.background.copy(this.fog.color);
    const sky = this.sky.uniforms;
    sky.uHorizon.value.copy(this.fog.color);
    mix(sky.uZenith.value, 'zenith');
    mix(sky.uCloud.value, 'cloud');
    mix(sky.uSun.value, 'sunDisc');
    sky.uCloudiness.value = num('cloudiness');
    this.sunDir.copy(day.sunDir).lerp(dusk.sunDir, t).normalize();
    sky.uSunDir.value.copy(this.sunDir);
    this.waters.forEach((water, i) => {
      if (!this.def.waters[i].glow) mix(water.uniforms.uSky.value, 'reflection');
    });
    mix(this.sun.color, 'sunColor');
    this.sun.intensity = num('sunIntensity');
    mix(this.ambient.color, 'ambientSky');
    mix(this.ambient.groundColor, 'ambientGround');
    this.ambient.intensity = num('ambientIntensity');
    this.backdrop.tint((color) => mix(color, 'backdrop'));
  }

  addDebug(gui: GUI): void {
    this.debugFolder?.destroy();
    const f = gui.addFolder('Mundo');
    this.debugFolder = f;
    f.add(this.sun, 'intensity', 0, 5).name('Sol');
    f.add(this.ambient, 'intensity', 0, 4).name('Luz ambiente');
    f.add(this.fog, 'far', 80, 600).name('Névoa (distância)');
    f.add(this.sky.uniforms.uCloudiness, 'value', 0, 1).name('Nuvens');
    f.add(wind.uWindStrength, 'value', 0, 4).name('Vento');
    this.waters.forEach((water, i) => {
      f.add(water.uniforms.uWaveHeight, 'value', 0, 0.6).name(`Ondas: ${this.def.waters[i].name} (m)`);
    });
  }

  private aimSun(focus: THREE.Vector3): void {
    // Arredonda para a sombra não tremer quando a câmera anda
    const x = Math.round(focus.x);
    const z = Math.round(focus.z);
    const y = this.terrain.heightAt(x, z);
    this.sun.target.position.set(x, y, z);
    this.sun.position.set(x, y, z).addScaledVector(this.sunDir, 110);
  }
}
