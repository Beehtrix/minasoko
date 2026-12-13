import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { poseBiped, restBipedPose, type BipedStyle } from '../characters/biped-pose';
import { createFigure, referenceFigure, type Figure } from '../characters/figure';
import { Perlin } from '../core/noise';
import { cellRandom } from '../core/random';
import type { EnemyGround } from '../enemies/enemy-plan';
import { ACTS, lean, poseAct, type ActInfo, type ActPose } from './villager-acts';
import { VILLAGER_KINDS, VILLAGER_KIND_IDS, VILLAGER_TINTS, villagerModelUrl, type VillagerKind, type VillagerKindId } from './villager-kinds';
import { FACING_GESTURES, VILLAGER_GESTURE_TIME, poseGesture, type GestureEffect, type VillagerGesture } from './villager-gestures';
import { planVillagers, villagerGround, type RoutePoint, type VillagerPost, type VillagerPostDef, type VillagerWorld } from './villager-plan';
import { createVillagerProp } from './villager-props';

/** Os .glb que carregaram (sem o modelo, o aldeão existe do mesmo jeito, só não é desenhado). */
export type VillagerModels = Partial<Record<VillagerKindId, GLTF>>;

/**
 * work: trabalhando · rest: parado no posto · walk: andando · pause: parado num ponto da rota ·
 * greet: cumprimentando a Nagi · gesture: num gesto (village-director.ts) · errand: saiu do posto
 * para uma tarefa (reacender uma lanterna) e volta
 */
export type VillagerState = 'work' | 'rest' | 'walk' | 'pause' | 'greet' | 'gesture' | 'errand';

/** Diante do Mogu: reverent se curva para o kappa (guardião do rio); wary recua e fica de olho. */
export type Temperament = 'reverent' | 'wary';

/** Uma tarefa fora do posto: ir até um ponto, fazer um gesto lá e voltar. */
interface Errand {
  to: RoutePoint[];
  back: RoutePoint[];
  leg: 'go' | 'act' | 'back';
  next: number;
  gesture: VillagerGesture;
  target: THREE.Vector3;
  /** Chamado no meio do gesto, no ponto de chegada (a lanterna acende). */
  onAct: () => void;
  actAt: number;
  acted: boolean;
  /** Para onde ele olhava no posto, para voltar do mesmo jeito. */
  facing: number;
  /** A passada da ida, vezes a de sempre (quem foge corre). */
  pace: number;
  /** Quanto (s) ele fica lá, agachado e escondido, depois do gesto (quem fugiu). */
  hold: number;
  /** Uma fuga (correndo ou para se esconder), não um serviço. */
  flight: boolean;
}

/** O que muda numa tarefa: `pace` na ida (correndo, > 1) e `hold` s agachado e escondido lá antes de voltar. */
export interface ErrandStyle {
  pace?: number;
  hold?: number;
}

const noise = new Perlin(5163);
const TAU = Math.PI * 2;
const DEG = Math.PI / 180;
const Y = new THREE.Vector3(0, 1, 0);
/** Além disto da câmera ninguém é desenhado nem animado (m), vezes o alcance do nível de qualidade. */
const SIGHT = 120;
/** A esta distância ele nota a Nagi e a acompanha com a cabeça (m). */
const NOTICE = 6;
/** Mais perto que isto ele a cumprimenta; quem trabalha parado larga o serviço enquanto ela está ali (m). */
const GREET_NEAR = 3.5;
/** Quanto dura o cumprimento (s). */
const GREET = 2.4;
/** Quanto quem carrega fica em cada ponta, pegando ou largando o fardo (s). */
const HANDLING = 3.2;
/** Descansando, a ferramenta fica em pé: o cabo quase a prumo, a ponta no chão um palmo à frente. */
const UPRIGHT = new THREE.Vector3(-0.03, -1, 0.12).normalize();
/** Quanto a ponta da ferramenta fica abaixo da mão direita, ao longo do cabo (m: mínimo, máximo). */
const REACH: Record<string, [number, number]> = { broom: [0.35, 1.1], hoe: [0.7, 1.05] };

