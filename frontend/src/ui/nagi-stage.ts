import * as THREE from 'three';
import { NagiAnimator, type AnimationInput } from '../player/nagi-animator';
import { IDLE_GESTURES, type StandGesture } from '../player/nagi-clips';
import type { NagiModel } from '../player/nagi-model';
import { el } from './screens/screen';

/** O que o palco pede ao jogo. */
export interface NagiStageHost {
  /** Uma Nagi só do palco (a versão HD; cada chamada de `NagiModel.load` dá uma cópia). */
  load(): Promise<NagiModel>;
  /** O pixel ratio do palco: o da tela, para o detalhe da versão HD aparecer (não segue a opção de gráficos). */
  resolution(): number;
  /** Ela leva a lanterna de papel na faixa. */
  lantern(): boolean;
}

/** O que acontece na tela e a Nagi do palco responde. */
export type StageReaction = { kind: 'take'; item: string } | { kind: 'drop'; item: string } | { kind: 'quests' } | { kind: 'feats' };

export const stageConfig = {
  /** Espera (s) entre dois gestos à toa: o mínimo e quanto pode passar disso. */
  wait: 4,
  spread: 3,
  /** Quanto o arrasto do mouse gira a Nagi (rad por pixel) e a pressa de voltar de frente (1/s). */
  dragTurn: 0.012,
  settle: 2.2,
  /** Para que lado ela fica virada parada (rad): um pouco de três quartos, como num retrato. */
  rest: -0.32,
  /** A câmera: abertura vertical (graus), distância (m) e a altura do ponto que ela olha (m). */
  fov: 26,
  distance: 4.4,
  aim: 0.88,
  /**
   * A lupa da roda do mouse: quanto cada unidade do giro aproxima (0 é corpo inteiro, 1 é o mais
   * perto), a distância da câmera no mais perto (m) e a pressa de chegar lá (1/s). De perto, o ponto
   * olhado acompanha a altura do mouse no palco, dos pés (`low`) ao alto da cabeça (`high`).
   */
  zoomStep: 0.0012,
  closeDistance: 0.8,
  zoomEase: 9,
  low: 0.15,
  high: 1.5,
};
const cfg = stageConfig;

/** Parada em pé, de frente: tudo o que o animador lê, sem ninguém no comando. */
class StandStill implements AnimationInput {
  readonly state = 'move' as const;
  readonly grounded = true;
  readonly crouching = false;
  readonly velocity = new THREE.Vector3();
  facing = 0;
  visualFacing = 0;
  readonly landImpact = 0;
  readonly jumpCount = 0;
  readonly airborneTime = 0;
  readonly shimmyVelocity = 0;
  readonly climbProgress = 0;
  readonly rollProgress = 0;
  readonly attackIndex = 0;
  readonly attackProgress = 0;
  readonly flipProgress = 0;
}

/** A mancha de tinta no chão, embaixo dos pés: um círculo que se desfaz nas bordas. */
function inkShadow(): THREE.Mesh {
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const g = canvas.getContext('2d')!;
  const grad = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  grad.addColorStop(0, 'rgba(26, 20, 32, 0.55)');
  grad.addColorStop(0.55, 'rgba(26, 20, 32, 0.28)');
  grad.addColorStop(1, 'rgba(26, 20, 32, 0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, size, size);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const mesh = new THREE.Mesh(
    new THREE.PlaneGeometry(1.1, 0.7).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false }),
  );
  mesh.position.y = 0.005;
  mesh.renderOrder = -1;
  return mesh;
}

/**
 * A Nagi de corpo inteiro ao lado do inventário: um canvas próprio, com cena, luz e câmera dele,
 * por cima do papel. Parada, ela faz de tempos em tempos um gesto à toa (ajeitar o lenço, olhar o
 * céu...) e responde ao que se faz na tela. Arrastando com o mouse, ela gira; solta, volta de
 * frente aos poucos. A roda do mouse aproxima (a lupa), para ver o detalhe da versão HD. O render e o modelo só nascem na primeira vez que a tela abre, e o palco só
 * desenha com a tela aberta.
 */
