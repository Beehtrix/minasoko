import type { CombatTarget, Hit } from '../combat/targets';
import * as THREE from 'three';
import { palette } from '../data/palette';
import { flameMaterial } from '../render/flame-material';
import { fromSite, type Site, type SitePiece } from './village-layout';

/** As lanternas que têm fogo: as de pedra (tōrō) e as de papel (chōchin, penduradas num poste). */
export type LanternKind = 'stone' | 'paper';

/**
 * Qual peça de construção é uma lanterna, e onde fica a chama dentro dela: `flameAt` m acima da base
 * e `out` m para o lado (+x da peça), se ela pende de um braço.
 */
const LANTERN_PIECES: Record<string, { kind: LanternKind; flameAt: number; out?: number }> = {
  // Caixa de fogo de 1,22 a 1,58 m (tools/blender/build-stone-lantern.py)
  'stone-lantern': { kind: 'stone', flameAt: 1.3 },
  // No meio do barril de papel, pendurado na ponta do braço (tools/blender/build-paper-lantern.py)
  'paper-lantern': { kind: 'paper', flameAt: 1.62, out: 0.55 },
};

/**
 * O nó do barril de papel dentro da peça `paper-lantern` (build-paper-lantern.py, `b.node('barrel')`):
 * quando a corda é cortada, ele some do poste e uma cópia dele cai.
 */
export const LANTERN_BARREL = 'paper-lantern_barrel';

export const lanternConfig = {
  /** Até onde (m) a luz de uma lanterna acesa alcança no chão: o Mogu evita, e os guardas vão ver. */
  lightRadius: 2.5,
  /** A Nagi reacende uma lanterna apagada a até isto (m). */
  kindleReach: 1.9,
  /** Quanto tempo (s) a chama leva para sumir ou voltar. */
  fade: 0.35,
  /**
   * O alvo da corda da lanterna de papel (golpe ou kunai): uma cápsula em pé do fundo do barril
   * (`cutBelow` m abaixo da chama) até o gancho (`cutAbove` m acima), com `cutRadius` m.
   */
  cutBelow: 0.17,
  cutAbove: 0.56,
  cutRadius: 0.25,
  /** A gravidade (m/s²) da lanterna que cai. */
  fallGravity: 9.81,
};

export interface Lantern {
  readonly kind: LanternKind;
  /** Para onde a lanterna está virada (rad): as janelinhas da de pedra giram junto. */
  readonly yaw: number;
  /** Onde fica a chama (no mundo). */
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** A base da lanterna, no chão. */
  readonly ground: number;
  lit: boolean;
  /** A corda foi cortada (golpe ou kunai): a lanterna caiu e não acende mais. Só as de papel. */
  cut?: boolean;
  /** A peça do terreno de onde ela veio: o mundo acha por ela o poste posto (e o barril dele). */
  readonly piece?: SitePiece;
}

/** A lanterna pende de uma corda (a de papel, na ponta do braço)? A de pedra (tōrō) não. */
export function hangsByRope(l: Lantern): boolean {
  return l.kind === 'paper';
}

/** Um círculo de luz no chão, para quem anda evitando a luz. */
export interface LightCircle {
  x: number;
  z: number;
  radius: number;
}

/** As lanternas de um mapa, achadas nas peças dos terrenos; todas começam acesas. */
export function siteLanterns(sites: readonly Site[], siteHeight: (site: Site) => number): Lantern[] {
  const out: Lantern[] = [];
  for (const site of sites) {
    for (const p of site.pieces) {
      const kind = LANTERN_PIECES[p.model];
      if (!kind || p.ground) continue;
      const arm = kind.out ?? 0;
      const turn = p.dyaw ?? 0;
      const at = fromSite(site, (p.dx ?? 0) + arm * Math.cos(turn), (p.dz ?? 0) - arm * Math.sin(turn));
      const ground = siteHeight(site);
      out.push({ kind: kind.kind, yaw: site.yaw + turn, x: at.x, y: ground + kind.flameAt, z: at.z, ground, lit: true, piece: p });
    }
  }
  return out;
}

