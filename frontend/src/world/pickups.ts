import * as THREE from 'three';
import { palette } from '../data/palette';
import { fromSite, type Site } from './village-layout';

/**
 * Itens no chão: pegos ao passar por cima, como no Minecraft. Cada um fica num ponto do mapa
 * (dentro de um terreno ou no mundo) e, pego, volta depois de um tempo (o pepino da horta torna a
 * crescer) ou nunca mais (a merenda do acampamento). Sem modelo próprio, o item aparece como uma
 * plaquinha de papel com o kanji dele, flutuando e girando devagar, com um brilho quente.
 */

/** Um ponto do mapa: dentro de um terreno (x para a direita de quem olha a fachada, z para a frente) ou, sem `site`, no mundo. */
export interface PickupSpot {
  site?: string;
  x: number;
  z: number;
}

export interface PickupDef {
  /** Único no mapa: é a chave do save. */
  id: string;
  item: string;
  count: number;
  at: PickupSpot;
  /** Segundos até voltar depois de pego; sem isto, não volta. */
  respawn?: number;
}

/** Um item no chão, já com o lugar no mundo. */
export interface Pickup {
  /** `mapa/id`: único entre todos os mapas. */
  key: string;
  item: string;
  count: number;
  x: number;
  y: number;
  z: number;
  respawn: number | null;
  /** Largado no jogo (pelo jogador ou pelo debug): não volta e não vai no save. */
  dropped?: boolean;
  /** Largado: só pode ser pego a partir deste instante (relógio do campo), e some neste. */
  readyAt?: number;
  expiresAt?: number;
}

export const pickupConfig = {
  /** A até isto (m, no plano) dos pés da Nagi, ela pega. */
  reach: 1,
  /** E com até isto (m) de diferença de altura. */
  reachUp: 1.6,
  /** Mochila cheia: o aviso não se repete antes disto (s). */
  fullWait: 4,
  /** Altura da plaquinha acima do chão (m) e o quanto ela sobe e desce. */
  hover: 0.7,
  bob: 0.08,
  size: 0.62,
  /** O item com modelo: o lado maior vai para isto (m), crescendo até `modelGrow` vezes; gira devagar. */
  modelSize: 0.28,
  modelGrow: 5,
  spin: 1.1,
  /** Largado: quanto tempo (s) até poder ser pego de novo, e até sumir (como no Minecraft). */
  dropDelay: 2,
  dropLife: 300,
  /** Largar da mochila põe o item a isto (m) à frente da Nagi, fora do alcance de pegar. */
  dropAhead: 1.4,
};
const cfg = pickupConfig;

/** Põe os itens de um mapa no mundo. Ponto num terreno que não existe fica de fora. */
export function placePickups(map: string, defs: readonly PickupDef[], sites: readonly Site[], groundAt: (x: number, z: number) => number): Pickup[] {
  const out: Pickup[] = [];
  for (const def of defs) {
    let at: { x: number; z: number } | null = { x: def.at.x, z: def.at.z };
    if (def.at.site) {
      const site = sites.find((s) => s.name === def.at.site);
      at = site ? fromSite(site, def.at.x, def.at.z) : null;
    }
    if (!at) continue;
    out.push({ key: `${map}/${def.id}`, item: def.item, count: def.count, x: at.x, y: groundAt(at.x, at.z), z: at.z, respawn: def.respawn ?? null });
  }
  return out;
}

/** O que aconteceu num passo: pegou (quanto) ou não coube. */
export type PickupEvent = { kind: 'taken'; pickup: Pickup; got: number } | { kind: 'full'; pickup: Pickup };

/** Pego para sempre (no save). */
const FOREVER = -1;
/** Chave do que ficou no chão de um ponto pego só em parte (no save, ao lado das outras). */
const LEFT = '#left';

/**
 * Os itens pegos, de todos os mapas: até quando (ms, relógio de verdade) cada um fica fora, ou
 * FOREVER. O tempo corre mesmo com o jogo fechado: o pepino cresce enquanto ninguém olha.
 */
export class PickupLedger {
  private readonly taken = new Map<string, number>();

  isTaken(key: string, now: number): boolean {
    const until = this.taken.get(key);
    if (until === undefined) return false;
    if (until === FOREVER || until > now) return true;
    this.taken.delete(key);
    return false;
  }

  take(p: Pickup, now: number): void {
    if (p.dropped) return;
    this.taken.set(p.key, p.respawn === null ? FOREVER : now + p.respawn * 1000);
    this.taken.delete(p.key + LEFT);
  }

