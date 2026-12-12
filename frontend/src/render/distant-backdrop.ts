import * as THREE from 'three';
import { Perlin } from '../core/noise';

/** O retângulo do mapa, em metros. */
export interface MapBounds {
  minX: number;
  maxX: number;
  minZ: number;
  maxZ: number;
}

/** O chão distante nunca fica mais alto que isto, mesmo que o barranco da borda seja bem maior. */
const GROUND_MAX = 13;
/** Folga entre o chão distante e o ponto mais baixo da borda que ele encosta. */
const GROUND_CLEARANCE = 3;
/** Num mapa aberto ao sul, o chão distante para a esta distância (m) da borda sul: dali em diante é mar. */
const OPEN_SOUTH = 72;
/** Nos metros finais de cada ponta (mapa aberto), o chão distante mergulha para baixo do mar. */
const GROUND_TAPER = 40;
const GROUND_SUNK = -2;

export interface DistantBackdropOptions {
  /** Limites do mapa: o pano de fundo fica todo do lado de fora deles. */
  bounds: MapBounds;
  /** Altura do chão distante junto à borda (ver `backdropGroundLevel`). */
  groundY?: number;
  /** Cor da névoa: o pé de tudo some nela. */
  haze: THREE.ColorRepresentation;
  /** Direção para onde o sol está (do chão para o céu). */
  sunDir: THREE.Vector3;
  /** Cores do chão distante e das duas fileiras de colinas (a de perto e a de longe). */
  ground?: string;
  near?: string;
  far?: string;
  /** Fecha o horizonte também ao sul. Sem isto, o sul é mar aberto. */
  closed?: boolean;
  /** O monte ao longe: onde fica, o tamanho e as cores da encosta e do cume. `null` = nenhum. */
  /**
   * `model`: o monte modelado que entra no lugar da malha simples. `haze`: quanto da névoa cobre o
   * cume do modelo (0 a 1; o pé some nela de qualquer jeito). Um monte mais distante leva mais.
   */
  mount?: { x: number; z: number; radius: number; height: number; rock?: string; cap?: string; model?: string; haze?: number } | null;
  /**
   * O modelo do monte (`mount.model`), já carregado. Sem ele o monte é a malha simples feita aqui
   * (mapas sem modelo próprio, e os testes).
   */
  mountModel?: MountModel | null;
}

/** Um monte modelado (tools/blender/lib/mountain.py): tamanho unitário, texturas projetadas de cima. */
export interface MountModel {
  geometry: THREE.BufferGeometry;
  /** Cor: rocha, neve e mato, sem a luz do sol. */
  map: THREE.Texture;
  /** Normais no espaço do modelo unitário. */
  normalMap: THREE.Texture;
  /** Brilho próprio (a lava de um vulcão), somado por cima da luz e da névoa. */
  glowMap?: THREE.Texture | null;
}

/** O .glb de um monte modelado. */
export function mountModelUrl(name: string): string {
  return `/assets/models/${name}.glb`;
}

/** Tira de um .glb carregado o que o pano de fundo usa. */
export function mountModelOf(root: THREE.Object3D): MountModel | null {
  let found: MountModel | null = null;
  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (found || !mesh.isMesh) return;
    const material = (Array.isArray(mesh.material) ? mesh.material[0] : mesh.material) as THREE.MeshStandardMaterial;
    if (material.map && material.normalMap) found = { geometry: mesh.geometry, map: material.map, normalMap: material.normalMap, glowMap: material.emissiveMap };
  });
  return found;
}

/**
 * Pano de fundo: duas fileiras de colinas distantes e um monte nevado, em low-poly, já com a cor
 * esmaecida pela distância. Não tem colisão nem recebe a névoa da cena (que a apagaria): é só
 * para o vale ter um horizonte. Fica ao norte, a oeste e a leste; ao sul é mar aberto.
 *
 * Tudo é medido a partir dos limites do mapa: nada do pano de fundo entra no retângulo jogável.
 */