export class NagiStage {
  readonly el = el('div', 'inv-stage');
  private readonly canvas = el('canvas', 'inv-stage-canvas');
  private readonly scene = new THREE.Scene();
  private readonly camera = new THREE.PerspectiveCamera(cfg.fov, 1, 0.1, 40);
  private readonly pivot = new THREE.Group();
  private readonly input = new StandStill();
  private readonly look = new THREE.Vector3();
  private renderer: THREE.WebGLRenderer | null = null;
  private model: NagiModel | null = null;
  private animator: NagiAnimator | null = null;
  private booting = false;
  private running = false;
  private time = 0;
  /** Até o próximo gesto à toa (s), e o último (para não repetir). */
  private idleWait: number = cfg.wait;
  private lastIdle: StandGesture | null = null;
  private idleCount = 0;
  /** O giro dela (rad) e o arrasto em curso. */
  private yaw = cfg.rest;
  private dragging: { x: number; yaw: number } | null = null;
  /** O mouse sobre o palco, de -1 a 1 (para a cabeça acompanhar); null fora. */
  private pointer: { x: number; y: number } | null = null;
  private size = { w: 0, h: 0, ratio: 0 };
  /** A lupa: aonde vai e onde está (0 a 1), a altura olhada agora (m) e o recuo do palco estreito. */
  private zoomTarget = 0;
  private zoom = 0;
  private aim: number = cfg.aim;
  private backoff = 1;

  constructor(private readonly host: NagiStageHost) {
    this.canvas.setAttribute('aria-hidden', 'true');
    this.el.append(this.canvas);
    this.camera.position.set(0, cfg.aim + 0.12, cfg.distance);
    this.camera.lookAt(0, cfg.aim, 0);

    // Luz de lanterna: quente de frente e de cima, um céu de fim de tarde por trás
    this.scene.add(new THREE.HemisphereLight('#f4e4c8', '#5b4a3c', 1.5));
    const key = new THREE.DirectionalLight('#ffe0b0', 2.1);
    key.position.set(2.2, 4, 3.4);
    this.scene.add(key);
    const rim = new THREE.DirectionalLight('#9fb4d8', 0.9);
    rim.position.set(-3, 2.5, -2.5);
    this.scene.add(rim);
    this.scene.add(inkShadow(), this.pivot);

    this.canvas.addEventListener('pointerdown', (e) => {
      this.dragging = { x: e.clientX, yaw: this.yaw };
      this.canvas.setPointerCapture(e.pointerId);
    });
    this.canvas.addEventListener('pointermove', (e) => {
      const box = this.canvas.getBoundingClientRect();
      this.pointer = { x: ((e.clientX - box.left) / box.width) * 2 - 1, y: 1 - ((e.clientY - box.top) / box.height) * 2 };
      if (this.dragging) this.yaw = this.dragging.yaw + (e.clientX - this.dragging.x) * cfg.dragTurn;
    });
    const release = (): void => {
      this.dragging = null;
    };
    this.canvas.addEventListener('pointerup', release);
    this.canvas.addEventListener('pointercancel', release);
    this.canvas.addEventListener('pointerleave', () => (this.pointer = null));
    this.canvas.addEventListener(
      'wheel',
      (e) => {
        e.preventDefault();
        const lines = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 400 : 1;
        this.zoomTarget = THREE.MathUtils.clamp(this.zoomTarget - e.deltaY * lines * cfg.zoomStep, 0, 1);
      },
      { passive: false },
    );
  }

  /** A tela abriu: começa a desenhar (e, na primeira vez, monta o render e carrega a Nagi). */
  start(): void {
    this.running = true;
    if (!this.booting) {
      this.booting = true;
      void this.boot();
    }
  }

  /** A tela fechou: para de desenhar. */
  stop(): void {
    this.running = false;
    this.dragging = null;
    this.pointer = null;
    // Na próxima abertura, ela de corpo inteiro de novo
    this.zoomTarget = this.zoom = 0;
    this.aim = cfg.aim;
  }

  /** A Nagi responde ao que acabou de acontecer na tela. */
  react(r: StageReaction): void {
    const model = this.model;
    const animator = this.animator;
    if (!model || !animator) return;
    switch (r.kind) {
      case 'take':
        model.setHeld(r.item);
        this.play('receive');
        return;
      case 'drop':
        model.setHeld(r.item);
        this.play('drop');
        return;
      case 'quests':
        this.play('lookSky');
        return;
      case 'feats':
        this.play('bow');
        return;
    }
  }

