import * as THREE from 'three';
import { palette } from '../data/palette';
import type { PlayerSoundEvent } from '../player/player-sound-events';

/** Os números dos toques de impacto (o painel de debug mexe aqui). */
export const footFxConfig = {
  /** Poeira de terra clara e gotas de água (cores da paleta, um pouco lavadas). */
  dust: '#b3a48a',
  drop: palette.foam,
  /** Fiapos de palha dos bonecos de treino. */
  straw: '#d1b878',
  /** Partículas no máximo, ao mesmo tempo (o pool não cresce). */
  particles: 320,
  /** Anéis d'água ao mesmo tempo. */
  rings: 10,
  /** Ondinhas no raso: de quanto em quanto (s) parada e andando, e o tamanho final (m). */
  rippleStill: 0.55,
  rippleMoving: 0.28,
  rippleSize: 1.3,
  /** Rastro da derrapagem e do rolamento: partículas por segundo. */
  trailRate: 34,
  /** Água acima disto (m) já respinga e faz ondinha. */
  wet: 0.08,
};
const cfg = footFxConfig;

/** Onde e como está a Nagi no passo em que o evento saiu. */
export interface FootContext {
  feet: { x: number; y: number; z: number };
  /** Para onde ela está virada (yaw). */
  facing: number;
  /** Velocidade no plano (m/s, com direção). */
  vx: number;
  vz: number;
  /** Água acima dos pés (m). */
  water: number;
}

interface Particle {
  life: number;
  max: number;
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
  gravity: number;
  drag: number;
  size0: number;
  size1: number;
  alpha: number;
  /** O chão: a gota para nele (e some). */
  floor: number;
}

interface Ring {
  mesh: THREE.Mesh;
  life: number;
  max: number;
  size: number;
}

const VERTEX = /* glsl */ `
  attribute float aSize;
  attribute float aAlpha;
  attribute vec3 aColor;
  uniform float uScale;
  varying float vAlpha;
  varying vec3 vColor;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    gl_Position = projectionMatrix * mv;
    gl_PointSize = aSize * uScale / max(0.1, -mv.z);
    vAlpha = aAlpha;
    vColor = aColor;
  }
`;
const FRAGMENT = /* glsl */ `
  varying float vAlpha;
  varying vec3 vColor;
  void main() {
    float d = length(gl_PointCoord - 0.5) * 2.0;
    if (d > 1.0 || vAlpha <= 0.0) discard;
    gl_FragColor = vec4(vColor, vAlpha * (1.0 - d * d));
  }
`;

/**
 * Os toques de impacto nos pés da Nagi: poeira no pouso, no rolamento e na derrapagem, respingos
 * nos passos e pousos na água e ondinhas em volta das pernas no raso. Um só `THREE.Points` para as
 * partículas (tamanho e transparência por partícula) e uns poucos anéis planos para as ondinhas;
 * tudo de um pool fixo, sem alocar a cada quadro.
 */
export class FootFx {
  readonly root = new THREE.Group();
  /** Multiplica quantas partículas saem (a qualidade gráfica baixa solta menos). */
  amount = 1;
  private readonly pool: Particle[] = [];
  private readonly rings: Ring[] = [];
  private readonly points: THREE.Points;
  private readonly position: THREE.BufferAttribute;
  private readonly size: THREE.BufferAttribute;
  private readonly alpha: THREE.BufferAttribute;
  private readonly color: THREE.BufferAttribute;
  private readonly material: THREE.ShaderMaterial;
  private readonly dust = new THREE.Color(cfg.dust);
  private readonly drop = new THREE.Color(cfg.drop);
  private readonly straw = new THREE.Color(cfg.straw);
  private next = 0;
  private trailDebt = 0;
  private rippleClock = 0;
  private seed = 1;