export class DistantBackdrop {
  readonly object = new THREE.Group();
  /** As cores já vêm pintadas nos vértices; `color` tinge tudo de uma vez (ex.: no crepúsculo). */
  readonly material = new THREE.MeshBasicMaterial({ vertexColors: true, fog: false, side: THREE.DoubleSide });
  /** O material do monte modelado, quando há um. */
  private mountMaterial: THREE.ShaderMaterial | null = null;

  constructor(opts: DistantBackdropOptions) {
    const haze = new THREE.Color(opts.haze);
    const sun = opts.sunDir.clone().normalize();
    const material = this.material;

    const closed = opts.closed ?? false;
    const mount = opts.mount === undefined ? { x: -260, z: -980, radius: 520, height: 540 } : opts.mount;
    const b = opts.bounds;
    const center = { x: (b.minX + b.maxX) / 2, z: (b.minZ + b.maxZ) / 2 };
    // Do centro até o canto do mapa: as colinas ficam sempre além disto
    const reach = Math.hypot(b.maxX - b.minX, b.maxZ - b.minZ) / 2;
    const ground = new THREE.Mesh(
      farGround({ bounds: b, outer: reach + 180, y: opts.groundY ?? GROUND_MAX, color: opts.ground ?? '#56764c', haze, closed }),
      material,
    );
    ground.name = 'far-ground';
    const nearHills = new THREE.Mesh(hillRing({ center, radius: reach + 150, height: 44, seed: 11, color: opts.near ?? '#55764f', fade: 0.4, haze, sun, closed }), material);
    nearHills.name = 'hills-near';
    const farHills = new THREE.Mesh(hillRing({ center, radius: reach + 380, height: 62, seed: 23, color: opts.far ?? '#5f7888', fade: 0.66, haze, sun, closed }), material);
    farHills.name = 'hills-far';
    this.object.add(ground, nearHills, farHills);
    if (mount) {
      const model = opts.mountModel;
      if (model) this.mountMaterial = mountMaterial(model, mount, haze, sun);
      const peak = model
        ? new THREE.Mesh(model.geometry.clone().scale(mount.radius, mount.height, mount.radius).translate(mount.x, MOUNT_SUNK, mount.z), this.mountMaterial!)
        : new THREE.Mesh(snowMount({ ...mount, haze, sun }), material);
      peak.name = 'mount';
      this.object.add(peak);
    }
    this.object.name = 'distant-backdrop';
    for (const mesh of this.object.children) mesh.frustumCulled = false;
  }

  /** Tinge o pano de fundo inteiro (o crepúsculo). */
  tint(change: (color: THREE.Color) => void): void {
    change(this.material.color);
    if (this.mountMaterial) (this.mountMaterial.uniforms.uTint.value as THREE.Color).copy(this.material.color);
  }
}

/**
 * A altura em que o chão distante pode ficar sem aparecer dentro do mapa: abaixo do ponto mais
 * baixo da borda que ele encosta (o barranco o esconde), e nunca acima de `GROUND_MAX`.
 */
export function backdropGroundLevel(bounds: MapBounds, heightAt: (x: number, z: number) => number, closed: boolean): number {
  let lowest = Infinity;
  for (const p of borderPath(bounds, closed, 2)) lowest = Math.min(lowest, heightAt(p.x, p.z));
  return Math.min(GROUND_MAX, lowest - GROUND_CLEARANCE);
}

/**
 * A borda do mapa que o chão distante acompanha, ponto a ponto. Num mapa fechado, a volta toda;
 * num aberto, do lado oeste, pelo norte, até o lado leste, parando antes do mar. `along` é a
 * distância até a ponta mais próxima (infinita num mapa fechado, que não tem pontas).
 */
