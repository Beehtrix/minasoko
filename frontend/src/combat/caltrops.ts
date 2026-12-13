import * as THREE from 'three';
import { caltropConfig as cfg } from '../data/config';
import type { NoiseEvent } from '../enemies/enemy-ai';
import { itemArt, type ItemModels } from '../inventory/item-art';
import type { Hit } from './targets';
import type { Lobber, ToolUser } from './lob';

/** Quem pode pisar nos estrepes (o Enemy serve). */
export interface CaltropWalker {
  readonly kind: { readonly id: string; readonly mover: string };
  readonly position: { readonly x: number; readonly y: number; readonly z: number };
  readonly radius: number;
  readonly alive: boolean;
  takeHit(hit: Hit): boolean;
  /** Anda a `factor` da velocidade por `seconds`. */
  slow(factor: number, seconds: number): void;
}

/** O que aconteceu com os estrepes (para o som): espalhados, ou alguém pisou. */
export interface CaltropEvent {
  readonly kind: 'scatter' | 'step';
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/** Uma mancha de estrepes no chão. */
export interface CaltropPatch {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** O rumo do arremesso no chão (unitário). */
  readonly dirX: number;
  readonly dirZ: number;
  /** Há quanto tempo está no chão (s). */
  readonly age: number;
}

interface Patch extends CaltropPatch {
  age: number;
  readonly group: THREE.Group;
  /** A altura de cada estrepe assentado (antes de afundar). */
  readonly rest: number[];
  /** Quem já pisou nesta mancha (dói uma vez só). */
  readonly stung: Set<CaltropWalker>;
}

let fallbackGeometry: THREE.TetrahedronGeometry | null = null;
let fallbackMaterial: THREE.MeshLambertMaterial | null = null;

/** Sorteio com semente (mulberry32): a mesma mancha sai igual, nos testes e no jogo. */
function seeded(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * As manchas de estrepes no chão (docs/design/mechanics.md, Itens). Cada mancha é um círculo de
 * `caltropConfig.radius` m com 9 a 12 estrepes (o modelo do item, ou tetraedros escuros sem ele),
 * espalhados um pouco mais no rumo do arremesso, deitados na altura onde a mancha pousou. Quem anda
 * a pé (`mover === 'walker'`: os soldados e os kawauso; a nure-onna e o funayūrei não pisam) e
 * encosta o corpo no círculo leva 1 de dano uma vez por mancha, fica a 35% da velocidade por 4 s e
 * solta um ruído de dor. O golpe vai como um golpe de longe (`attack: null`), com o empurrão zero
 * e o rumo do arremesso: a cabeça dele entra em alerta e procura para trás, de onde os estrepes
 * vieram (enemy-brain.ts, `onHit`). As manchas somem em `life` s, afundando na terra no fim.
 */
export class CaltropField {
  private readonly list: Patch[] = [];
  private readonly events: CaltropEvent[] = [];
  private count = 0;

  constructor(
    protected readonly scene: THREE.Scene,
    protected readonly models: ItemModels | null = null,
  ) {}

  /** As manchas no chão agora. */
  get patches(): readonly CaltropPatch[] {
    return this.list;
  }

  /** Espalha uma mancha centrada em `at`, com o rumo (dirX, dirZ) de quem jogou. */
  scatter(at: { readonly x: number; readonly y: number; readonly z: number }, dirX: number, dirZ: number): void {
    const len = Math.hypot(dirX, dirZ);
    const [dx, dz] = len > 1e-4 ? [dirX / len, dirZ / len] : [0, 1];
    const rand = seeded(++this.count * 7919 + 13);
    const group = new THREE.Group();
    group.name = 'caltrops';
    group.position.set(at.x, at.y, at.z);
    const pieces = cfg.piecesMin + Math.floor(rand() * (cfg.piecesMax - cfg.piecesMin + 1));
    // Meia altura do estrepe (o modelo vem com o centro da caixa na origem)
    const half = ((itemArt('makibishi')?.size[1] ?? 0.03) / 2) * cfg.scale;
    const tilt = THREE.MathUtils.degToRad(cfg.tilt);
    const rest: number[] = [];
    for (let i = 0; i < pieces; i++) {
      // Mais perto do meio que da beira; mais comprido no rumo do arremesso
      const r = cfg.radius * 0.85 * rand() ** 0.7;
      const a = rand() * Math.PI * 2;
      const along = Math.cos(a) * r * cfg.stretch;
      const side = Math.sin(a) * r;
      const piece = this.piece();
      piece.position.set(dx * along + dz * side, half, dz * along - dx * side);
      piece.rotation.set((rand() * 2 - 1) * tilt, rand() * Math.PI * 2, (rand() * 2 - 1) * tilt);
      piece.scale.setScalar(cfg.scale);
      group.add(piece);
      rest.push(half);
    }
    this.scene.add(group);
    this.list.push({ x: at.x, y: at.y, z: at.z, dirX: dx, dirZ: dz, age: 0, group, rest, stung: new Set() });
    this.events.push({ kind: 'scatter', x: at.x, y: at.y, z: at.z });
  }

  /** Passo fixo: quem pisou; devolve os ruídos (a dor de quem pisou). As manchas envelhecem e somem. */
  fixedUpdate(dt: number, walkers: readonly CaltropWalker[]): NoiseEvent[] {
    const noises: NoiseEvent[] = [];
    for (let i = this.list.length - 1; i >= 0; i--) {
      const p = this.list[i];
      p.age += dt;
      if (p.age >= cfg.life) {
        p.group.removeFromParent();
        this.list.splice(i, 1);
        continue;
      }
      this.sink(p);
      for (const w of walkers) {
        if (w.kind.mover !== 'walker' || !w.alive || p.stung.has(w)) continue;
        const { x, y, z } = w.position;
        if (Math.abs(y - p.y) > cfg.reachY || Math.hypot(x - p.x, z - p.z) > cfg.radius + w.radius) continue;
        p.stung.add(w);
        w.takeHit({ damage: cfg.damage, dirX: p.dirX, dirZ: p.dirZ, knockback: 0, lift: 0, finisher: false, x, y: y + 0.05, z, attack: null });
        w.slow(cfg.slowFactor, cfg.slowSeconds);
        noises.push({ x, y, z, radius: cfg.painRadius, strength: cfg.painStrength, source: 'caltrops' });
        this.events.push({ kind: 'step', x, y, z });
      }
    }
    return noises;
  }

  takeEvents(): CaltropEvent[] {
    return this.events.splice(0);
  }

  /** Some com todas as manchas (troca de mapa). */
  clear(): void {
    for (const p of this.list) p.group.removeFromParent();
    this.list.length = 0;
    this.events.length = 0;
  }

  /** Nos últimos `sink` segundos, os estrepes afundam na terra até sumir. */
  private sink(p: Patch): void {
    const k = THREE.MathUtils.clamp((p.age - (cfg.life - cfg.sink)) / cfg.sink, 0, 1);
    if (k <= 0) return;
    p.group.children.forEach((c, i) => (c.position.y = p.rest[i] * (1 - 2.2 * k)));
  }

  /** Um estrepe: o modelo do item, ou um tetraedro de ferro escuro (sem os modelos). */
  private piece(): THREE.Object3D {
    const model = this.models?.instance('makibishi', 'center');
    if (model) return model;
    fallbackGeometry ??= new THREE.TetrahedronGeometry(0.018);
    fallbackMaterial ??= new THREE.MeshLambertMaterial({ color: '#3b3732' });
    const mesh = new THREE.Mesh(fallbackGeometry, fallbackMaterial);
    mesh.name = 'makibishi';
    return mesh;
  }
}

export interface MakibishiDeps {
  /** O arremesso em arco, comum às ferramentas (combat/lob.ts). */
  lob: Lobber;
  field: CaltropField;
}

/**
 * Joga os estrepes (o gesto de espalhar, por baixo): voam no arco comum (combat/lob.ts) a `ahead` m
 * à frente dela (com trava, ela já está virada para o alvo: caem no caminho dele, não em cima), e
 * viram uma mancha onde pousam. Não
 * fazem barulho para os inimigos: o som de espalhar é só para ela (`CaltropField.takeEvents`).
 */
export class MakibishiThrower implements ToolUser {
  constructor(protected readonly deps: MakibishiDeps) {}

  can(): boolean {
    return this.deps.lob.canThrow();
  }

  use(): boolean {
    const { lob, field } = this.deps;
    return lob.throw({
      item: 'makibishi',
      range: cfg.range,
      ahead: cfg.ahead,
      // Sempre à frente dela (o main a vira para o alvo travado): no caminho dele, não em cima
      aheadOnly: true,
      spin: 200,
      onLand: (l) => {
        // Bateu numa parede: escorrega para o chão ao pé dela (um palmo para trás)
        const wall = !!l.normal && l.normal.y < 0.6;
        if (!wall) return field.scatter(l.at, l.dirX, l.dirZ);
        const x = l.at.x + l.normal!.x * 0.15;
        const z = l.at.z + l.normal!.z * 0.15;
        const y = lob.groundBelow(x, l.at.y, z);
        if (y !== null) field.scatter({ x, y, z }, l.dirX, l.dirZ);
      },
    });
  }

  fixedUpdate(_dt: number): NoiseEvent[] {
    return [];
  }

  render(_frameDt: number): void {}

  clear(): void {}
}