  constructor() {
    this.root.name = 'foot-fx';
    const n = cfg.particles;
    const geometry = new THREE.BufferGeometry();
    this.position = new THREE.BufferAttribute(new Float32Array(n * 3), 3);
    this.size = new THREE.BufferAttribute(new Float32Array(n), 1);
    this.alpha = new THREE.BufferAttribute(new Float32Array(n), 1);
    this.color = new THREE.BufferAttribute(new Float32Array(n * 3), 3);
    for (const a of [this.position, this.size, this.alpha, this.color]) a.setUsage(THREE.DynamicDrawUsage);
    geometry.setAttribute('position', this.position);
    geometry.setAttribute('aSize', this.size);
    geometry.setAttribute('aAlpha', this.alpha);
    geometry.setAttribute('aColor', this.color);
    this.material = new THREE.ShaderMaterial({
      uniforms: { uScale: { value: 400 } },
      vertexShader: VERTEX,
      fragmentShader: FRAGMENT,
      transparent: true,
      depthWrite: false,
    });
    this.points = new THREE.Points(geometry, this.material);
    this.points.frustumCulled = false;
    this.points.renderOrder = 5;
    this.root.add(this.points);
    for (let i = 0; i < n; i++) {
      this.pool.push({ life: 0, max: 0, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, gravity: 0, drag: 0, size0: 0, size1: 0, alpha: 0, floor: -Infinity });
    }
    const ringTexture = makeRingTexture();
    const ringGeometry = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
    for (let i = 0; i < cfg.rings; i++) {
      const mesh = new THREE.Mesh(
        ringGeometry,
        new THREE.MeshBasicMaterial({ map: ringTexture, color: cfg.drop, transparent: true, depthWrite: false, opacity: 0 }),
      );
      mesh.visible = false;
      mesh.renderOrder = 4;
      this.root.add(mesh);
      this.rings.push({ mesh, life: 0, max: 0, size: 0 });
    }
  }

  /** Partículas vivas agora (para testes e para o painel). */
  get alive(): number {
    return this.pool.filter((p) => p.life > 0).length;
  }

  /** Anéis vivos agora. */
  get ringsAlive(): number {
    return this.rings.filter((r) => r.life > 0).length;
  }

  /** O evento de som de um passo da Nagi (player/player-sound-events.ts) vira o efeito dele. */
  play(event: PlayerSoundEvent, at: FootContext): void {
    const wet = at.water > cfg.wet;
    const surface = at.feet.y + at.water;
    // O pé do passo: um pouco para o lado (0 esquerdo, 1 direito)
    const side = event.variant === 0 ? 1 : -1;
    const fx = at.feet.x + Math.cos(at.facing) * 0.1 * side;
    const fz = at.feet.z - Math.sin(at.facing) * 0.1 * side;
    switch (event.name) {
      case 'land':
        if (wet) {
          this.splash(at.feet.x, surface, at.feet.z, 0.6 + event.strength);
          this.ring(at.feet.x, surface, at.feet.z, cfg.rippleSize * (1 + event.strength));
        } else this.puff(at.feet.x, at.feet.y, at.feet.z, event.strength);
        return;
      case 'stepWater':
        this.splash(fx, surface, fz, event.strength * 0.6);
        if (at.water < 0.5) this.ring(fx, surface, fz, cfg.rippleSize * 0.6);
        return;
      case 'splash':
        this.splash(at.feet.x, surface, at.feet.z, event.strength);
        this.ring(at.feet.x, surface, at.feet.z, cfg.rippleSize);
        return;
      case 'step':
        // Só correndo forte o passo levanta poeira
        if (event.strength > 0.8) this.kick(fx, at.feet.y, fz, at.vx, at.vz, 2);
        return;
      case 'roll':
        this.kick(at.feet.x, at.feet.y, at.feet.z, at.vx, at.vz, 6);
        return;
      default:
        return;
    }
  }

  /**
   * A cada passo da física: o rastro de poeira (ou de água) enquanto ela derrapa ou rola
   * (`trail` de 0 a 1), e as ondinhas em volta das pernas no raso.
   */
  step(dt: number, at: FootContext, trail: number): void {
    const wet = at.water > cfg.wet;
    const surface = at.feet.y + at.water;
    if (trail > 0.5) {
      this.trailDebt += dt * cfg.trailRate * this.amount;
      while (this.trailDebt >= 1) {
        this.trailDebt -= 1;
        if (wet) this.splash(at.feet.x, surface, at.feet.z, 0.15);
        else this.kick(at.feet.x, at.feet.y, at.feet.z, at.vx, at.vz, 1, true);
      }
    } else this.trailDebt = 0;
    // Ondinhas: só com a água entre o tornozelo e o peito (mais funda, ela não está andando)
    if (wet && at.water < 1.2) {
      const moving = Math.hypot(at.vx, at.vz) > 0.3;
      this.rippleClock += dt;
      if (this.rippleClock >= (moving ? cfg.rippleMoving : cfg.rippleStill)) {
        this.rippleClock = 0;
        this.ring(at.feet.x, surface, at.feet.z, cfg.rippleSize * (moving ? 0.9 : 0.7));
      }
    } else this.rippleClock = 0;
  }

  /** Um respingo solto (o Mogu se sacudindo, pingando, caindo na água): gotas a partir de (x, y, z). */
  splashAt(x: number, y: number, z: number, strength: number, ring = false): void {
    this.splash(x, y, z, strength);
    if (ring) this.ring(x, y, z, cfg.rippleSize * (0.6 + strength));
  }