  /** Algo que não é item no chão e não volta (o baú do porão, aberto): fica marcado para sempre. */
  claim(key: string): void {
    this.taken.set(key, FOREVER);
  }

  /** Ela pegou só parte (a mochila encheu): `left` continua no chão, mesmo depois de recarregar. */
  leave(p: Pickup, left: number): void {
    if (p.dropped) return;
    this.taken.set(p.key + LEFT, left);
  }

  /** Quanto ficou no chão de um ponto pego só em parte, ou null se ninguém mexeu nele. */
  leftOf(key: string): number | null {
    return this.taken.get(key + LEFT) ?? null;
  }

  serialize(): Record<string, number> {
    return Object.fromEntries(this.taken);
  }

  restore(data: Record<string, number> | null): void {
    this.taken.clear();
    for (const [k, v] of Object.entries(data ?? {})) this.taken.set(k, v);
  }

  clear(): void {
    this.taken.clear();
  }
}

/** Lê os itens pegos vindos do save; entrada estragada some. */
export function sanitizePickups(raw: unknown): Record<string, number> | null {
  if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) return null;
  const out: Record<string, number> = {};
  for (const [k, v] of Object.entries(raw as Record<string, unknown>)) {
    if (k.length > 96 || typeof v !== 'number' || !Number.isFinite(v) || (v !== FOREVER && v < 0)) continue;
    out[k] = v;
  }
  return out;
}

/**
 * Os itens no chão de um mapa: quais estão à vista e quem a Nagi pega a cada passo. `take` guarda
 * no inventário e devolve quanto sobrou (o que não coube fica no chão).
 */
export class PickupField {
  private readonly dropped: Pickup[] = [];
  private drops = 0;
  private fullUntil = -Infinity;
  private clock = 0;
  /** Quantos vêm em cada ponto (o que fica no chão depois de pegar só parte muda `count`). */
  private readonly full: Map<string, number>;

  constructor(
    readonly map: string,
    private readonly placed: readonly Pickup[],
    private readonly ledger: PickupLedger,
  ) {
    this.full = new Map(placed.map((p) => [p.key, p.count]));
    // Pegos só em parte num jogo anterior: o que sobrou
    for (const p of placed) {
      const left = ledger.leftOf(p.key);
      if (left !== null && left > 0 && left < p.count) p.count = left;
    }
  }

  /** Os itens à vista agora. */
  visible(now: number): Pickup[] {
    return [...this.placed.filter((p) => !this.ledger.isTaken(p.key, now)), ...this.dropped];
  }

  /** A cada passo, com a Nagi no jogo: pega o que estiver ao alcance dos pés. */
  update(dt: number, feet: { x: number; y: number; z: number }, now: number, take: (item: string, count: number) => number): PickupEvent[] {
    this.clock += dt;
    // Largados há tempo demais somem
    for (let i = this.dropped.length - 1; i >= 0; i--) if ((this.dropped[i].expiresAt ?? Infinity) <= this.clock) this.dropped.splice(i, 1);
    const events: PickupEvent[] = [];
    for (const p of this.visible(now)) {
      if ((p.readyAt ?? -Infinity) > this.clock) continue;
      if (Math.hypot(p.x - feet.x, p.z - feet.z) > cfg.reach || Math.abs(p.y - feet.y) > cfg.reachUp) continue;
      const left = take(p.item, p.count);
      const got = p.count - left;
      if (got === 0) {
        if (this.clock >= this.fullUntil) {
          this.fullUntil = this.clock + cfg.fullWait;
          events.push({ kind: 'full', pickup: p });
        }
        continue;
      }
      if (left > 0) {
        // Coube só parte: o resto continua no chão (e assim fica no save)
        p.count = left;
        this.ledger.leave(p, left);
      } else if (p.dropped) {
        this.dropped.splice(this.dropped.indexOf(p), 1);
      } else {
        this.ledger.take(p, now);
        // Quando voltar, volta inteiro
        p.count = this.full.get(p.key) ?? p.count;
      }
      events.push({ kind: 'taken', pickup: p, got });
    }
    return events;
  }

  /** Some com tudo o que foi largado (um jogo novo, ou o salvo, começa sem eles no chão). */
  clearDropped(): void {
    this.dropped.length = 0;
  }

  /** Tira do chão um item largado (alguém o pegou para devolver). False se ele já não está lá. */
  remove(p: Pickup): boolean {
    const i = this.dropped.indexOf(p);
    if (i < 0) return false;
    this.dropped.splice(i, 1);
    return true;
  }