const FLAME_W = 0.13;
const FLAME_H = 0.22;
/**
 * As seis janelinhas de papel da lanterna de pedra (build-stone-lantern.py): o papel fica 0,185 m
 * do centro (a caixa tem apótema 0,215 e o vão recua 0,03), com 0,15 x 0,24 m, centradas a 1,40 m
 * do chão; uma face olha para +z do terreno, e as outras a cada 60°.
 */
const STONE_WINDOWS = { count: 6, apothem: 0.187, width: 0.15, height: 0.24, center: 1.4 };

/**
 * O fogo das lanternas de um mapa: a chama (três placas cruzadas com o shader da fogueira, pequenas)
 * e um halo quente em volta da caixa de fogo, como a luz que vaza pelo papel das janelinhas. Sem luz
 * de verdade (seriam muitas): o brilho é pintado. Apagar e acender esmaece em `lanternConfig.fade` s.
 */
export class LanternFlames {
  readonly object = new THREE.Group();
  private readonly time = { value: 0 };
  private readonly flames: THREE.Group[] = [];
  private readonly glows: THREE.Sprite[] = [];
  /** O papel aceso das janelinhas, um grupo por lanterna (vazio nas que não têm janela). */
  private readonly windows: THREE.Group[] = [];
  private readonly level: number[] = [];
  /**
   * A queda de cada lanterna de corda cortada: quanto já desceu (m), a velocidade, o barril que cai
   * (girando em volta do próprio centro, que estava a `top` m de altura) e se ele é a cópia do barril
   * de verdade (que divide a malha e o material com o poste: não se libera aqui).
   */
  private readonly falls: ({ drop: number; speed: number; prop: THREE.Object3D; top: number; real: boolean } | null)[] = [];

  /**
   * `postOf`: a peça posta no mundo de cada lanterna (o poste com o nó `LANTERN_BARREL`). Sem ela
   * (ou num modelo antigo, sem o nó), cai um barril simples no lugar.
   */
  constructor(
    readonly lanterns: readonly Lantern[],
    private readonly postOf: (lantern: Lantern) => THREE.Object3D | undefined = () => undefined,
  ) {
    this.object.name = 'lantern-flames';
    const material = flameMaterial(this.time);
    const plane = new THREE.PlaneGeometry(FLAME_W, FLAME_H);
    plane.translate(0, FLAME_H / 2, 0);
    const halo = haloTexture();
    const paneGeometry = new THREE.PlaneGeometry(STONE_WINDOWS.width, STONE_WINDOWS.height);
    const paneMaterial = new THREE.MeshBasicMaterial({ color: '#ffd68a', transparent: true, opacity: 1, fog: true });
    lanterns.forEach((l, i) => {
      const flame = new THREE.Group();
      flame.position.set(l.x, l.y, l.z);
      // Cada lanterna gira as placas de um jeito: o shader tira daí o pedaço de ruído (não tremem juntas)
      flame.rotation.y = i * 1.7;
      for (let k = 0; k < 3; k++) {
        const quad = new THREE.Mesh(plane, material);
        quad.rotation.y = (k * Math.PI) / 3;
        quad.renderOrder = 5;
        flame.add(quad);
      }
      const glow = new THREE.Sprite(
        new THREE.SpriteMaterial({ map: halo, color: palette.lanternLight, transparent: true, opacity: 0.6, depthWrite: false, blending: THREE.AdditiveBlending }),
      );
      glow.position.set(l.x, l.y + 0.1, l.z);
      glow.scale.setScalar(1.1);
      glow.renderOrder = 4;
      // Papel aceso: uma placa clara rente a cada janelinha da lanterna de pedra
      const panes = new THREE.Group();
      if (l.kind === 'stone') {
        panes.position.set(l.x, l.ground + STONE_WINDOWS.center, l.z);
        panes.rotation.y = l.yaw;
        for (let k = 0; k < STONE_WINDOWS.count; k++) {
          const a = ((k + 1) * Math.PI * 2) / STONE_WINDOWS.count;
          const pane = new THREE.Mesh(paneGeometry, paneMaterial);
          pane.position.set(Math.sin(a) * STONE_WINDOWS.apothem, 0, Math.cos(a) * STONE_WINDOWS.apothem);
          pane.rotation.y = a;
          panes.add(pane);
        }
      }
      this.object.add(flame, glow, panes);
      this.flames.push(flame);
      this.glows.push(glow);
      this.windows.push(panes);
      this.level.push(l.lit ? 1 : 0);
      this.falls.push(null);
    });
  }