function borderPath(b: MapBounds, closed: boolean, step: number): { x: number; z: number; along: number }[] {
  const south = closed ? b.maxZ : b.maxZ - OPEN_SOUTH;
  const corners: [number, number][] = [
    [b.minX, south],
    [b.minX, b.minZ],
    [b.maxX, b.minZ],
    [b.maxX, south],
  ];
  if (closed) corners.push([b.minX, south]);

  const points: { x: number; z: number; along: number }[] = [];
  let walked = 0;
  for (let i = 0; i + 1 < corners.length; i++) {
    const [ax, az] = corners[i];
    const [bx, bz] = corners[i + 1];
    const len = Math.hypot(bx - ax, bz - az);
    const parts = Math.max(1, Math.ceil(len / step));
    // O último ponto de um trecho é o primeiro do seguinte: só o trecho final inclui o seu
    const last = i + 2 === corners.length ? parts : parts - 1;
    for (let k = 0; k <= last; k++) {
      const t = k / parts;
      points.push({ x: ax + (bx - ax) * t, z: az + (bz - az) * t, along: walked + len * t });
    }
    walked += len;
  }
  for (const p of points) p.along = closed ? Infinity : Math.min(p.along, walked - p.along);
  return points;
}

/**
 * Chão distante: uma faixa plana que sai da borda do mapa para fora, até a primeira fileira de
 * colinas. Sem ela, de um ponto alto se veria o mar por cima do barranco da borda. Começa na
 * borda e nunca dentro dela: um plano solto dentro do mapa aparece como uma faixa chapada por
 * cima da encosta. Não existe ao sul de um mapa aberto, e as pontas mergulham no mar.
 */
function farGround(o: { bounds: MapBounds; outer: number; y: number; color: string; haze: THREE.Color; closed: boolean }): THREE.BufferGeometry {
  const b = o.bounds;
  const cx = (b.minX + b.maxX) / 2;
  const cz = (b.minZ + b.maxZ) / 2;
  const near = new THREE.Color(o.color).lerp(o.haze, 0.3);
  const far = new THREE.Color(o.color).lerp(o.haze, 0.62);
  const positions: number[] = [];
  const colors: number[] = [];
  const index: number[] = [];
  const path = borderPath(b, o.closed, 8);
  path.forEach((p, i) => {
    const y = GROUND_SUNK + (o.y - GROUND_SUNK) * smoothstep(0, GROUND_TAPER, p.along);
    // Para fora, na direção de quem olha do centro do mapa: a faixa nunca cruza a borda
    const reach = o.outer / Math.hypot(p.x - cx, p.z - cz);
    positions.push(p.x, y, p.z, cx + (p.x - cx) * reach, y - 4, cz + (p.z - cz) * reach);
    colors.push(near.r, near.g, near.b, far.r, far.g, far.b);
    if (i + 1 < path.length) index.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
  });
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  geo.setIndex(index);
  return geo;
}

interface RingOptions {
  center: { x: number; z: number };
  radius: number;
  height: number;
  seed: number;
  color: string;
  /** Quanto a distância já apagou a cor (0 = nada, 1 = virou névoa). */
  fade: number;
  haze: THREE.Color;
  sun: THREE.Vector3;
  closed: boolean;
}