/**
 * Escondido (quem fugiu de uma luta): encolhido no chão, tronco dobrado sobre as pernas, cabeça baixa
 * e as duas mãos no alto da cabeça, os cotovelos à frente do rosto. Ele fica de cócoras, pés chapados
 * e joelhos abertos; ela se ajoelha de joelhos juntos (de cócoras o kosode abre na frente), sentada
 * sobre os calcanhares, coxas quase na horizontal: a saia acompanha as coxas (pesos em
 * lib/villager.py, `long_skirt`), deita sobre os joelhos e não entra no chão. Graus, como em
 * `lean`; `thigh`/`upperArm`/`hand` = [x, y, z] do lado esquerdo (o direito espelha y e z).
 */
interface HidePose {
  hips: number;
  spine: number;
  chest: number;
  neck: number;
  head: number;
  thigh: [number, number, number];
  shin: number;
  foot: number;
  upperArm: [number, number, number];
  forearm: number;
  hand: [number, number, number];
}

const HIDE_POSES: Record<VillagerKindId, HidePose> = {
  'villager-man': { hips: 20, spine: 25, chest: 20, neck: 15, head: 20, thigh: [-115, 18, 0], shin: 135, foot: -40, upperArm: [-100, 0, 24], forearm: -120, hand: [40, -40, -40] },
  'villager-woman': { hips: 20, spine: 18, chest: 16, neck: 18, head: 22, thigh: [-110, 4, 0], shin: 160, foot: 70, upperArm: [-100, 0, 24], forearm: -120, hand: [40, -40, -40] },
  tsubame: { hips: 20, spine: 18, chest: 16, neck: 18, head: 22, thigh: [-110, 4, 0], shin: 160, foot: 70, upperArm: [-100, 0, 24], forearm: -120, hand: [40, -40, -40] },
  ume: { hips: 20, spine: 18, chest: 16, neck: 18, head: 22, thigh: [-110, 4, 0], shin: 160, foot: 70, upperArm: [-100, 0, 24], forearm: -120, hand: [40, -40, -40] },
  shio: { hips: 20, spine: 18, chest: 16, neck: 18, head: 22, thigh: [-110, 4, 0], shin: 160, foot: 70, upperArm: [-100, 0, 24], forearm: -120, hand: [40, -40, -40] },
  masu: { hips: 20, spine: 25, chest: 20, neck: 15, head: 20, thigh: [-115, 18, 0], shin: 135, foot: -40, upperArm: [-100, 0, 24], forearm: -120, hand: [40, -40, -40] },
};
/** Raio do joelho (m): ajoelhado, é ele que encosta no chão. */
const KNEE_PAD = 0.06;

const right = new THREE.Vector3();
const left = new THREE.Vector3();
const dir = new THREE.Vector3();
const knee = new THREE.Vector3();
const ankle = new THREE.Vector3();
const tinted = new WeakMap<THREE.Material, Map<string, THREE.Material>>();