  /** Todo frame: a chama dança, e as que mudaram de estado esmaecem até o novo. */
  update(frameDt: number, time: number): void {
    this.time.value = time;
    this.lanterns.forEach((l, i) => {
      if (l.cut) this.fall(i, frameDt);
      const target = l.lit && !l.cut ? 1 : 0;
      const step = frameDt / lanternConfig.fade;
      this.level[i] = target > this.level[i] ? Math.min(target, this.level[i] + step) : Math.max(target, this.level[i] - step);
      const v = this.level[i];
      this.flames[i].visible = v > 0.01;
      this.flames[i].scale.setScalar(0.2 + 0.8 * v);
      this.glows[i].visible = v > 0.01;
      this.windows[i].visible = v > 0.5;
      this.glows[i].material.opacity = 0.6 * v * (0.85 + 0.15 * Math.sin(time * 7.3 + i));
    });
  }

  /**
   * A lanterna de corda cortada cai até o chão e tomba de lado, e a chama desce junto enquanto
   * apaga. Quem cai é o barril de verdade: o nó `LANTERN_BARREL` some do poste (de perto e de longe)
   * e uma cópia dele, no mesmo lugar, despenca. Sem o poste, um barril simples do mesmo tamanho.
   */
  private fall(i: number, dt: number): void {
    const l = this.lanterns[i];
    const f = (this.falls[i] ??= this.release(l));
    // Deitado, o centro do barril fica a um raio do chão
    const floor = Math.max(0, f.top - (l.ground + BARREL_R));
    if (f.drop < floor) {
      f.speed += lanternConfig.fallGravity * dt;
      f.drop = Math.min(floor, f.drop + f.speed * dt);
    } else {
      // No chão: tomba de lado
      f.prop.rotation.z = Math.min(Math.PI / 2, f.prop.rotation.z + dt * 6);
    }
    f.prop.position.y = f.top - f.drop;
    this.flames[i].position.y = l.y - f.drop;
    this.glows[i].position.y = l.y + 0.1 - f.drop;
  }

  /** Solta o barril da lanterna `l` do poste: esconde o de verdade e põe a cópia que vai cair. */
  private release(l: Lantern): { drop: number; speed: number; prop: THREE.Object3D; top: number; real: boolean } {
    // O barril que cai gira em volta do próprio centro, virado como a lanterna (tomba para o lado do braço)
    const prop = new THREE.Group();
    prop.name = 'lantern-falling';
    prop.rotation.y = l.yaw;
    const barrels = this.postOf(l)?.getObjectsByProperty('name', LANTERN_BARREL) ?? [];
    if (barrels.length > 0) {
      const real = barrels[0];
      real.updateWorldMatrix(true, true);
      new THREE.Box3().setFromObject(real).getCenter(prop.position);
      prop.updateMatrix();
      // A cópia fica onde o barril estava: a sua matriz no grupo é a do barril no mundo, vista do grupo
      const copy = real.clone();
      copy.visible = true;
      new THREE.Matrix4().copy(prop.matrix).invert().multiply(real.matrixWorld).decompose(copy.position, copy.quaternion, copy.scale);
      prop.add(copy);
      // O poste fica só com o gancho e o cordão (o barril aparece duas vezes, de perto e de longe)
      for (const b of barrels) b.visible = false;
      this.object.add(prop);
      return { drop: 0, speed: 0, prop, top: prop.position.y, real: true };
    }
    prop.position.set(l.x, l.y + FALL_CENTER, l.z);
    prop.add(new THREE.Mesh(fallingBarrel(), new THREE.MeshLambertMaterial({ color: '#a3322b' })));
    this.object.add(prop);
    return { drop: 0, speed: 0, prop, top: prop.position.y, real: false };
  }