/** Uma fileira de colinas em arco, com o alto recortado por Perlin noise. */
function hillRing(o: RingOptions): THREE.BufferGeometry {
  const noise = new Perlin(o.seed);
  const segments = 120;
  const rows = [0, 0.45, 1]; // pé, meia encosta, alto
  const base = new THREE.Color(o.color);
  const positions: number[] = [];
  const colors: number[] = [];
  const index: number[] = [];

  const crest = (a: number): number => {
    // Some para o sul (mar aberto): a = 0 é o leste, pi/2 é o sul
    const south = Math.sin(a);
    const open = o.closed ? 1 : 1 - smoothstep(0.15, 0.75, south);
    const ridge = 0.55 + 0.45 * noise.fbm2(Math.cos(a) * 2.2 + 5, Math.sin(a) * 2.2 + 5, 4);
    return o.height * open * Math.max(0.12, ridge);
  };

  for (let i = 0; i <= segments; i++) {
    const a = (i / segments) * Math.PI * 2;
    const top = crest(a);
    for (const t of rows) {
      // O pé fica mais perto, o alto mais longe: a encosta olha para o vale
      const r = o.radius * (1 + 0.16 * t) + 18 * noise.noise2(a * 3, t * 4 + 9) * t;
      positions.push(o.center.x + Math.cos(a) * r, top * (t * t * 0.4 + t * 0.6) - 6 * (1 - t), o.center.z + Math.sin(a) * r);
    }
  }
  const geo = new THREE.BufferGeometry();
  for (let i = 0; i < segments; i++) {
    for (let r = 0; r < rows.length - 1; r++) {
      const a = i * rows.length + r;
      const b = a + rows.length;
      index.push(a, a + 1, b, b, a + 1, b + 1);
    }
  }
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setIndex(index);
  geo.computeVertexNormals();

  const normal = geo.getAttribute('normal');
  for (let i = 0; i < positions.length / 3; i++) {
    const t = rows[i % rows.length];
    const light = 0.62 + 0.38 * Math.max(0, normal.getX(i) * o.sun.x + normal.getY(i) * o.sun.y + normal.getZ(i) * o.sun.z);
    const tone = 0.9 + 0.2 * noise.noise2(positions[i * 3] * 0.02, positions[i * 3 + 2] * 0.02);
    const c = base.clone().multiplyScalar(light * tone);
    // Mais névoa no pé (some no horizonte) e menos no alto
    c.lerp(o.haze, Math.min(1, o.fade + (1 - o.fade) * (1 - t) * (1 - t)));
    colors.push(c.r, c.g, c.b);
  }
  geo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  return geo;
}

/** O pé do monte fica um pouco abaixo do zero, atrás das colinas. */
const MOUNT_SUNK = -8;

/**
 * Material do monte modelado. A luz é do sol do mapa sobre o mapa de normais (a sombra puxa para o
 * azul do céu); a névoa cresce do cume para o pé, como nas colinas. As mesmas contas estão em
 * `Mount.lit`, que faz a prévia no Blender.
 */
function mountMaterial(
  model: MountModel,
  mount: { radius: number; height: number; haze?: number },
  haze: THREE.Color,
  sun: THREE.Vector3,
): THREE.ShaderMaterial {
  model.map.colorSpace = THREE.SRGBColorSpace;
  model.normalMap.colorSpace = THREE.NoColorSpace;
  if (model.glowMap) model.glowMap.colorSpace = THREE.SRGBColorSpace;
  for (const tex of [model.map, model.normalMap, model.glowMap]) {
    if (!tex) continue;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.anisotropy = 4; // as encostas são vistas de raspão
    tex.needsUpdate = true;
  }
  return new THREE.ShaderMaterial({
    name: 'mount',
    fog: false,
    defines: model.glowMap ? { USE_GLOW: '' } : {},
    uniforms: {
      uMap: { value: model.map },
      uNormalMap: { value: model.normalMap },
      uSun: { value: sun.clone() },
      uHaze: { value: haze.clone() },
      uTint: { value: new THREE.Color(1, 1, 1) },
      uSize: { value: new THREE.Vector3(mount.radius, mount.height, mount.radius) },
      uBase: { value: MOUNT_SUNK },
      uGlowMap: { value: model.glowMap ?? null },
      uHazeTop: { value: mount.haze ?? 0.2 },
    },
    vertexShader: /* glsl */ `
      uniform vec3 uSize;
      uniform float uBase;
      varying vec2 vUv;
      varying float vHeight;
      void main() {
        vUv = uv;
        vHeight = (position.y - uBase) / uSize.y;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uMap;
      uniform sampler2D uNormalMap;
      uniform vec3 uSun;
      uniform vec3 uHaze;
      uniform vec3 uTint;
      uniform vec3 uSize;
      uniform float uHazeTop;
      #ifdef USE_GLOW
        uniform sampler2D uGlowMap;
      #endif
      varying vec2 vUv;
      varying float vHeight;
      const vec3 SHADE = vec3(0.36, 0.43, 0.56);
      const vec3 SUNLIT = vec3(1.08, 1.0, 0.9);
      void main() {
        // A normal foi assada no modelo unitário: esticado, ela se corrige pelo inverso do tamanho
        vec3 n = normalize((texture2D(uNormalMap, vUv).xyz * 2.0 - 1.0) / uSize);
        vec3 color = texture2D(uMap, vUv).rgb * mix(SHADE, SUNLIT, clamp(dot(n, uSun), 0.0, 1.0));
        float t = clamp(vHeight, 0.0, 1.0);
        // Menos névoa que nas colinas: é o relevo do monte que dá o horizonte
        float haze = uHazeTop + (1.0 - uHazeTop) * pow(1.0 - t, 2.6);
        color = mix(color, uHaze, haze) * uTint;
        #ifdef USE_GLOW
          // A lava fura a névoa, mas não toda
          color += texture2D(uGlowMap, vUv).rgb * (1.0 - 0.7 * haze);
        #endif
        gl_FragColor = vec4(color, 1.0);
        #include <colorspace_fragment>
      }
    `,
  });
}