  /**
   * Palha voando de um boneco de treino: fiapos que saem de (x, y, z) para o lado `dir` (unitário,
   * no plano), sobem um pouco e caem devagar. `strength` de 0 a 1; `burst`, o corpo se soltando.
   */
  strawAt(x: number, y: number, z: number, dirX: number, dirZ: number, strength: number, burst = false): void {
    const count = Math.round((burst ? 26 : 5 + strength * 9) * this.amount);
    for (let i = 0; i < count; i++) {
      const a = this.random() * Math.PI * 2;
      const spread = burst ? 1.6 : 0.9;
      const out = (burst ? 0.6 : 1.2 + strength * 1.6) * (0.5 + this.random() * 0.7);
      this.emit(this.straw, x + (this.random() - 0.5) * 0.2, y + (this.random() - 0.5) * (burst ? 0.6 : 0.25), z + (this.random() - 0.5) * 0.2, dirX * out + Math.sin(a) * spread * 0.5, 0.6 + this.random() * 1.4, dirZ * out + Math.cos(a) * spread * 0.5, {
        life: 0.7 + this.random() * 0.6,
        gravity: 3.2,
        drag: 2.2,
        size0: 0.07,
        size1: 0.045,
        alpha: 0.95,
      });
    }
  }

  /** Uma nuvem de poeira solta (um golpe num corpo, alguém caindo no chão): `strength` de 0 a 1. */
  dustAt(x: number, y: number, z: number, strength: number): void {
    this.puff(x, y, z, strength);
  }

  /** A cada quadro: move, apaga e manda para a placa de vídeo. `viewHeight`: altura da tela em pixels. */
  update(frameDt: number, camera: THREE.PerspectiveCamera, viewHeight: number): void {
    this.material.uniforms.uScale.value = viewHeight / (2 * Math.tan((camera.fov * Math.PI) / 360));
    const pos = this.position.array as Float32Array;
    const size = this.size.array as Float32Array;
    const alpha = this.alpha.array as Float32Array;
    for (let i = 0; i < this.pool.length; i++) {
      const p = this.pool[i];
      if (p.life <= 0) {
        alpha[i] = 0;
        continue;
      }
      p.life -= frameDt;
      const k = 1 - Math.max(0, p.life) / p.max;
      const slow = Math.exp(-p.drag * frameDt);
      p.vx *= slow;
      p.vz *= slow;
      p.vy = p.vy * slow - p.gravity * frameDt;
      p.x += p.vx * frameDt;
      p.y += p.vy * frameDt;
      p.z += p.vz * frameDt;
      // Gota que volta à água some nela
      if (p.y < p.floor) p.life = 0;
      pos[i * 3] = p.x;
      pos[i * 3 + 1] = p.y;
      pos[i * 3 + 2] = p.z;
      size[i] = p.size0 + (p.size1 - p.size0) * k;
      alpha[i] = p.life > 0 ? p.alpha * (1 - k) * Math.min(1, k * 8 + 0.3) : 0;
    }
    this.position.needsUpdate = true;
    this.size.needsUpdate = true;
    this.alpha.needsUpdate = true;
    this.color.needsUpdate = true;
    for (const r of this.rings) {
      if (r.life <= 0) continue;
      r.life -= frameDt;
      const k = 1 - Math.max(0, r.life) / r.max;
      const eased = 1 - (1 - k) * (1 - k);
      r.mesh.scale.setScalar(0.15 + r.size * eased);
      (r.mesh.material as THREE.MeshBasicMaterial).opacity = 0.55 * (1 - k);
      r.mesh.visible = r.life > 0;
    }
  }

  /** Troca de mapa ou volta ao título: tudo some. */
  clear(): void {
    for (const p of this.pool) p.life = 0;
    for (const r of this.rings) {
      r.life = 0;
      r.mesh.visible = false;
    }
    (this.alpha.array as Float32Array).fill(0);
    this.alpha.needsUpdate = true;
  }

  dispose(): void {
    this.points.geometry.dispose();
    this.material.dispose();
    const first = this.rings[0]?.mesh;
    if (first) {
      first.geometry.dispose();
      (first.material as THREE.MeshBasicMaterial).map?.dispose();
    }
    for (const r of this.rings) (r.mesh.material as THREE.Material).dispose();
    this.root.removeFromParent();
  }

  // ---------- os efeitos ----------