function angleDiff(from: number, to: number): number {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

function ease(rate: number, dt: number): number {
  return 1 - Math.exp(-dt * rate);
}

/** O material do modelo multiplicado por um tom; um por (material, tom), compartilhado entre os aldeões. */
function tint(material: THREE.Material, color: string): THREE.Material {
  if (color === '#ffffff') return material;
  let byColor = tinted.get(material);
  if (!byColor) tinted.set(material, (byColor = new Map()));
  let out = byColor.get(color);
  if (!out) {
    out = material.clone();
    (out as THREE.MeshLambertMaterial).color.set(color);
    byColor.set(color, out);
  }
  return out;
}

/**
 * Um aldeão no mundo: gente comum, cuidando da vida. Não luta e não fala; nota a Nagi quando ela
 * chega perto, acompanha com a cabeça e cumprimenta. Quem vê uma luta corre e se esconde um tempo
 * (villagers/witnesses.ts).
 */
export class Villager {
  readonly figure: Figure;
  readonly object = new THREE.Group();
  readonly position = new THREE.Vector3();
  readonly kind: VillagerKind;
  readonly info: ActInfo;
  /** A ferramenta das duas mãos (vassoura, enxada), se o trabalho tem uma. */
  readonly tool: THREE.Object3D | null = null;
  /** O fardo de quem carrega: só aparece quando está no ombro. */
  readonly bale: THREE.Object3D | null = null;
  state: VillagerState = 'rest';
  facing: number;
  speed = 0;
  /** Com o fardo no ombro. */
  carrying = false;
  /** Para onde a cabeça está virada (graus; positivo = para a esquerda dele). */
  glance = 0;
  /** Como ele trata o Mogu (sorteado, sempre o mesmo para o mesmo aldeão). */
  readonly temperament: Temperament;
  /** Conversando com a Nagi (a caixa de diálogo aberta): para o que faz e fica de frente para ela. */
  talking = false;

  private readonly pose = restBipedPose();
  private readonly act: ActPose;
  private readonly seed: number;
  private readonly size: number;
  private draws = 0;
  private next = 0;
  /** Segundos que faltam parado num ponto da rota. */
  private wait = 0;
  /** Chegou a uma ponta e ainda não pegou nem largou o fardo. */
  private swap = false;
  /** Trabalhando (ou querendo trabalhar) e quanto falta para trocar. */
  private busy = true;
  private timer = 0;
  /** Segundos que faltam do cumprimento, e até poder cumprimentar de novo. */
  private greet = 0;
  private cooldown = 0;
  private pitch = 0;
  private stoop = 0;
  /** O gesto em andamento, há quanto tempo (s) e para onde (null = para a Nagi, se ela estiver perto). */
  private gesture: VillagerGesture | null = null;
  private gestureTime = 0;
  private readonly gestureTarget = new THREE.Vector3();
  private gestureAimed = false;
  private readonly effect: GestureEffect = { bow: 0, headPitch: 0, headRoll: 0, toTarget: 0, back: 0 };
  /** Para onde o recuo empurra (direção no chão, para longe de quem assustou). */
  private readonly backDir = new THREE.Vector3();
  /** Algo para ficar olhando (o Mogu, uma lanterna) e por quanto tempo (s). */
  private readonly watchPoint = new THREE.Vector3();
  private watchTime = 0;
  private errand: Errand | null = null;
  /** Quanto do recuo do susto ele faz (quem está se acostumando com o Mogu recua menos). */
  private backScale = 1;
  /** 0 a 1: agachado, mãos sobre a cabeça (escondido depois de fugir). */
  private crouch = 0;
  /** 0 a 1: correndo na fuga. */
  private rush = 0;
  /** O jeito de andar do modelo, alongado quando ele corre. */
  private readonly style: BipedStyle;

  constructor(
    readonly post: VillagerPost,
    private readonly ground: EnemyGround,
    gltf: GLTF | null,
    readonly index: number,
  ) {
    const { def } = post;
    this.kind = VILLAGER_KINDS[def.model];
    this.style = { ...this.kind.style };
    this.info = ACTS[def.act];
    this.seed = index * 5.77 + 2.3;
    this.figure = gltf ? createFigure(gltf, this.kind.skeleton) : referenceFigure(this.kind.skeleton);
    const drawn = VILLAGER_TINTS[Math.floor(this.random() * VILLAGER_TINTS.length)];
    const color = this.kind.named ? '#ffffff' : drawn;
    this.figure.object.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (mesh.isMesh) mesh.material = tint(mesh.material as THREE.Material, color);
      o.castShadow = true;
    });
    // Nem todos do mesmo tamanho
    this.size = 0.95 + 0.09 * this.random();
    this.object.scale.setScalar(this.size);
    this.object.add(this.figure.object);
    this.object.name = `villager-${def.act}`;
    this.act = { work: 0, time: this.random() * 10, load: 0, seat: (def.seat ?? 0) / this.size };

    const scale = this.kind.skeleton.measures.body / 1.68;
    if (this.info.tool) {
      this.tool = createVillagerProp(this.info.tool);
      this.object.add(this.tool);
    }
    if (def.act === 'carry') {
      this.bale = createVillagerProp('bale');
      this.bale.position.set(-this.kind.skeleton.measures.shoulder * 0.82, 0.335 * scale, 0.02);
      this.bale.visible = false;
      this.figure.bones.chest.add(this.bale);
    }
    if (def.extra) {
      const extra = createVillagerProp(def.extra);
      if (this.info.walks) {
        // pendurado na mão esquerda, pela alça
        extra.position.set(0, -this.kind.skeleton.measures.grip - 0.35, 0.01);
        this.figure.bones.hand_L.add(extra);
      } else {
        extra.position.set(0.46, 0, 0.22);
        this.object.add(extra);
      }
    }

    this.facing = post.facing;
    this.position.set(post.x, 0, post.z);
    this.timer = this.span(this.info.work) * this.random();
    if (def.act === 'carry') {
      // começa numa ponta, pegando o primeiro fardo
      this.wait = HANDLING;
      this.swap = true;
    }
    this.next = post.route.length > 1 ? 1 : 0;
    this.temperament = this.random() < 0.6 ? 'reverent' : 'wary';
    this.update(0, 0, null);
  }

  /** Sorteio repetível: o mesmo aldeão tira sempre a mesma sequência. */
  private random(): number {
    return cellRandom(this.index * 31 + 7, this.draws++, 613);
  }

  private span([min, max]: [number, number]): number {
    return min + (max - min) * this.random();
  }

  /** O trabalho dele (o que o mapa diz que ele faz). */
  get job(): VillagerPostDef['act'] {
    return this.post.def.act;
  }

  /** O relógio do trabalho (s) e quanto ele está trabalhando (0 a 1): para os sons do serviço. */
  get workTime(): number {
    return this.act.time;
  }

  get working(): number {
    return this.act.work;
  }

  /** A fase da passada (rad): para os passos de quem anda. */
  get stridePhase(): number {
    return this.pose.phase;
  }

  /** O gesto em andamento, se algum. */
  get doing(): VillagerGesture | null {
    return this.gesture;
  }

  /** Num gesto ou numa tarefa fora do posto: não dá para pedir outra coisa agora. */
  get occupied(): boolean {
    return this.gesture !== null || this.errand !== null;
  }

  /**
   * Começa um gesto (o anterior é largado). `target`: para quem (ou o quê) ele se vira; sem ele, para
   * a Nagi. `from`: de quem ele recua num susto.
   */
  play(gesture: VillagerGesture, target: { x: number; y: number; z: number } | null = null, from: { x: number; z: number } | null = null, backScale = 1): void {
    this.backScale = backScale;
    this.gesture = gesture;
    this.gestureTime = 0;
    this.gestureAimed = target !== null;
    if (target) this.gestureTarget.set(target.x, target.y, target.z);
    if (from) {
      this.backDir.set(this.position.x - from.x, 0, this.position.z - from.z);
      if (this.backDir.lengthSq() < 1e-6) this.backDir.set(-Math.sin(this.facing), 0, -Math.cos(this.facing));
      this.backDir.normalize();
    } else {
      this.backDir.set(-Math.sin(this.facing), 0, -Math.cos(this.facing));
    }
    // Quem cumprimenta por conta própria espera: o gesto já é a resposta
    this.greet = 0;
    this.cooldown = Math.max(this.cooldown, VILLAGER_GESTURE_TIME[gesture] + 4);
  }

  /** Fica olhando para `point` por `seconds` (o Mogu passando, uma lanterna que apagou). */
  watch(point: { x: number; y: number; z: number }, seconds: number): void {
    this.watchPoint.set(point.x, point.y, point.z);
    this.watchTime = seconds;
  }

  /**
   * Sai do posto pelo caminho `to` (já com as esquinas), faz `gesture` de frente para `target` e
   * chama `onAct` no meio dele; depois volta por `back` e retoma o que fazia. `style`: correndo na ida
   * e agachado lá um tempo (quem foge de uma luta, villagers/witnesses.ts).
   */
  sendOnErrand(to: RoutePoint[], back: RoutePoint[], target: THREE.Vector3, gesture: VillagerGesture, actAt: number, onAct: () => void, style: ErrandStyle = {}): void {
    const { pace = 1, hold = 0 } = style;
    this.errand = { to, back, leg: 'go', next: 0, gesture, target: target.clone(), onAct, actAt, acted: false, facing: this.facing, pace, hold, flight: pace > 1 || hold > 0 };
    this.gesture = null;
  }

  /** Fugindo ou escondido (uma tarefa com espera agachada lá): não está no posto. */
  get hiding(): boolean {
    return this.errand !== null && this.errand.flight && this.errand.leg !== 'back';
  }

  /** `player`: os pés da Nagi, ou `null` se ela não está no mapa. */
  update(dt: number, time: number, player: THREE.Vector3 | null): void {
    const { kind, info, pose, act, position } = this;
    const walker = info.walks;

    // A Nagi por perto: onde ela está em relação ao rosto dele
    let near = Infinity;
    let bearing = 0;
    if (player) {
      near = Math.hypot(player.x - position.x, player.z - position.z);
      bearing = angleDiff(this.facing, Math.atan2(player.x - position.x, player.z - position.z));
    }
    this.cooldown -= dt;
    this.watchTime = Math.max(0, this.watchTime - dt);
    if (this.gesture) {
      this.gestureTime += dt;
      if (this.gestureTime >= VILLAGER_GESTURE_TIME[this.gesture]) this.gesture = null;
    }
    if (this.greet > 0) this.greet -= dt;
    else if (near < GREET_NEAR && this.cooldown <= 0 && Math.abs(bearing) < 1.7 && !this.occupied) {
      this.greet = GREET;
      this.cooldown = 22 + 14 * this.random();
    }
    const greeting = this.greet > 0 || this.talking;

    if (this.errand) this.runErrand(dt);
    else if (walker) this.walk(dt, greeting || this.gesture !== null);
    else this.labor(dt, greeting || near < GREET_NEAR || this.gesture !== null);
    if (this.gesture && !this.errand) this.state = 'gesture';
    // Num gesto dirigido a alguém, parado, ele vira o corpo para quem é
    if (this.gesture && FACING_GESTURES.has(this.gesture) && this.speed < 0.2) {
      const tx = this.gestureAimed ? this.gestureTarget.x : player?.x;
      const tz = this.gestureAimed ? this.gestureTarget.z : player?.z;
      if (tx !== undefined && tz !== undefined) {
        const turn = angleDiff(this.facing, Math.atan2(tx - position.x, tz - position.z));
        this.facing += THREE.MathUtils.clamp(turn * ease(5, dt), -4 * dt, 4 * dt);
      }
    }

    // Na conversa, parado, ele vira o corpo para ela (entre um gesto e outro)
    if (this.talking && !this.gesture && player && this.speed < 0.2) {
      const turn = angleDiff(this.facing, Math.atan2(player.x - position.x, player.z - position.z));
      this.facing += THREE.MathUtils.clamp(turn * ease(4, dt), -3 * dt, 3 * dt);
    }

    // Cabeça: o alvo do gesto, ou o que ele está olhando, ou a Nagi se ela está perto e à vista; senão,
    // parado, olha em volta devagar
    let aware = near < NOTICE && Math.abs(bearing) < 2.1;
    let look = bearing;
    const focus = this.gesture && this.gestureAimed ? this.gestureTarget : this.watchTime > 0 ? this.watchPoint : null;
    if (focus) {
      const b = angleDiff(this.facing, Math.atan2(focus.x - position.x, focus.z - position.z));
      if (Math.abs(b) < 2.1) {
        look = b;
        aware = true;
      }
    }
    const idle = this.state !== 'walk' && act.work < 0.5;
    const sweep = noise.noise2(time * 0.2 + this.seed * 3.1, this.seed) * 2.2;
    const wanted = aware ? THREE.MathUtils.clamp(look / DEG, -75, 75) : idle ? THREE.MathUtils.clamp(sweep, -1, 1) * info.glance : 0;
    this.glance += (wanted - this.glance) * ease(aware ? 4 : 2.2, dt);
    this.pitch += ((aware ? 0 : info.pitch * act.work) - this.pitch) * ease(3, dt);

    // Reverência: inteira para quem está de mãos livres, um aceno de cabeça para quem está ocupado
    const g = greeting ? Math.sin(Math.PI * THREE.MathUtils.clamp(1 - this.greet / GREET, 0, 1)) ** 2 : 0;
    const free = (walker && !this.carrying) || this.post.def.act === 'sit' ? 0.55 : 0.22;

    act.load += ((this.carrying ? 1 : 0) - act.load) * ease(7, dt);
    pose.time = time + this.seed;
    pose.headYaw = this.glance;
    pose.headPitch = this.pitch;
    pose.move += (Math.min(1, this.speed / kind.speed || 0) - pose.move) * ease(6, dt);
    // Fugindo: corre de passada mais longa, joelhos e braços mais soltos, cotovelos dobrados e o corpo à frente
    const e = this.errand;
    const rush = e && e.leg === 'go' && e.pace > 1 ? THREE.MathUtils.clamp(this.speed / kind.speed - 1, 0, 1) : 0;
    this.rush += (rush - this.rush) * ease(5, dt);
    const style = this.style;
    style.stride = kind.style.stride * (1 + 0.15 * this.rush);
    style.knee = kind.style.knee * (1 + 1.0 * this.rush);
    style.arms = kind.style.arms * (1 + 0.7 * this.rush);
    style.elbow = kind.style.elbow + 55 * this.rush;
    pose.phase = (pose.phase + (this.speed * dt * TAU) / (style.stride * this.size)) % TAU;
    // O gesto: os braços vão direto nos ossos (depois do trabalho); reverência e cabeça somam aqui
    const fx = this.effect;
    if (this.gesture) poseGesture(this.gesture, this.gestureTime, this.figure, fx);
    else Object.assign(fx, { bow: 0, headPitch: 0, headRoll: 0, toTarget: 0, back: 0 });
    // Escondido: encolhido no chão, de mãos na cabeça (hide)
    this.crouch += ((e && e.leg === 'act' && e.hold > 0 ? 1 : 0) - this.crouch) * ease(4, dt);
    pose.bow = Math.max(g * free, this.stoop, fx.bow, 0.32 * this.rush);
    pose.headPitch += fx.headPitch;
    poseBiped(this.figure, style, pose);
    poseAct(this.post.def.act, this.figure, act);
    if (this.gesture) poseGesture(this.gesture, this.gestureTime, this.figure, fx);
    if (this.crouch > 0.01) this.hide(this.crouch, time);
    if (fx.headRoll) this.figure.bones.head.rotateZ(fx.headRoll * DEG);

    this.object.position.copy(position).addScaledVector(this.backDir, fx.back * this.backScale);
    this.object.rotation.y = this.facing;
    if (this.bale) this.bale.visible = this.carrying;
    if (this.tool) this.holdTool();
  }

  /**
   * Leva o corpo, na medida `w`, para a pose de escondido (HIDE_POSES), com um tremor leve; depois
   * desce (ou sobe) o quadril até o mais baixo dos tornozelos e joelhos encostar no chão, sem afundar.
   */
  private hide(w: number, time: number): void {
    const { bones: b, rest } = this.figure;
    const p = HIDE_POSES[this.kind.id];
    const shiver = (k: number): number => noise.noise2(time * 7 + k * 13.1, this.seed * 1.7) * w;
    lean(b.hips, w, p.hips);
    lean(b.spine, w, p.spine);
    lean(b.chest, w, p.chest + 1.6 * shiver(1));
    lean(b.neck, w, p.neck);
    lean(b.head, w, p.head + 2 * shiver(2), 2.5 * shiver(3));
    for (const side of ['L', 'R'] as const) {
      const s = side === 'L' ? 1 : -1;
      lean(b[`thigh_${side}`], w, p.thigh[0], s * p.thigh[1], s * p.thigh[2]);
      lean(b[`shin_${side}`], w, p.shin);
      lean(b[`foot_${side}`], w, p.foot);
      lean(b[`upperArm_${side}`], w, p.upperArm[0] + 2 * shiver(4), s * p.upperArm[1], s * p.upperArm[2]);
      lean(b[`forearm_${side}`], w, p.forearm);
      lean(b[`hand_${side}`], w, p.hand[0], s * p.hand[1], s * p.hand[2]);
    }
    // Pés no chão: a altura do tornozelo e do joelho de cada perna, contada do quadril pelos ossos
    const footRest = rest.hips.y + rest.thigh_L.y + rest.shin_L.y + rest.foot_L.y;
    let lift = -Infinity;
    for (const side of ['L', 'R'] as const) {
      const thigh = b[`thigh_${side}`];
      const shin = b[`shin_${side}`];
      ankle.copy(b[`foot_${side}`].position).applyQuaternion(shin.quaternion).add(shin.position);
      knee.copy(shin.position).applyQuaternion(thigh.quaternion).add(thigh.position).applyQuaternion(b.hips.quaternion);
      ankle.applyQuaternion(thigh.quaternion).add(thigh.position).applyQuaternion(b.hips.quaternion);
      lift = Math.max(lift, footRest - (b.hips.position.y + ankle.y), KNEE_PAD - (b.hips.position.y + knee.y));
    }
    b.hips.position.y += lift;
  }

  /** Quem trabalha parado: alterna trabalho e descanso, e para quando a Nagi chega perto. */
  private labor(dt: number, interrupted: boolean): void {
    const { info, act, position } = this;
    this.timer -= dt;
    if (this.timer <= 0) {
      this.busy = !this.busy;
      this.timer = this.span(this.busy ? info.work : info.rest);
    }
    act.work += ((this.busy && !interrupted ? 1 : 0) - act.work) * ease(3, dt);
    act.time += dt * act.work;
    this.state = this.greet > 0 ? 'greet' : act.work > 0.5 ? 'work' : 'rest';
    this.speed = 0;
    position.y = this.ground.heightAt(position.x, position.z);
  }

  /** A tarefa fora do posto: vai, faz o gesto lá e volta. */
  private runErrand(dt: number): void {
    const e = this.errand!;
    const { kind, position } = this;
    this.state = 'errand';
    this.act.work += (0 - this.act.work) * ease(3, dt);
    let wanted = 0;
    if (e.leg === 'act') {
      this.speed = 0;
      if (!e.acted && this.gestureTime >= e.actAt) {
        e.acted = true;
        e.onAct();
      }
      // Quem fugiu fica agachado lá o tempo todo; só sai depois de se levantar
      if (!this.gesture && e.hold > 0) e.hold = Math.max(0, e.hold - dt);
      if (!this.gesture && e.hold <= 0 && this.crouch < 0.25) {
        e.leg = 'back';
        e.next = 0;
      }
    } else {
      const path = e.leg === 'go' ? e.to : e.back;
      const to = path[Math.min(e.next, path.length - 1)];
      const dx = to.x - position.x;
      const dz = to.z - position.z;
      const turn = angleDiff(this.facing, Math.atan2(dx, dz));
      this.facing += THREE.MathUtils.clamp(turn * ease(6, dt), -3 * dt, 3 * dt);
      wanted = kind.speed * 1.15 * (e.leg === 'go' ? e.pace : 1) * THREE.MathUtils.clamp(1.3 - Math.abs(turn) / 0.9, 0.12, 1);
      if (Math.hypot(dx, dz) < 0.35) {
        e.next++;
        if (e.next >= path.length) {
          if (e.leg === 'go') {
            e.leg = 'act';
            wanted = 0;
            this.play(e.gesture, e.target);
          } else {
            // De volta ao posto: retoma o trabalho de frente para onde estava
            this.errand = null;
            if (!this.info.walks) this.facing = e.facing;
            wanted = 0;
          }
        }
      }
    }
    this.speed += (wanted - this.speed) * ease(5, dt);
    position.x += Math.sin(this.facing) * this.speed * dt;
    position.z += Math.cos(this.facing) * this.speed * dt;
    position.y = this.ground.heightAt(position.x, position.z);
  }

  /** Quem anda: vai de ponto em ponto pela rota; nas paradas, olha em volta (ou troca o fardo). */
  private walk(dt: number, greeting: boolean): void {
    const { kind, post, position } = this;
    const carry = post.def.act === 'carry';
    let wanted = 0;
    this.stoop = 0;
    if (greeting) this.state = 'greet';
    else if (this.wait > 0) {
      this.wait -= dt;
      this.state = 'pause';
      if (carry) {
        // Curva-se, pega (ou larga) o fardo lá embaixo e endireita
        const u = THREE.MathUtils.clamp((HANDLING - this.wait) / 2, 0, 1);
        this.stoop = 0.85 * Math.sin(Math.PI * u) ** 2;
        if (this.swap && u >= 0.5) {
          this.carrying = !this.carrying;
          this.swap = false;
        }
      }
    } else {
      this.state = 'walk';
      const to = post.route[this.next];
      const dx = to.x - position.x;
      const dz = to.z - position.z;
      const turn = angleDiff(this.facing, Math.atan2(dx, dz));
      this.facing += THREE.MathUtils.clamp(turn * ease(6, dt), -3 * dt, 3 * dt);
      // Nas esquinas ele gira quase no lugar antes de seguir; com o fardo, vai mais devagar
      wanted = kind.speed * (this.carrying ? 0.82 : 1) * THREE.MathUtils.clamp(1.3 - Math.abs(turn) / 0.9, 0.12, 1);
      if (Math.hypot(dx, dz) < 0.35) {
        if (to.stop) {
          this.wait = carry ? HANDLING : 3 + 5 * this.random();
          this.swap = carry;
        }
        this.next = (this.next + 1) % post.route.length;
      }
    }
    this.speed += (wanted - this.speed) * ease(5, dt);
    position.x += Math.sin(this.facing) * this.speed * dt;
    position.z += Math.cos(this.facing) * this.speed * dt;
    position.y = this.ground.heightAt(position.x, position.z);
  }

  /**
   * Põe a ferramenta nas mãos: trabalhando, o cabo passa pelas duas (da esquerda, em cima, para a
   * direita, embaixo); descansando, fica em pé na direita. A ponta desce pelo cabo até o chão.
   */
  private holdTool(): void {
    const tool = this.tool!;
    const { bones, skeleton } = this.figure;
    const grip = skeleton.measures.grip;
    this.object.updateMatrixWorld(true);
    this.object.worldToLocal(bones.hand_R.localToWorld(right.set(0, -grip, 0.01)));
    this.object.worldToLocal(bones.hand_L.localToWorld(left.set(0, -grip, 0.01)));
    dir.subVectors(right, left).normalize().multiplyScalar(this.act.work).addScaledVector(UPRIGHT, 1 - this.act.work).normalize();
    const [min, max] = REACH[this.info.tool!];
    const reach = dir.y < -0.05 ? THREE.MathUtils.clamp(right.y / -dir.y, min, max) : max;
    tool.position.copy(right).addScaledVector(dir, reach);
    tool.quaternion.setFromUnitVectors(Y, dir.negate());
  }
}