interface MountOptions {
  x: number;
  z: number;
  radius: number;
  height: number;
  rock?: string;
  cap?: string;
  haze: THREE.Color;
  sun: THREE.Vector3;
}

/** O monte nevado: um cone largo de encostas côncavas, com espigões de ruído e neve no alto. */
function snowMount(o: MountOptions): THREE.BufferGeometry {
  const noise = new Perlin(404);
  const around = 28;
  const rings = 9;
  const rock = new THREE.Color(o.rock ?? '#6f7f95');
  const snow = new THREE.Color(o.cap ?? '#f4f7fa');
  const positions: number[] = [];
  const index: number[] = [];

  for (let r = 0; r <= rings; r++) {
    const t = r / rings; // 0 = pé, 1 = cume
    for (let i = 0; i < around; i++) {
      const a = (i / around) * Math.PI * 2;
      const spur = 1 + 0.34 * noise.fbm2(Math.cos(a) * 2.4 + 3, Math.sin(a) * 2.4 + t * 1.5, 3) * (1 - t * 0.6);
      const rad = o.radius * (1 - t) * spur;
      // Encosta côncava: suave no pé, empinada no cume
      const y = o.height * (0.3 * t + 0.7 * t * t) + 9 * noise.noise2(a * 2.5, t * 6) * (1 - t) * t * 4;
      positions.push(o.x + Math.cos(a) * rad, y - 8, o.z + Math.sin(a) * rad);
    }
  }
  for (let r = 0; r < rings; r++) {
    for (let i = 0; i < around; i++) {
      const j = (i + 1) % around;
      const a = r * around + i;
      const b = r * around + j;
      const c = (r + 1) * around + i;
      const d = (r + 1) * around + j;
      index.push(a, c, b, b, c, d);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setIndex(index);
  geo.computeVertexNormals();

  const normal = geo.getAttribute('normal');
  const colors: number[] = [];
  for (let i = 0; i < positions.length / 3; i++) {
    const t = Math.floor(i / around) / rings;
    const a = ((i % around) / around) * Math.PI * 2;
    const light = 0.45 + 0.55 * Math.max(0, normal.getX(i) * o.sun.x + normal.getY(i) * o.sun.y + normal.getZ(i) * o.sun.z);
    // Linha da neve irregular: desce nas grotas e sobe nos espigões
    const line = 0.79 + 0.1 * noise.fbm2(Math.cos(a) * 3 + 20, Math.sin(a) * 3 + 20, 3);
    const c = rock.clone().lerp(snow, smoothstep(line - 0.07, line + 0.07, t)).multiplyScalar(light);
    c.lerp(o.haze, 0.34 + 0.66 * (1 - t) ** 2.2);
    colors.push(c.r, c.g, c.b);
  }
  geo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  return geo;
}

function smoothstep(e0: number, e1: number, x: number): number {
  const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0)));
  return t * t * (3 - 2 * t);
}