  /**
   * Larga um item no chão (a Nagi, da mochila, ou o debug). Só pode ser pego depois de `delay` s, e
   * some em `pickupConfig.dropLife` s; não vai no save.
   */
  drop(item: string, count: number, at: { x: number; y: number; z: number }, delay = cfg.dropDelay): Pickup {
    // Largado em cima de outro igual: viram um só, como no Minecraft
    const near = this.dropped.find((d) => d.item === item && Math.hypot(d.x - at.x, d.z - at.z) < 0.6 && Math.abs(d.y - at.y) < 0.5);
    if (near) {
      near.count += count;
      near.readyAt = this.clock + delay;
      near.expiresAt = this.clock + cfg.dropLife;
      return near;
    }
    const p: Pickup = {
      key: `${this.map}/drop-${this.drops++}`,
      item,
      count,
      x: at.x,
      y: at.y,
      z: at.z,
      respawn: null,
      dropped: true,
      readyAt: this.clock + delay,
      expiresAt: this.clock + cfg.dropLife,
    };
    this.dropped.push(p);
    return p;
  }
}

/** Quanto tempo (s) o item pego leva voando até a mão dela. */
const FLY_TIME = 0.3;

/** O modelo de um item, centrado na origem, com o lado maior em metros; null se ele não tem. */
export type PickupModel = (item: string) => { object: THREE.Object3D; size: number } | null;

/**
 * O desenho dos itens no chão: o modelo do item girando devagar (ou, sem modelo, uma plaquinha de
 * papel com o kanji, sempre virada para a câmera), subindo e descendo, com um halo quente por trás.
 * O que some à toa (largado há tempo demais) cresce e esmaece; o que a Nagi pega (`collect`) voa
 * num arco curto até a mão dela.
 */
export class PickupView {
  readonly root = new THREE.Group();
  private readonly sprites = new Map<string, THREE.Object3D>();
  private readonly popping: { sprite: THREE.Object3D; t: number }[] = [];
  private readonly flying: { sprite: THREE.Object3D; t: number; from: THREE.Vector3 }[] = [];
  /** Os itens pegos neste passo: ao sumir do campo, voam para a mão. */
  private readonly collected = new Set<string>();
  private readonly textures = new Map<string, THREE.Texture>();
  private readonly halo: THREE.Texture;

  constructor(
    private readonly iconOf: (item: string) => string,
    private readonly modelOf: PickupModel = () => null,
  ) {
    this.root.name = 'pickups';
    this.halo = haloTexture();
  }

  /** A Nagi pegou este item: quando ele sumir do campo, vai voando para a mão dela. */
  collect(key: string): void {
    this.collected.add(key);
  }

  /** Todo quadro: acompanha o que está à vista no campo. `hand`: onde está a mão dela (no mundo). */
  update(frameDt: number, time: number, visible: readonly Pickup[], hand: THREE.Vector3 | null = null): void {
    const seen = new Set<string>();
    for (const p of visible) {
      seen.add(p.key);
      let sprite = this.sprites.get(p.key);
      if (!sprite) {
        sprite = this.make(p);
        this.sprites.set(p.key, sprite);
        this.root.add(sprite);
      }
      const phase = (p.x * 0.37 + p.z * 0.61) % (Math.PI * 2);
      sprite.position.set(p.x, p.y + cfg.hover + Math.sin(time * 2.2 + phase) * cfg.bob, p.z);
      const model = sprite.userData.model as THREE.Object3D | undefined;
      if (model) model.rotation.y = time * cfg.spin + phase;
    }
    for (const [key, sprite] of this.sprites) {
      if (seen.has(key)) continue;
      this.sprites.delete(key);
      if (this.collected.delete(key) && hand) this.flying.push({ sprite, t: 0, from: sprite.position.clone() });
      else this.popping.push({ sprite, t: 0 });
    }
    this.collected.clear();
    for (let i = this.flying.length - 1; i >= 0; i--) {
      const fly = this.flying[i];
      fly.t += frameDt;
      const k = Math.min(1, fly.t / FLY_TIME);
      const eased = k * k * (3 - 2 * k);
      // Sem a mão (mudou de mapa no meio), termina onde estava
      if (hand) fly.sprite.position.lerpVectors(fly.from, hand, eased);
      fly.sprite.position.y += Math.sin(Math.PI * k) * 0.25;
      fly.sprite.scale.setScalar(baseScale(fly.sprite) * (1 - 0.75 * eased));
      fade(fly.sprite, 1 - k * k);
      if (k >= 1) {
        fly.sprite.removeFromParent();
        this.disposeSprite(fly.sprite);
        this.flying.splice(i, 1);
      }
    }
    for (let i = this.popping.length - 1; i >= 0; i--) {
      const pop = this.popping[i];
      pop.t += frameDt;
      const k = Math.min(1, pop.t / 0.25);
      // O modelo não esmaece (o material é dividido com os outros): encolhe; a plaquinha cresce
      pop.sprite.scale.setScalar(baseScale(pop.sprite) * (pop.sprite.userData.model ? 1 - k : 1 + k * 0.8));
      pop.sprite.position.y += frameDt * 1.5;
      fade(pop.sprite, 1 - k);
      if (k >= 1) {
        pop.sprite.removeFromParent();
        this.disposeSprite(pop.sprite);
        this.popping.splice(i, 1);
      }
    }
  }