/** Todos os aldeões de um mapa. */
export class Villagers {
  readonly object = new THREE.Group();
  readonly villagers: Villager[] = [];
  readonly ground: EnemyGround;
  /** Multiplica a distância até onde são desenhados (nível de qualidade). */
  range = 1;

  constructor(models: VillagerModels, world: VillagerWorld) {
    this.ground = villagerGround(world);
    this.object.name = 'villagers';
    planVillagers(world, this.ground).forEach((post, i) => {
      const villager = new Villager(post, this.ground, models[post.def.model] ?? null, i);
      this.villagers.push(villager);
      this.object.add(villager.object);
    });
  }

  /** `player`: os pés da Nagi. `eye`: a câmera; quem está longe demais não é animado nem desenhado. */
  update(dt: number, time: number, player: THREE.Vector3 | null = null, eye?: THREE.Vector3): void {
    const far = SIGHT * this.range;
    for (const villager of this.villagers) {
      const seen = !eye || villager.position.distanceTo(eye) < far;
      villager.object.visible = seen;
      if (seen) villager.update(dt, time, player);
    }
  }
}

/** Carrega os modelos dos aldeões; o que falhar fica de fora, sem derrubar o mapa. */
export async function loadVillagerModels(load: (url: string) => Promise<GLTF>): Promise<VillagerModels> {
  const models: VillagerModels = {};
  await Promise.all(
    VILLAGER_KIND_IDS.map(async (id) => {
      try {
        models[id] = await load(villagerModelUrl(id));
      } catch (err) {
        console.warn(`O modelo do aldeão "${id}" não carregou`, err);
      }
    }),
  );
  return models;
}