  dispose(): void {
    // A cópia do barril de verdade divide a malha e o material com o poste: quem libera é o mundo
    for (const f of this.falls) if (f?.real) f.prop.removeFromParent();
    this.object.removeFromParent();
    this.glows[0]?.material.map?.dispose();
    this.object.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (mesh.isMesh) mesh.geometry.dispose();
      if (mesh.isMesh || (o as THREE.Sprite).isSprite) (mesh.material as THREE.Material).dispose();
    });
  }
}

/** O barril de papel da lanterna que cai (build-paper-lantern.py: de 1,45 a 1,95 m, raio 0,112 a 0,21). */
const BARREL_R = 0.21;
/** O centro do barril, acima da chama (a chama fica a 1,62 m; o barril vai de 1,45 a 1,95). */
const FALL_CENTER = 0.08;
let barrel: THREE.LatheGeometry | null = null;
function fallingBarrel(): THREE.LatheGeometry {
  if (barrel) return barrel;
  const points: THREE.Vector2[] = [];
  const rows = 8;
  for (let k = 0; k <= rows; k++) {
    const t = k / rows;
    points.push(new THREE.Vector2(0.112 + (BARREL_R - 0.112) * Math.sin(Math.PI * t) ** 0.6, -0.25 + 0.5 * t));
  }
  barrel = new THREE.LatheGeometry(points, 10);
  return barrel;
}

/** Mancha redonda que esmaece do centro para a borda (o halo), pintada uma vez num canvas. */
function haloTexture(): THREE.Texture {
  if (typeof document === 'undefined') return new THREE.Texture();
  const size = 64;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const g = canvas.getContext('2d');
  if (!g) return new THREE.Texture();
  const grad = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  grad.addColorStop(0, 'rgba(255,255,255,1)');
  grad.addColorStop(0.35, 'rgba(255,255,255,0.45)');
  grad.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, size, size);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

/** A lanterna de `list` mais perto de (x, z) que satisfaz `test`, a até `reach` metros. */
export function nearestLantern(list: readonly Lantern[], x: number, z: number, reach: number, test: (l: Lantern) => boolean = () => true): Lantern | null {
  let best: Lantern | null = null;
  let bestD = reach;
  for (const l of list) {
    if (!test(l)) continue;
    const d = Math.hypot(l.x - x, l.z - z);
    if (d <= bestD) [best, bestD] = [l, d];
  }
  return best;
}

/** Os círculos de luz das lanternas acesas. */
export function lightCircles(list: readonly Lantern[]): LightCircle[] {
  return list.filter((l) => l.lit && !l.cut).map((l) => ({ x: l.x, z: l.z, radius: lanternConfig.lightRadius }));
}

/**
 * As lanternas como alvos dos golpes e da kunai (sem trava de mira): o golpe corta a corda e a
 * lanterna cai e apaga (`onCut`, que apaga e chia; `LanternFlames` mostra a queda). Só as que pendem
 * de corda (as de papel) e só acesas e ainda penduradas; a de pedra não entra.
 */
export function lanternTargets(lanterns: readonly Lantern[], onCut: (lantern: Lantern) => void): CombatTarget[] {
  return lanterns.filter(hangsByRope).map((lantern) => {
    const position = { x: lantern.x, y: lantern.y - lanternConfig.cutBelow, z: lantern.z };
    const target: CombatTarget = {
      position,
      radius: lanternConfig.cutRadius,
      height: lanternConfig.cutBelow + lanternConfig.cutAbove,
      lockable: false,
      get alive() {
        return lantern.lit && !lantern.cut;
      },
      takeHit(_hit: Hit): boolean {
        if (!target.alive) return false;
        lantern.cut = true;
        onCut(lantern);
        lantern.lit = false;
        return true;
      },
    };
    return target;
  });
}