  /** Troca de mapa: tudo some sem animação. */
  clear(): void {
    for (const sprite of [...this.sprites.values(), ...this.popping.map((p) => p.sprite), ...this.flying.map((f) => f.sprite)]) {
      sprite.removeFromParent();
      this.disposeSprite(sprite);
    }
    this.sprites.clear();
    this.popping.length = 0;
    this.flying.length = 0;
    this.collected.clear();
  }

  dispose(): void {
    this.clear();
    for (const t of this.textures.values()) t.dispose();
    this.textures.clear();
    this.halo.dispose();
    this.root.removeFromParent();
  }

  private make(p: Pickup): THREE.Object3D {
    const art = this.modelOf(p.item);
    if (art) {
      // O modelo, do tamanho de um item à vista (os pequenos crescem), com o halo atrás
      const holder = new THREE.Group();
      const scale = Math.min(cfg.modelGrow, Math.max(1, cfg.modelSize / Math.max(art.size, 1e-3)));
      art.object.scale.setScalar(scale);
      holder.add(art.object);
      holder.userData = { model: art.object, base: 1 };
      const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: this.halo, color: palette.lanternLight, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.6 }));
      glow.scale.setScalar(1.2);
      glow.renderOrder = -1;
      holder.add(glow);
      return holder;
    }
    const icon = this.iconOf(p.item);
    let texture = this.textures.get(icon);
    if (!texture) {
      texture = tokenTexture(icon);
      this.textures.set(icon, texture);
    }
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false, fog: true }));
    sprite.scale.setScalar(cfg.size);
    sprite.userData = { base: cfg.size };
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: this.halo, color: palette.lanternLight, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.85 }));
    glow.scale.setScalar(2.6);
    glow.renderOrder = -1;
    sprite.add(glow);
    return sprite;
  }

  private disposeSprite(sprite: THREE.Object3D): void {
    // Só os materiais dos sprites são deste desenho; os do modelo são divididos com os outros
    for (const child of [sprite, ...sprite.children]) if ((child as THREE.Sprite).isSprite) ((child as THREE.Sprite).material as THREE.SpriteMaterial).dispose();
  }
}

/** A escala de repouso do desenho de um item (a plaquinha tem tamanho; o modelo já vem escalado). */
function baseScale(o: THREE.Object3D): number {
  return (o.userData.base as number | undefined) ?? 1;
}

/** Esmaece as partes em sprite (a plaquinha e o halo). */
function fade(o: THREE.Object3D, opacity: number): void {
  for (const child of [o, ...o.children]) if ((child as THREE.Sprite).isSprite) ((child as THREE.Sprite).material as THREE.SpriteMaterial).opacity = opacity;
}

/** A plaquinha: um círculo de papel com borda de tinta e o kanji a pincel. */
function tokenTexture(icon: string): THREE.Texture {
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const g = canvas.getContext('2d')!;
  g.beginPath();
  g.arc(size / 2, size / 2, size / 2 - 6, 0, Math.PI * 2);
  g.fillStyle = palette.shoji;
  g.fill();
  g.lineWidth = 6;
  g.strokeStyle = palette.ink;
  g.stroke();
  g.fillStyle = palette.ink;
  g.font = `${Math.round(size * 0.56)}px "Yuji Syuku", "Hiragino Mincho ProN", "Yu Mincho", serif`;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(icon, size / 2, size / 2 + 4);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

function haloTexture(): THREE.Texture {
  const size = 64;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const g = canvas.getContext('2d')!;
  const grad = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  grad.addColorStop(0, 'rgba(255,255,255,0.9)');
  grad.addColorStop(0.4, 'rgba(255,255,255,0.25)');
  grad.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, size, size);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}
