import * as THREE from 'three';

/** Os números das faíscas da defesa (o painel de debug mexe aqui). */
export const clashFxConfig = {
  /** Aço quente: o aparo mais claro, o bloqueio mais alaranjado. */
  bright: '#fff1c4',
  warm: '#ffb860',
  /** Faíscas no máximo, ao mesmo tempo (o pool não cresce). */
  sparks: 96,
  /** Quantas saem num aparo e num bloqueio (×`amount`). */
  parrySparks: 22,
  blockSparks: 7,
  /** O clarão do aparo: tamanho (m) e quanto dura (s). */
  flashSize: 1.1,
  flashTime: 0.16,
};
const cfg = clashFxConfig;

interface Spark {
  life: number;
  max: number;
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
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
    gl_PointSize = max(1.5, aSize * uScale / max(0.1, -mv.z));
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
    // Miolo branco, borda da cor: a faísca parece quente
    vec3 c = mix(vec3(1.0), vColor, smoothstep(0.0, 0.7, d));
    gl_FragColor = vec4(c * vAlpha * (1.0 - d * d), 1.0);
  }
`;

/**
 * As faíscas da defesa da Nagi: o aço batendo no aparo (muitas, com um clarão no ponto do choque) e
 * no bloqueio (poucas). Um `THREE.Points` aditivo de pool fixo e um sprite para o clarão; nada é
 * alocado a cada quadro. Recebe o `frameDt` já escalado: na câmera lenta, as faíscas desaceleram junto.
 */
export class ClashFx {
  readonly root = new THREE.Group();
  /** Multiplica quantas faíscas saem (a qualidade gráfica baixa solta menos). */
  amount = 1;
  private readonly pool: Spark[] = [];
  private readonly points: THREE.Points;
  private readonly position: THREE.BufferAttribute;
  private readonly size: THREE.BufferAttribute;
  private readonly alpha: THREE.BufferAttribute;
  private readonly color: THREE.BufferAttribute;
  private readonly material: THREE.ShaderMaterial;
  private readonly flashSprite: THREE.Sprite;
  private readonly bright = new THREE.Color(cfg.bright);
  private readonly warm = new THREE.Color(cfg.warm);
  private flashLife = 0;
  private flashSize = 0;
  private next = 0;
  private seed = 7;

  constructor() {
    this.root.name = 'clash-fx';
    const n = cfg.sparks;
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
      blending: THREE.AdditiveBlending,
    });
    this.points = new THREE.Points(geometry, this.material);
    this.points.frustumCulled = false;
    this.points.renderOrder = 6;
    this.root.add(this.points);
    for (let i = 0; i < n; i++) this.pool.push({ life: 0, max: 0, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, size: 0 });
    this.flashSprite = new THREE.Sprite(
      new THREE.SpriteMaterial({ map: makeFlashTexture(), color: cfg.bright, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 }),
    );
    this.flashSprite.visible = false;
    this.flashSprite.renderOrder = 7;
    this.root.add(this.flashSprite);
  }

  /** Faíscas vivas agora (para testes e para o painel). */
  get alive(): number {
    return this.pool.filter((p) => p.life > 0).length;
  }

  /** O clarão está aceso. */
  get flashing(): boolean {
    return this.flashLife > 0;
  }

  /**
   * O aço batendo em (x, y, z). `dirX, dirZ`: para onde o golpe empurrava (as faíscas saem para os
   * lados e para trás dele, como do fio de uma lâmina). `parry`: o choque grande, com o clarão.
   */
  clash(x: number, y: number, z: number, dirX: number, dirZ: number, parry: boolean): void {
    const count = Math.max(1, Math.round((parry ? cfg.parrySparks : cfg.blockSparks) * this.amount));
    const len = Math.hypot(dirX, dirZ) || 1;
    const dx = dirX / len;
    const dz = dirZ / len;
    for (let i = 0; i < count; i++) {
      // Um leque largo, de volta para quem bateu e para os dois lados
      const side = (this.random() - 0.5) * 2;
      const speed = (parry ? 4.5 : 2.6) * (0.5 + this.random() * 0.8);
      const vx = (-dx * 0.6 + -dz * side) * speed;
      const vz = (-dz * 0.6 + dx * side) * speed;
      const vy = (0.4 + this.random() * 1.4) * speed * 0.5;
      const life = (parry ? 0.28 : 0.18) + this.random() * 0.16;
      this.emit(parry ? this.bright : this.warm, x, y, z, vx, vy, vz, life, parry ? 0.05 : 0.04);
    }
    if (parry) this.flash(x, y, z, cfg.flashSize);
  }

  /** Um clarão solto em (x, y, z), de `size` m. */
  flash(x: number, y: number, z: number, size: number): void {
    this.flashLife = cfg.flashTime;
    this.flashSize = size;
    this.flashSprite.position.set(x, y, z);
    this.flashSprite.visible = true;
  }

  /** A cada quadro: move, apaga e manda para a placa de vídeo. `viewHeight`: altura da tela em pixels. */
  update(frameDt: number, camera: THREE.PerspectiveCamera, viewHeight: number): void {
    this.material.uniforms.uScale.value = viewHeight / (2 * Math.tan((camera.fov * Math.PI) / 360));
    const pos = this.position.array as Float32Array;
    const size = this.size.array as Float32Array;
    const alpha = this.alpha.array as Float32Array;
    const drag = Math.exp(-3 * frameDt);
    for (let i = 0; i < this.pool.length; i++) {
      const p = this.pool[i];
      if (p.life <= 0) {
        alpha[i] = 0;
        continue;
      }
      p.life -= frameDt;
      const k = 1 - Math.max(0, p.life) / p.max;
      p.vx *= drag;
      p.vz *= drag;
      p.vy = p.vy * drag - 9.8 * frameDt;
      p.x += p.vx * frameDt;
      p.y += p.vy * frameDt;
      p.z += p.vz * frameDt;
      pos[i * 3] = p.x;
      pos[i * 3 + 1] = p.y;
      pos[i * 3 + 2] = p.z;
      size[i] = p.size * (1 - 0.5 * k);
      alpha[i] = p.life > 0 ? 1 - k * k : 0;
    }
    this.position.needsUpdate = true;
    this.size.needsUpdate = true;
    this.alpha.needsUpdate = true;
    this.color.needsUpdate = true;
    if (this.flashLife > 0) {
      this.flashLife = Math.max(0, this.flashLife - frameDt);
      const k = 1 - this.flashLife / cfg.flashTime;
      // Abre depressa e some: o estalo de luz do choque
      this.flashSprite.scale.setScalar(this.flashSize * (0.45 + 0.55 * Math.sqrt(k)));
      this.flashSprite.material.opacity = (1 - k) * (1 - k);
      this.flashSprite.visible = this.flashLife > 0;
    }
  }

  /** Troca de mapa ou volta ao título: tudo some. */
  clear(): void {
    for (const p of this.pool) p.life = 0;
    (this.alpha.array as Float32Array).fill(0);
    this.alpha.needsUpdate = true;
    this.flashLife = 0;
    this.flashSprite.visible = false;
  }

  dispose(): void {
    this.points.geometry.dispose();
    this.material.dispose();
    this.flashSprite.material.map?.dispose();
    this.flashSprite.material.dispose();
    this.root.removeFromParent();
  }

  private emit(color: THREE.Color, x: number, y: number, z: number, vx: number, vy: number, vz: number, life: number, size: number): void {
    const i = this.next;
    this.next = (this.next + 1) % this.pool.length;
    Object.assign(this.pool[i], { x, y, z, vx, vy, vz, life, max: life, size });
    const c = this.color.array as Float32Array;
    c[i * 3] = color.r;
    c[i * 3 + 1] = color.g;
    c[i * 3 + 2] = color.b;
  }

  /** Sorteio barato e repetível (os testes contam faíscas). */
  private random(): number {
    this.seed = (Math.imul(this.seed, 1664525) + 1013904223) >>> 0;
    return this.seed / 4294967296;
  }
}

/** O clarão: um disco de luz com raios curtos em cruz, pintado em canvas. */
function makeFlashTexture(): THREE.Texture {
  const size = 128;
  if (typeof document === 'undefined') return new THREE.Texture();
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const g = canvas.getContext('2d');
  if (g) {
    const c = size / 2;
    const grad = g.createRadialGradient(c, c, 0, c, c, c);
    grad.addColorStop(0, 'rgba(255,255,255,1)');
    grad.addColorStop(0.18, 'rgba(255,255,255,0.8)');
    grad.addColorStop(0.45, 'rgba(255,255,255,0.18)');
    grad.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = grad;
    g.fillRect(0, 0, size, size);
    // Os raios: duas faixas finas que se cruzam, mais fortes no meio
    for (const [w, h] of [[size, 3], [3, size]] as const) {
      const ray = g.createRadialGradient(c, c, 0, c, c, c);
      ray.addColorStop(0, 'rgba(255,255,255,0.9)');
      ray.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = ray;
      g.fillRect(c - w / 2, c - h / 2, w, h);
    }
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}