  /** Todo frame, com o menu aberto. */
  update(dt: number): void {
    const animator = this.animator;
    const model = this.model;
    const renderer = this.renderer;
    if (!this.running || !animator || !model || !renderer) return;
    this.time += dt;
    // Palco escondido (janela pequena): nada a desenhar
    if (!this.fit(renderer)) return;
    model.setLantern(this.host.lantern(), 0);

    // Solta, ela volta aos poucos para a pose de retrato
    if (!this.dragging) this.yaw = THREE.MathUtils.damp(this.yaw, cfg.rest, cfg.settle, dt);
    this.pivot.rotation.y = this.yaw;
    this.input.facing = this.input.visualFacing = this.yaw;

    // Parada à toa, um gesto de vez em quando
    if (!animator.standGesture) {
      this.idleWait -= dt;
      if (this.idleWait <= 0) {
        const options = IDLE_GESTURES.filter((g) => g !== this.lastIdle);
        const pick = options[this.idleCount++ % options.length];
        model.setHeld(null);
        this.play(pick);
        this.lastIdle = pick;
      }
    }
    // A cabeça acompanha o mouse, sem exagero; fora do palco, olha para a câmera
    if (this.pointer) this.look.set(this.pointer.x * 1.4, cfg.aim + 0.55 + this.pointer.y * 0.6, 2);
    else this.look.set(0, cfg.aim + 0.6, cfg.distance);
    animator.lookAt(this.look, true);

    animator.update(dt, this.input);
    animator.takeCues();
    model.scarf.update(dt, this.time);
    this.frame(dt);
    renderer.render(this.scene, this.camera);
  }

  /** A câmera: de corpo inteiro, ou de perto (a lupa), olhando a altura do mouse. */
  private frame(dt: number): void {
    this.zoom = THREE.MathUtils.damp(this.zoom, this.zoomTarget, cfg.zoomEase, dt);
    const near = this.zoom < 1e-3 ? 0 : this.zoom;
    const height = this.pointer ? THREE.MathUtils.mapLinear(this.pointer.y, -1, 1, cfg.low, cfg.high) : cfg.aim;
    this.aim = THREE.MathUtils.damp(this.aim, THREE.MathUtils.lerp(cfg.aim, height, near), cfg.zoomEase * 0.5, dt);
    // Ao aproximar, a distância encurta mais rápido no começo (a lupa parece andar por igual)
    const distance = THREE.MathUtils.lerp(cfg.distance * this.backoff, cfg.closeDistance, 1 - (1 - near) ** 2);
    this.camera.position.set(0, this.aim + 0.12 * (1 - near), distance);
    this.camera.lookAt(0, this.aim, 0);
  }

  private play(gesture: StandGesture): void {
    if (!this.animator || this.animator.playGesture(gesture) <= 0) return;
    this.idleWait = cfg.wait + cfg.spread * ((this.idleCount * 0.618) % 1);
  }

  private async boot(): Promise<void> {
    try {
      this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, alpha: true, antialias: true, powerPreference: 'low-power' });
      this.renderer.setClearColor(0x000000, 0);
      const model = await this.host.load();
      this.pivot.add(model.object);
      this.scene.add(model.scarf.mesh);
      this.model = model;
      this.animator = new NagiAnimator(model);
      this.el.classList.add('ready');
    } catch (err) {
      // Sem WebGL de sobra ou sem o modelo: a tela segue sem a Nagi
      console.warn('O palco da Nagi não abriu', err);
      this.renderer?.dispose();
      this.renderer = null;
      this.el.hidden = true;
    }
  }

  /** Acompanha o tamanho do canvas na página (e a resolução do jogo). False se ele não aparece. */
  private fit(renderer: THREE.WebGLRenderer): boolean {
    const w = this.canvas.clientWidth;
    const h = this.canvas.clientHeight;
    if (w === 0 || h === 0) return false;
    const ratio = this.host.resolution();
    if (w === this.size.w && h === this.size.h && ratio === this.size.ratio) return true;
    this.size = { w, h, ratio };
    renderer.setPixelRatio(ratio);
    renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    // Palco estreito: a câmera recua para ela caber inteira de lado também (a posição é de `frame`)
    this.backoff = Math.max(1, 0.62 / this.camera.aspect);
    this.camera.updateProjectionMatrix();
    return true;
  }
}