  /** Anel de poeira em volta dos pés (pouso): mais forte, mais largo e mais grãos. */
  private puff(x: number, y: number, z: number, strength: number): void {
    const count = Math.round((6 + strength * 16) * this.amount);
    for (let i = 0; i < count; i++) {
      const a = (i / count) * Math.PI * 2 + this.random() * 0.5;
      const speed = 0.8 + strength * 2.2 * (0.6 + this.random() * 0.4);
      this.emit(this.dust, x + Math.sin(a) * 0.15, y + 0.05, z + Math.cos(a) * 0.15, Math.sin(a) * speed, 0.3 + this.random() * 0.5, Math.cos(a) * speed, {
        life: 0.55 + this.random() * 0.35,
        gravity: -0.3,
        drag: 3.5,
        size0: 0.18,
        size1: 0.5 + strength * 0.3,
        alpha: 0.42,
      });
    }
  }

  /** Poeira chutada para trás e para os lados (correndo, rolando, derrapando). */
  private kick(x: number, y: number, z: number, vx: number, vz: number, count: number, trail = false): void {
    const n = Math.max(1, Math.round(count * (trail ? 1 : this.amount)));
    for (let i = 0; i < n; i++) {
      const a = this.random() * Math.PI * 2;
      const side = 0.5 + this.random() * 0.6;
      this.emit(this.dust, x + (this.random() - 0.5) * 0.25, y + 0.04, z + (this.random() - 0.5) * 0.25, -vx * 0.15 + Math.sin(a) * side, 0.35 + this.random() * 0.4, -vz * 0.15 + Math.cos(a) * side, {
        life: 0.45 + this.random() * 0.3,
        gravity: -0.2,
        drag: 3,
        size0: 0.14,
        size1: 0.42,
        alpha: 0.38,
      });
    }
  }

  /** Gotas que sobem e voltam à água. */
  private splash(x: number, surface: number, z: number, strength: number): void {
    const count = Math.round((4 + strength * 14) * this.amount);
    for (let i = 0; i < count; i++) {
      const a = this.random() * Math.PI * 2;
      const out = 0.4 + this.random() * (0.6 + strength);
      this.emit(this.drop, x + Math.sin(a) * 0.1, surface + 0.02, z + Math.cos(a) * 0.1, Math.sin(a) * out, 1.4 + this.random() * (1.2 + strength * 2), Math.cos(a) * out, {
        life: 0.7,
        gravity: 9.8,
        drag: 0.6,
        size0: 0.07,
        size1: 0.05,
        alpha: 0.85,
        floor: surface - 0.02,
      });
    }
  }

  /** Um anel que abre na superfície da água. */
  private ring(x: number, surface: number, z: number, size: number): void {
    let r = this.rings.find((it) => it.life <= 0);
    if (!r) r = this.rings.reduce((a, b) => (a.life < b.life ? a : b));
    r.life = r.max = 1.1;
    r.size = size;
    r.mesh.position.set(x, surface + 0.015, z);
    r.mesh.scale.setScalar(0.15);
    r.mesh.visible = true;
  }

  private emit(
    color: THREE.Color,
    x: number,
    y: number,
    z: number,
    vx: number,
    vy: number,
    vz: number,
    o: { life: number; gravity: number; drag: number; size0: number; size1: number; alpha: number; floor?: number },
  ): void {
    const i = this.next;
    this.next = (this.next + 1) % this.pool.length;
    Object.assign(this.pool[i], { x, y, z, vx, vy, vz, life: o.life, max: o.life, gravity: o.gravity, drag: o.drag, size0: o.size0, size1: o.size1, alpha: o.alpha, floor: o.floor ?? -Infinity });
    const c = this.color.array as Float32Array;
    c[i * 3] = color.r;
    c[i * 3 + 1] = color.g;
    c[i * 3 + 2] = color.b;
  }

  /** Sorteio barato e repetível (os testes contam partículas). */
  private random(): number {
    this.seed = (Math.imul(this.seed, 1664525) + 1013904223) >>> 0;
    return this.seed / 4294967296;
  }
}

/** O anel das ondinhas: uma borda clara que esmaece para dentro, pintada em canvas. */
function makeRingTexture(): THREE.Texture {
  const size = 128;
  if (typeof document === 'undefined') return new THREE.Texture();
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const g = canvas.getContext('2d');
  if (g) {
    const grad = g.createRadialGradient(size / 2, size / 2, size * 0.28, size / 2, size / 2, size / 2);
    grad.addColorStop(0, 'rgba(255,255,255,0)');
    grad.addColorStop(0.7, 'rgba(255,255,255,0.15)');
    grad.addColorStop(0.88, 'rgba(255,255,255,0.9)');
    grad.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = grad;
    g.fillRect(0, 0, size, size);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}
