import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RAPIER, type Physics } from '../core/physics';
import { poseBiped, restBipedPose, type BipedStyle } from '../characters/biped-pose';
import { createFigure, modelUrl, referenceFigure, type Figure, type FigureSkeleton } from '../characters/figure';
import skeletonData from '../data/mogu-skeleton.json';
import type { MoguAct } from './bond-director';
import { BOW_SPILL_AT, FACING_ACTS, GESTURE_TIME, JET_FIRE_AT, SNAP_AT, SPOUT_AT, SWIM_ACTS, WATER_ACTS, mixGesture, restGesture, sampleGesture } from './mogu-gestures';

export const MOGU_SKELETON = skeletonData as FigureSkeleton;
export const MOGU_MODEL_URL = modelUrl('mogu');

/** Os números do Mogu: tamanho, passo, e o prato d'água. */
export const moguConfig = {
  radius: 0.2,
  height: 0.9,
  /** Começa a andar atrás da Nagi quando ela passa disto, e para ao chegar a `near` (m). */
  far: 3.2,
  near: 1.8,
  walkSpeed: 1.7,
  /** Correndo, quando ela se afasta mais que `hurry` (m). */
  runSpeed: 5.4,
  hurry: 7,
  swimSpeed: 2.6,
  /** Com o prato vazio ele mal se arrasta. */
  drySlow: 0.45,
  /** Passou disto (m), ele reaparece logo atrás dela. */
  lost: 42,
  /** Quanto do corpo fica debaixo d'água nadando, dos pés para cima (m). */
  floatLine: 0.6,
  /** Fundura em que começa e em que para de nadar (m). */
  swimIn: 0.56,
  swimOut: 0.44,
  /** Segundos para o prato secar em terra e para encher na água. */
  drain: 300,
  fill: 5,
  /** Prato abaixo disto: ele sai para buscar água, se houver a menos de `reach` metros. */
  thirsty: 0.2,
  reach: 26,
  gravity: 24,
  /** Chamado pela Nagi: por estes segundos ele vem correndo e para mais perto (`callNear`, m). */
  callTime: 6,
  callNear: 1.4,
  /** Quanto do prato derrama numa reverência. */
  bowSpill: 0.25,
  /** Com a Nagi nas costas: nadando (m/s) e apressado. */
  rideSpeed: 3,
  rideSprint: 4.4,
  /** Montado, ele só vai onde a água tem pelo menos isto (m): nos riachos rasos ela desce. */
  rideMinDepth: 0.9,
  /** Jato d'água: quanto do prato gasta e de que distância (m) ele atira; desiste da ordem depois de `orderTime` s. */
  jetCost: 0.3,
  jetReach: 3.2,
  orderTime: 12,
  /** Seguindo a Nagi, ele contorna os círculos de luz das lanternas acesas, com esta folga (m). */
  lightMargin: 1.5,
  /** Montado ele boia mais alto (dos pés até a linha d'água, m): o casco fica fora d'água para ela sentar. */
  rideFloat: 0.5,
  /** Parado nadando por isto (s), ele boia de costas ou solta um esguicho. */
  waterIdle: 5,
  /** Correndo com o prato acima disto, a água pinga; abaixo de `weary`, ele anda cabisbaixo. */
  sloshFrom: 0.6,
  weary: 0.25,
  /** Um gesto largado no meio sai em tantos segundos, sem pular de pose. */
  release: 0.4,
  /** Oferecendo as costas: desiste depois disto (s), ou com ela a mais disto (m) do ponto; acena a cada `beckonEvery` s. */
  offerTime: 15,
  offerLeave: 5,
  beckonEvery: 3.2,
  /** Achando água sozinho, quanto tempo (s) ele fica antes de ir (a cena do prato seco acontece aí). */
  refillDelay: 4.2,
  /** Pulo para trás (o giro dela perto): quanto dura (s) e a que passo (m/s). */
  dodgeTime: 0.3,
  dodgeSpeed: 3.4,
};

/** Os barulhos dele que viram som ou respingo no main (o Mogu não toca nada sozinho). */
export type MoguNoise = 'splash' | 'shake' | 'drip' | 'clack' | 'spout';
const cfg = moguConfig;

const STYLE: BipedStyle = { stride: 0.8, knee: 55, arms: 26, waddle: 5, elbow: 14 };
const QUERY_FLAGS = RAPIER.QueryFilterFlags.EXCLUDE_SENSORS | RAPIER.QueryFilterFlags.EXCLUDE_DYNAMIC;
const DOWN = { x: 0, y: -1, z: 0 };
const TAU = Math.PI * 2;
/** A que distância (m) dela ele aparece ao lado (`settleBeside`). */
const BESIDE = 1.4;
const DEG = Math.PI / 180;
const AXIS_X = new THREE.Vector3(1, 0, 0);
const AXIS_Z = new THREE.Vector3(0, 0, 1);
const qx = new THREE.Quaternion();
const qz = new THREE.Quaternion();

/**
 * follow: atrás da Nagi · refill: foi buscar água para o prato · jet: foi apagar algo com o jato ·
 * offer: foi para a água ao lado dela oferecer as costas (ela hesitou na água funda)
 */
export type MoguGoal = 'follow' | 'refill' | 'jet' | 'offer';

/** Como uma ordem foi recebida: ok · dry (prato sem água para isso) · far (montado, longe demais). */
export type OrderReply = 'ok' | 'dry' | 'far';

/** O que o Mogu sabe do mundo. */
export interface MoguWorld {
  /** Quanto de água tem acima do ponto (m). */
  waterDepth: (x: number, y: number, z: number) => number;
  /** Os círculos de luz (lanternas acesas) que ele evita ao andar. */
  lights?: () => readonly { x: number; z: number; radius: number }[];
  /** Água em que ele não leva ninguém nas costas (`WaterBody.noRide`: a água parada das dungeons). */
  noRide?: (x: number, z: number) => boolean;
}

function angleDiff(from: number, to: number): number {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

/**
 * O Mogu no mundo: anda atrás da Nagi, nada quando a água cobre, e leva no alto da cabeça o prato
 * d'água, que seca em terra e enche na água. Não fala com palavras: responde com gestos (`act`).
 * Não luta e não é obstáculo: a Nagi e a câmera passam por ele.
 */
export class Mogu {
  readonly object = new THREE.Group();
  readonly figure: Figure;
  readonly body: RAPIER.RigidBody;
  readonly collider: RAPIER.Collider;
  readonly velocity = new THREE.Vector3();
  /** Água no prato, de 0 a 1. */
  dish = 1;
  goal: MoguGoal = 'follow';
  swimming = false;
  grounded = false;
  facing = 0;
  /** Quantas vezes reapareceu atrás da Nagi por ter ficado para trás. */
  catchUps = 0;
  /** A Nagi está nas costas dele: quem guia é o jogador (`steer`), não o "seguir". */
  ridden = false;
  /** Montado, com a margem (ou água rasa) logo à frente de para onde o jogador manda. */
  atShore = false;

  private readonly cc: RAPIER.KinematicCharacterController;
  private readonly half = cfg.height / 2 - cfg.radius;
  private readonly prevPos = new THREE.Vector3();
  private readonly currPos = new THREE.Vector3();
  private readonly target = new THREE.Vector3();
  private readonly water = new THREE.Vector3();
  private readonly pose = restBipedPose();
  private readonly ignore: (c: RAPIER.Collider) => boolean;
  private prevFacing = 0;
  private moving = false;
  private stuck = 0;
  private detour = 0;
  private detourTime = 0;
  private searchWait = 0;
  /** Indo encher o prato: de quanto em quanto (s) reconfere se a água de lá ainda está lá (a maré baixa). */
  private waterCheck = 0;
  private depth = 0;
  private speed = 0;
  private swimBlend = 0;
  private lookYaw = 0;
  /** O gesto em andamento, há quanto tempo (s) e para onde ele se dirige (null = para a Nagi). */
  private acting: MoguAct | null = null;
  private actTime = 0;
  private actTarget: THREE.Vector3 | null = null;
  private readonly actPoint = new THREE.Vector3();
  private readonly gesture = restGesture();
  private called = 0;
  private lookUp = 0;
  private readonly rideWish = new THREE.Vector3();
  private rideSprint = false;
  private readonly nextPos = new THREE.Vector3();
  /** Para onde a ordem de jato aponta, e há quanto tempo (s) ele está nela. */
  private readonly jetTarget = new THREE.Vector3();
  private orderClock = 0;
  /** Jatos que saíram da boca neste passo (o alvo de cada um), para quem desenha e apaga. */
  private readonly shots: THREE.Vector3[] = [];
  /** Os barulhos deste passo (`takeNoises`). */
  private readonly noises: MoguNoise[] = [];
  /** Saindo de um gesto largado: quanto dele ainda aparece (1 = inteiro). */
  private release = 1;
  private releasing = false;
  /** O gesto que estava em andamento quando outro começou: some aos poucos, para não pular de pose. */
  private prevAct: MoguAct | null = null;
  private prevTime = 0;
  private prevMix = 1;
  private prevScale = 1;
  private readonly prevGesture = restGesture();
  private readonly mixed = restGesture();
  private waterIdle = 0;
  private dripClock = 0;
  private wasSwimming = false;
  /** Quanto ele está cabisbaixo (prato secando), suavizado, e o quanto a respiração já adiantou. */
  private wearyLevel = 0;
  private breath = 0;
  private offerClock = 0;
  private beckonClock = 0;
  private dodgeLeft = 0;
  /** Achou água com o prato secando: espera isto (s) antes de ir (cobre a cabeça, aponta para lá). */
  private refillDelay = 0;
  /** Montado: de tempos em tempos ele olha para trás, para ela. Quando é o próximo (s) e para que lado. */
  private lookBackClock = 7;
  private lookBackSide = 1;
  /** Montado, quanto ele está virando (rad/s), suavizado: ela se segura nas curvas. */
  turnRate = 0;
  private dodgeHeading = 0;
  /** A reverência de agora é a resposta a um kawauso: ele fica parado e derrama o prato inteiro. */
  private deepBow = false;

  /** `gltf`: o modelo; sem ele (nos testes) só o esqueleto. `nagi`: o colisor dela, que ele atravessa. */
  constructor(
    private readonly physics: Physics,
    private world: MoguWorld,
    at: THREE.Vector3,
    gltf: GLTF | null = null,
    nagi: RAPIER.Collider | null = null,
  ) {
    this.figure = gltf ? createFigure(gltf, MOGU_SKELETON) : referenceFigure(MOGU_SKELETON);
    this.object.add(this.figure.object);
    this.object.name = 'mogu';
    this.object.traverse((o) => {
      o.castShadow = true;
    });

    const rapier = physics.world;
    this.body = rapier.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased());
    // Sensor: ninguém esbarra nele, mas o controlador dele ainda esbarra no mundo
    this.collider = rapier.createCollider(RAPIER.ColliderDesc.capsule(this.half, cfg.radius).setSensor(true), this.body);
    this.ignore = (c) => c.handle !== nagi?.handle;
    this.cc = rapier.createCharacterController(0.02);
    this.cc.setUp({ x: 0, y: 1, z: 0 });
    this.cc.enableAutostep(0.3, 0.12, true);
    this.cc.enableSnapToGround(0.25);
    this.cc.setMaxSlopeClimbAngle(50 * DEG);
    this.cc.setMinSlopeSlideAngle(55 * DEG);
    this.place(at, 0);
  }

  /** Posição dos pés no último passo de física. */
  get feet(): THREE.Vector3 {
    return this.currPos;
  }

  /** Troca de mapa: o mundo é outro. */
  setWorld(world: MoguWorld): void {
    this.world = world;
    this.goal = 'follow';
  }

  /** Põe o Mogu de uma vez em `at` (os pés), virado para `facing`. */
  place(at: THREE.Vector3, facing = this.facing): void {
    this.body.setTranslation({ x: at.x, y: at.y + this.half + cfg.radius, z: at.z }, true);
    this.currPos.copy(at);
    this.prevPos.copy(at);
    this.velocity.set(0, 0, 0);
    this.speed = 0;
    this.facing = this.prevFacing = facing;
    this.moving = false;
    this.stuck = 0;
    this.detourTime = 0;
    this.depth = this.world.waterDepth(at.x, at.y, at.z);
    this.swimming = this.depth > cfg.swimIn;
    this.wasSwimming = this.swimming;
    this.swimBlend = this.swimming ? 1 : 0;
  }

  /** A fase da braçada (rad), para o som de quem nada. */
  get stroke(): number {
    return this.pose.stroke;
  }

  /** O gesto que ele está fazendo, se algum. */
  get act(): MoguAct | null {
    return this.acting;
  }

  /**
   * Começa um gesto (o anterior é largado). `target`: para onde ele se vira e aponta; sem ele,
   * para a Nagi. Andando ou nadando o gesto some sozinho: as pernas mandam.
   */
  play(act: MoguAct, target: { x: number; y: number; z: number } | null = null): void {
    if (this.acting) {
      this.prevAct = this.acting;
      this.prevTime = this.actTime;
      this.prevMix = 0;
      this.prevScale = this.release;
    }
    this.acting = act;
    this.deepBow = false;
    this.actTime = 0;
    this.release = 1;
    this.releasing = false;
    this.actTarget = target ? this.actPoint.set(target.x, target.y, target.z) : null;
  }

  /** A água em que ele vai encher o prato (indo para lá), se souber de uma. */
  get waterSpot(): THREE.Vector3 | null {
    return this.goal === 'refill' ? this.water : null;
  }

  /** Larga o gesto em andamento saindo dele suave (em `release` s), sem pular de pose. */
  endAct(): void {
    if (this.acting) this.releasing = true;
  }

  /**
   * Ela hesita diante da água funda: ele vai para a água logo à frente dela (onde dá para levá-la),
   * para ali, virado para ela, e acena. Devolve false se não há água funda bastante por perto.
   */
  offerRide(nagi: { x: number; y: number; z: number }, facing: number): boolean {
    if (this.ridden) return false;
    for (const ahead of [1.6, 2, 1.3]) {
      for (const side of [0, 0.7, -0.7, 1.3, -1.3]) {
        const x = nagi.x + Math.sin(facing) * ahead + Math.cos(facing) * side;
        const z = nagi.z + Math.cos(facing) * ahead - Math.sin(facing) * side;
        const floor = this.groundAt(x, z, nagi.y + 3, 10);
        if (floor === null || this.world.waterDepth(x, floor, z) < cfg.rideMinDepth || this.world.noRide?.(x, z)) continue;
        this.water.set(x, floor, z);
        this.goal = 'offer';
        this.offerClock = 0;
        this.beckonClock = cfg.beckonEvery - 0.4;
        this.called = 0;
        if (this.acting) this.endAct();
        return true;
      }
    }
    return false;
  }

  /** Pula para trás, para longe de `from` (o giro ou o mergulho dela perto). */
  dodge(from: { x: number; z: number }): void {
    if (this.ridden || this.swimming) return;
    const p = this.currPos;
    this.dodgeHeading = Math.atan2(p.x - from.x, p.z - from.z);
    this.dodgeLeft = cfg.dodgeTime;
  }

  /** Os barulhos desde a última chamada (respingos, estalos, esguichos); a lista é esvaziada. */
  takeNoises(): MoguNoise[] {
    return this.noises.splice(0);
  }

  /** A Nagi chamou: larga o que fazia e vem correndo até bem perto dela. */
  come(): void {
    this.called = cfg.callTime;
    this.goal = 'follow';
    this.searchWait = 8;
  }

  /**
   * Um kawauso se curvou para ele em `from`: se está livre (solto, fora d'água, sem outro gesto nem
   * ordem), vira de frente para o kawauso, para e responde com a reverência funda, que derrama o
   * prato inteiro (docs/design/mechanics.md). Devolve se respondeu.
   */
  answerBow(from: { x: number; y: number; z: number }): boolean {
    if (this.ridden || this.swimming || this.acting || this.goal !== 'follow' || this.dodgeLeft > 0) return false;
    const p = this.currPos;
    if (Math.hypot(from.x - p.x, from.z - p.z) > 0.05) this.facing = this.prevFacing = Math.atan2(from.x - p.x, from.z - p.z);
    this.play('bow', from);
    this.deepBow = true;
    return true;
  }

  /**
   * Quem quer saber quando o Mogu derrama o prato (onde e quanto saiu de fato): as balanças e os
   * recipientes dos sinos do templo (world/map-features.ts, `moguSpill`).
   */
  onSpill: ((at: THREE.Vector3, amount: number) => void) | null = null;

  /** Derrama parte do prato (a reverência faz isso). `pour`: falso no jato, que não é despejar. */
  spill(amount: number, pour = true): void {
    const before = this.dish;
    this.dish = Math.max(0, this.dish - amount);
    if (pour && before - this.dish > 1e-4) this.onSpill?.(this.feet, before - this.dish);
  }

  /** A Nagi subiu nas costas dele: larga o que fazia e passa a ir para onde o jogador manda. */
  mount(): void {
    this.lookBackClock = 4 + Math.random() * 3;
    this.ridden = true;
    this.goal = 'follow';
    this.acting = null;
    this.called = 0;
    this.rideWish.set(0, 0, 0);
  }

  /** Ela desceu: ele volta a segui-la. */
  unmount(): void {
    this.ridden = false;
    this.atShore = false;
    this.rideWish.set(0, 0, 0);
    this.moving = false;
  }

  /** Montado: para onde ir (no chão, comprimento de 0 a 1) e se com pressa. */
  steer(wish: THREE.Vector3, sprint: boolean): void {
    this.rideWish.copy(wish);
    this.rideSprint = sprint;
  }

  /**
   * Resgate: ele mergulha e aparece debaixo de (x, z), um pouco abaixo da linha em que boia na
   * superfície `surface`; a boia o traz para cima, com ela junto.
   */
  dive(x: number, z: number, surface: number, facing: number): void {
    this.place(new THREE.Vector3(x, surface - cfg.floatLine - 0.7, z), facing);
    this.acting = null;
  }

  /**
   * Ordem do jogador (comando contextual): apagar com o jato o que está em `target`. Ele vai até
   * perto, vira para o alvo e atira; a pé ou montado (montado, só se já estiver perto). Gasta
   * `jetCost` do prato, que precisa ter isso.
   */
  orderJet(target: { x: number; y: number; z: number }): OrderReply {
    if (this.dish < cfg.jetCost) return 'dry';
    this.jetTarget.set(target.x, target.y, target.z);
    if (this.ridden) {
      const p = this.currPos;
      if (Math.hypot(target.x - p.x, target.z - p.z) > cfg.jetReach + 1.5) return 'far';
      this.play('jet', this.jetTarget);
      return 'ok';
    }
    this.goal = 'jet';
    this.orderClock = 0;
    this.called = 0;
    this.acting = null;
    return 'ok';
  }

  /** Ordem do jogador: ir encher o prato na água em `point` (o chão debaixo dela). */
  orderRefill(point: { x: number; y: number; z: number }): OrderReply {
    if (!this.ridden) {
      this.water.set(point.x, point.y, point.z);
      this.goal = 'refill';
      this.refillDelay = 0;
      this.acting = null;
    }
    return 'ok';
  }

  /** Os jatos que saíram desde a última chamada (o alvo de cada um); a lista é esvaziada. */
  takeShots(): THREE.Vector3[] {
    return this.shots.splice(0);
  }

  /** De onde a água sai: a boca, um palmo à frente da cabeça. */
  mouth(out: THREE.Vector3): THREE.Vector3 {
    const p = this.currPos;
    const up = this.swimming ? 0.62 : 0.74;
    return out.set(p.x + Math.sin(this.facing) * 0.22, p.y + up, p.z + Math.cos(this.facing) * 0.22);
  }

  /** Onde os pés vão estar depois deste passo de física (com o movimento já decidido). */
  get nextFeet(): THREE.Vector3 {
    const t = this.body.nextTranslation();
    return this.nextPos.set(t.x, t.y - this.half - cfg.radius, t.z);
  }

  /** Antes do physics.step(): decide para onde ir e move a cápsula. `nagi`: os pés dela. */
  fixedUpdate(dt: number, nagi: THREE.Vector3, nagiFacing = 0): void {
    const p = this.currPos;
    this.depth = this.world.waterDepth(p.x, p.y, p.z);
    if (this.swimming ? this.depth < cfg.swimOut : this.depth > cfg.swimIn) this.swimming = !this.swimming;
    // Entrou na água: respingo; saiu para o seco: se sacode (se não estiver fazendo outra coisa)
    if (this.swimming !== this.wasSwimming) {
      this.wasSwimming = this.swimming;
      if (this.swimming) {
        this.noises.push('splash');
        if (this.acting && !WATER_ACTS.has(this.acting)) this.endAct();
      } else if (!this.ridden) {
        if (this.acting && WATER_ACTS.has(this.acting)) this.endAct();
        if (!this.acting) this.play('shake');
      }
    }

    // O prato: enche com ele na água, seca devagar em terra
    const wet = this.depth > 0.3;
    this.dish = THREE.MathUtils.clamp(this.dish + (wet ? dt / cfg.fill : -dt / cfg.drain), 0, 1);

    // O gesto anda no relógio da física; curvado até o fim, a água do prato escorre
    if (this.prevAct) {
      this.prevTime += dt;
      this.prevMix += dt / 0.25;
      if (this.prevMix >= 1) this.prevAct = null;
    }
    if (this.releasing) {
      this.release -= dt / cfg.release;
      if (this.release <= 0) {
        this.acting = null;
        this.releasing = false;
        this.release = 1;
      }
    }
    if (this.acting) {
      const before = this.actTime;
      this.actTime += dt;
      const crossed = (at: number): boolean => before < at && this.actTime >= at && !this.releasing;
      if (this.acting === 'snap' && crossed(SNAP_AT)) this.noises.push('clack');
      if (this.acting === 'spout' && crossed(SPOUT_AT) && this.swimming) this.noises.push('spout');
      if (this.acting === 'shake' && (crossed(0.2) || crossed(0.75))) this.noises.push('shake');
      if (this.acting === 'bow' && before < BOW_SPILL_AT && this.actTime >= BOW_SPILL_AT && this.speed < 0.3 && !this.swimming) this.spill(this.deepBow ? this.dish : cfg.bowSpill);
      if (this.acting === 'jet' && before < JET_FIRE_AT && this.actTime >= JET_FIRE_AT && this.dish >= cfg.jetCost - 1e-6) {
        this.spill(cfg.jetCost, false);
        this.shots.push(this.jetTarget.clone());
      }
      if (this.actTime >= GESTURE_TIME[this.acting]) {
        // Terminou o jato da ordem: volta para junto dela
        if (this.acting === 'jet' && this.goal === 'jet') this.goal = 'follow';
        this.acting = null;
      }
    }
    this.called = Math.max(0, this.called - dt);
    // Uma ordem que não deu para cumprir (alvo inalcançável) é largada
    if (this.goal === 'jet' && (this.orderClock += dt) > cfg.orderTime) {
      this.goal = 'follow';
      if (this.acting === 'jet') this.acting = null;
    }

    // Para onde, e a que passo: montado manda o jogador; senão, ele segue a Nagi
    let heading: number;
    let wanted: number;
    if (this.ridden) {
      [heading, wanted] = this.rideIntent(p);
    } else {
      const away = Math.hypot(nagi.x - p.x, nagi.z - p.z);
      if (away > cfg.lost || this.stuck > 6 || p.y < nagi.y - 40) {
        this.catchUp(nagi, nagiFacing);
        return;
      }
      this.chooseGoal(dt, nagi, away);
      [heading, wanted] = this.followIntent(p, nagi, wet);
      // Respondendo à reverência de um kawauso, fica parado até o fim
      if (this.deepBow && this.acting === 'bow') wanted = 0;
    }
    this.speed += (wanted - this.speed) * (1 - Math.exp(-dt * 6));
    // Sentado, levanta quando precisa andar
    if (this.acting === 'sit' && wanted > 0.3) this.endAct();
    // Parado na água, à toa: boia de costas, ou solta um esguicho
    const idleSwim = this.swimming && !this.ridden && this.goal === 'follow' && wanted < 0.15 && !this.acting;
    this.waterIdle = idleSwim ? this.waterIdle + dt : 0;
    if (this.waterIdle > cfg.waterIdle) {
      this.waterIdle = 0;
      this.play(Math.random() < 0.35 ? 'spout' : 'floatBack');
    }
    // Correndo com o prato cheio, a água pinga da cabeça
    if (!this.swimming && this.speed > cfg.walkSpeed * 1.5 && this.dish > cfg.sloshFrom) {
      this.dripClock += dt;
      if (this.dripClock > 0.28) {
        this.dripClock = 0;
        this.noises.push('drip');
      }
    } else this.dripClock = 0;

    // Travou em alguma coisa: tenta contornar por um lado, depois pelo outro
    if (this.detourTime > 0 && !this.ridden) {
      this.detourTime -= dt;
      heading += this.detour;
    }
    const facingBefore = this.facing;
    if (this.speed > 0.05) {
      const turn = angleDiff(this.facing, heading);
      this.prevFacing = this.facing;
      this.facing += THREE.MathUtils.clamp(turn * (1 - Math.exp(-dt * 9)), -7 * dt, 7 * dt);
    } else if (this.ridden) {
      this.prevFacing = this.facing;
    } else {
      this.prevFacing = this.facing;
      // Parado de costas para ela: vira o corpo; o resto fica por conta da cabeça.
      // Num gesto dirigido a alguém (reverência, apontar), vira de frente para quem é
      const facing = this.acting !== null && FACING_ACTS.has(this.acting);
      const to = facing && this.actTarget ? this.actTarget : nagi;
      const turn = angleDiff(this.facing, Math.atan2(to.x - p.x, to.z - p.z));
      if (Math.abs(turn) > (facing ? 6 : 70) * DEG) this.facing += THREE.MathUtils.clamp(turn, -(facing ? 5 : 2.5) * dt, (facing ? 5 : 2.5) * dt);
    }
    this.turnRate += (angleDiff(facingBefore, this.facing) / dt - this.turnRate) * (1 - Math.exp(-dt * 6));
    this.velocity.x = Math.sin(this.facing) * this.speed;
    this.velocity.z = Math.cos(this.facing) * this.speed;
    // Pulo para trás: por um instante ele recua para longe dela, sem virar o corpo
    if (this.dodgeLeft > 0) {
      this.dodgeLeft -= dt;
      this.velocity.x = Math.sin(this.dodgeHeading) * cfg.dodgeSpeed;
      this.velocity.z = Math.cos(this.dodgeHeading) * cfg.dodgeSpeed;
    }

    // Na vertical: boia com a linha d'água na altura certa, ou cai
    const line = this.ridden ? cfg.rideFloat : cfg.floatLine;
    const floating = this.depth > line - 0.04;
    if (floating) this.velocity.y = THREE.MathUtils.clamp((this.depth - line) * 5, -1.2, 1.5);
    else this.velocity.y = this.grounded ? 0 : Math.max(this.velocity.y - cfg.gravity * dt, -30);

    const desired = { x: this.velocity.x * dt, y: this.velocity.y * dt, z: this.velocity.z * dt };
    this.cc.computeColliderMovement(this.collider, desired, QUERY_FLAGS, undefined, this.ignore);
    const moved = this.cc.computedMovement();
    this.grounded = this.cc.computedGrounded();
    const t = this.body.translation();
    this.body.setNextKinematicTranslation({ x: t.x + moved.x, y: t.y + moved.y, z: t.z + moved.z });

    // Quis andar e não saiu do lugar
    const made = Math.hypot(moved.x, moved.z);
    const meant = Math.hypot(desired.x, desired.z);
    if (meant > 0.005 && made < meant * 0.35 && !this.ridden) {
      this.stuck += dt;
      if (this.detourTime <= 0 && this.stuck > 0.25) {
        this.detour = (this.detour > 0 ? -1 : 1) * 75 * DEG;
        this.detourTime = 0.9;
      }
    } else if (this.detourTime <= 0) {
      this.stuck = Math.max(0, this.stuck - dt * 2);
    }
  }

  /** Depois do physics.step(): guarda a posição para interpolar. */
  postPhysics(): void {
    this.prevPos.copy(this.currPos);
    const t = this.body.translation();
    this.currPos.set(t.x, t.y - this.half - cfg.radius, t.z);
  }

  /** Todo frame: o visual entre os dois últimos passos, e a pose. `nagi`: onde ela está na tela. */
  render(alpha: number, frameDt: number, time: number, nagi: THREE.Vector3): void {
    const o = this.object;
    o.position.lerpVectors(this.prevPos, this.currPos, alpha);
    o.rotation.y = this.prevFacing + angleDiff(this.prevFacing, this.facing) * alpha;

    const pose = this.pose;
    const k = 1 - Math.exp(-frameDt * 7);
    this.swimBlend += ((this.swimming ? 1 : 0) - this.swimBlend) * (1 - Math.exp(-frameDt * 4));
    const s = this.swimBlend * this.swimBlend * (3 - 2 * this.swimBlend);
    // Quanto mais depressa, mais comprido o passo: correndo, ele não vira um borrão de perninhas
    const stride = STYLE.stride + 0.22 * this.speed;
    pose.phase = (pose.phase + (this.speed * frameDt * TAU) / stride) % TAU;
    pose.move += (Math.min(1, this.speed / cfg.walkSpeed) - pose.move) * k;
    pose.swim = s;
    pose.stroke = (pose.stroke + frameDt * (2.4 + 1.6 * this.speed)) % TAU;
    // Com o prato secando, a respiração fica rápida (a fase anda mais depressa, sem pular)
    const weary = THREE.MathUtils.clamp((cfg.weary - this.dish) / cfg.weary, 0, 1) * (1 - s);
    this.wearyLevel += (weary - this.wearyLevel) * k;
    this.breath += frameDt * 1.6 * this.wearyLevel;
    pose.time = time + this.breath;

    // A cabeça acompanha a Nagi; montado, ela está nas costas dele: ele olha para a frente e, de
    // tempos em tempos, por cima do ombro, para ela
    let lookTo: number;
    if (this.ridden) {
      this.lookBackClock -= frameDt;
      if (this.lookBackClock < -1.2) {
        this.lookBackClock = 6 + Math.random() * 4;
        this.lookBackSide = Math.random() < 0.5 ? -1 : 1;
      }
      lookTo = this.lookBackClock < 0 ? 70 * this.lookBackSide : 0;
    } else {
      const to = angleDiff(o.rotation.y, Math.atan2(nagi.x - o.position.x, nagi.z - o.position.z));
      const near = Math.hypot(nagi.x - o.position.x, nagi.z - o.position.z) < 12;
      lookTo = near ? THREE.MathUtils.clamp(to / DEG, -65, 65) : 0;
    }
    this.lookYaw += (lookTo - this.lookYaw) * (1 - Math.exp(-frameDt * 5));
    const near = !this.ridden && Math.hypot(nagi.x - o.position.x, nagi.z - o.position.z) < 12;
    // O gesto: some com ele andando ou nadando, para não brigar com as pernas e as braçadas
    let g = this.acting ? sampleGesture(this.acting, this.actTime, this.gesture) : sampleGesture('nod', -1, this.gesture);
    if (this.prevAct) {
      // O gesto anterior sai enquanto o novo entra
      const before = sampleGesture(this.prevAct, this.prevTime, this.prevGesture);
      const t = this.prevMix * this.prevMix * (3 - 2 * this.prevMix);
      g = mixGesture(before, g, 1 - (1 - t) * this.prevScale, this.mixed);
    }
    const fade = (1 - pose.move) * (this.acting && SWIM_ACTS.has(this.acting) ? 1 : 1 - s) * this.release;
    let yaw = this.lookYaw + (g.headYaw - this.lookYaw) * g.look * fade;
    if (this.actTarget && g.toTarget > 0) {
      const aim = angleDiff(o.rotation.y, Math.atan2(this.actTarget.x - o.position.x, this.actTarget.z - o.position.z));
      yaw += (THREE.MathUtils.clamp(aim / DEG, -75, 75) - yaw) * g.toTarget * fade;
    }
    pose.headYaw = yaw;
    // Ela é alta: de perto ele olha para cima
    this.lookUp += ((near && !this.swimming ? -14 : 0) - this.lookUp) * k;
    // Cabisbaixo com o prato secando
    pose.headPitch = this.lookUp * (1 - this.wearyLevel) + 14 * this.wearyLevel + g.headPitch * fade;
    pose.bow = g.bow * fade + 0.1 * this.wearyLevel;
    pose.sit = g.sit * fade;
    poseBiped(this.figure, { ...STYLE, stride }, pose);
    if (fade > 0.001 && this.acting) {
      const b = this.figure.bones;
      b.upperArm_L.quaternion.premultiply(qz.setFromAxisAngle(AXIS_Z, g.armL[1] * fade * DEG).multiply(qx.setFromAxisAngle(AXIS_X, g.armL[0] * fade * DEG)));
      b.upperArm_R.quaternion.premultiply(qz.setFromAxisAngle(AXIS_Z, g.armR[1] * fade * DEG).multiply(qx.setFromAxisAngle(AXIS_X, g.armR[0] * fade * DEG)));
      b.forearm_L.quaternion.multiply(qx.setFromAxisAngle(AXIS_X, g.foreL * fade * DEG));
      b.forearm_R.quaternion.multiply(qx.setFromAxisAngle(AXIS_X, g.foreR * fade * DEG));
      b.spine.quaternion.multiply(qx.setFromAxisAngle(AXIS_X, g.lean * fade * DEG));
      b.head.quaternion.premultiply(qz.setFromAxisAngle(AXIS_Z, g.headRoll * fade * DEG));
    }

    // Nadando o corpo deita, girando em torno do peito, e sobe e desce com a braçada
    const fig = this.figure.object;
    const pivot = this.figure.rest.hips.y + 0.14;
    // De costas na água: o corpo gira para trás, a barriga para cima
    const back = g.back * s * this.release;
    const pitch = s * (62 - 132 * back) * DEG;
    fig.rotation.x = pitch;
    fig.rotation.z = g.shake * fade * DEG;
    fig.position.set(0, pivot - pivot * Math.cos(pitch) + s * 0.02 * Math.sin(pose.stroke) + g.hop * (1 - pose.move), -pivot * Math.sin(pitch) * 0.5);

    // A água do prato: o disco encolhe conforme seca, e some com o prato vazio
    const dish = this.figure.bones.dish;
    const level = this.dish < 0.02 ? 0 : 0.45 + 0.55 * this.dish;
    dish.scale.set(level, level > 0 ? 1 : 0, level);
  }

  /** Tira o Mogu do mundo. */
  dispose(): void {
    this.object.removeFromParent();
    this.physics.world.removeCharacterController(this.cc);
    this.physics.world.removeRigidBody(this.body);
  }

  /** Seguindo a Nagi (ou indo encher o prato): para onde virar e a que velocidade. */
  private followIntent(p: THREE.Vector3, nagi: THREE.Vector3, wet: boolean): [number, number] {
    if (this.goal === 'jet') return this.jetIntent(p);
    if (this.goal === 'offer') return this.offerIntent(p);
    // Achou água: um instante parado antes de ir (ele mostra a ela para onde vai)
    if (this.goal === 'refill' && this.refillDelay > 0) return [this.facing, 0];
    const goal = this.goal === 'refill' ? this.water : nagi;
    this.target.set(goal.x - p.x, 0, goal.z - p.z);
    const dist = this.target.length();
    // Chamado, ele para mais perto dela e não espera ela se afastar para sair do lugar
    const near = this.called > 0 ? cfg.callNear : cfg.near;
    const far = this.called > 0 ? cfg.callNear + 0.3 : cfg.far;
    if (this.goal === 'refill') this.moving = true;
    else if (this.moving ? dist < near : dist > far) {
      this.moving = !this.moving;
      if (!this.moving) this.called = 0;
    }
    let wanted = 0;
    if (this.moving && dist > 0.05) {
      wanted = this.swimming ? cfg.swimSpeed : dist > cfg.hurry ? cfg.runSpeed : THREE.MathUtils.mapLinear(dist, cfg.near, cfg.hurry, cfg.walkSpeed, cfg.runSpeed * 0.7);
      wanted = Math.max(wanted, cfg.walkSpeed);
      if (this.called > 0 && !this.swimming && dist > 2.5) wanted = cfg.runSpeed;
      // Prato seco: fraco. Na água ele é ele mesmo de novo.
      if (!wet && this.dish < 0.05) wanted *= cfg.drySlow;
    }
    let heading = dist > 0.05 ? Math.atan2(this.target.x, this.target.z) : this.facing;
    // A luz das lanternas: contorna os círculos acesos (de lado, para o lado em que ela está); dentro
    // de um, sai dele. Com ela parada dentro da luz, ele espera na borda.
    const away = this.lightPush(p);
    if (away) {
      if (wanted > 0) {
        const gx = Math.sin(heading);
        const gz = Math.cos(heading);
        let tx = -away.z;
        let tz = away.x;
        if (tx * gx + tz * gz < 0) [tx, tz] = [-tx, -tz];
        if (this.inLight(goal)) wanted = 0;
        else heading = Math.atan2(gx + (away.x + tx) * 1.2, gz + (away.z + tz) * 1.2);
      } else if (away.inside) {
        wanted = cfg.walkSpeed;
        heading = Math.atan2(away.x, away.z);
      }
    }
    return [heading, wanted];
  }

  /**
   * O empurrão dos círculos de luz perto dele: direção para fora (somada, mais forte quanto mais
   * dentro) e se ele já está dentro de algum. Null longe de toda luz.
   */
  private lightPush(p: THREE.Vector3): { x: number; z: number; inside: boolean } | null {
    const lights = this.world.lights?.();
    if (!lights?.length) return null;
    let x = 0;
    let z = 0;
    let inside = false;
    for (const l of lights) {
      const dx = p.x - l.x;
      const dz = p.z - l.z;
      const d = Math.hypot(dx, dz);
      const edge = l.radius + cfg.lightMargin;
      if (d >= edge || d < 1e-4) continue;
      const k = (edge - d) / cfg.lightMargin;
      x += (dx / d) * k;
      z += (dz / d) * k;
      if (d < l.radius) inside = true;
    }
    return x || z ? { x, z, inside } : null;
  }

  /** O ponto está dentro de algum círculo de luz? */
  private inLight(at: { x: number; z: number }): boolean {
    return (this.world.lights?.() ?? []).some((l) => Math.hypot(at.x - l.x, at.z - l.z) < l.radius);
  }

  /** Ordem de jato: vai até `jetReach` do alvo, para de frente para ele e atira. */
  private jetIntent(p: THREE.Vector3): [number, number] {
    const t = this.jetTarget;
    this.target.set(t.x - p.x, 0, t.z - p.z);
    const dist = this.target.length();
    const heading = dist > 0.05 ? Math.atan2(this.target.x, this.target.z) : this.facing;
    if (dist <= cfg.jetReach + 0.3) {
      // Chegou: o gesto vira o corpo para o alvo e solta o jato no meio dele
      if (this.acting !== 'jet') this.play('jet', t);
      return [heading, 0];
    }
    return [heading, this.swimming ? cfg.swimSpeed : dist > 6 ? cfg.runSpeed : cfg.walkSpeed * 1.4];
  }

  /**
   * Montado: vai para onde o jogador manda, nadando. Não sai da água funda com ela nas costas: com
   * a margem logo à frente ele para (`atShore`), e quem decide descer é o Ride.
   */
  private rideIntent(p: THREE.Vector3): [number, number] {
    const w = this.rideWish;
    const amount = Math.min(1, Math.hypot(w.x, w.z));
    this.atShore = false;
    if (amount < 0.1) return [this.facing, 0];
    const heading = Math.atan2(w.x, w.z);
    const ax = p.x + Math.sin(heading) * 0.9;
    const az = p.z + Math.cos(heading) * 0.9;
    const floor = this.groundAt(ax, az, p.y + 3, 8);
    if (floor === null || this.world.waterDepth(ax, floor, az) < cfg.rideMinDepth) {
      // Para de vez: ir devagar até a margem o poria na água rasa, já sem boiar
      this.atShore = true;
      this.speed = Math.min(this.speed, 0.3);
      return [heading, 0];
    }
    return [heading, amount * (this.rideSprint ? cfg.rideSprint : cfg.rideSpeed)];
  }

  /** Prato quase seco e água por perto: vai encher, e volta quando encheu. */
  /** Oferecendo as costas: nada até o ponto na água ao lado dela, para e acena de tempos em tempos. */
  private offerIntent(p: THREE.Vector3): [number, number] {
    const dx = this.water.x - p.x;
    const dz = this.water.z - p.z;
    const dist = Math.hypot(dx, dz);
    if (dist > 0.4) return [Math.atan2(dx, dz), this.swimming ? cfg.swimSpeed : cfg.runSpeed * 0.7];
    return [this.facing, 0];
  }

  private chooseGoal(dt: number, nagi: THREE.Vector3, away: number): void {
    if (this.goal === 'jet') return;
    if (this.goal === 'offer') {
      // Ela foi embora, ou demorou demais: volta a segui-la. Parado no lugar, acena
      this.offerClock += dt;
      const there = Math.hypot(this.water.x - this.currPos.x, this.water.z - this.currPos.z) < 0.6;
      if (there && this.swimming && (this.beckonClock += dt) >= cfg.beckonEvery) {
        this.beckonClock = 0;
        this.play('beckon');
      }
      if (this.offerClock > cfg.offerTime || Math.hypot(nagi.x - this.water.x, nagi.z - this.water.z) > cfg.offerLeave) this.goal = 'follow';
      return;
    }
    if (this.goal === 'refill') {
      this.refillDelay = Math.max(0, this.refillDelay - dt);
      // Encheu, ou ela foi embora: volta para junto dela
      if (this.dish >= 0.999 || away > cfg.reach + 8) {
        this.goal = 'follow';
        this.searchWait = this.dish >= 0.999 ? 0 : 20;
        return;
      }
      // A maré baixou e a água de lá secou antes de ele chegar: procura outra (ou desiste)
      if (this.depth <= 0.3 && (this.waterCheck -= dt) <= 0) {
        this.waterCheck = 1;
        if (this.world.waterDepth(this.water.x, this.water.y, this.water.z) < 0.3 && !this.findWater(nagi)) {
          this.goal = 'follow';
          this.searchWait = 4;
        }
      }
      return;
    }
    this.searchWait -= dt;
    if (this.dish > cfg.thirsty || this.depth > 0.3 || this.searchWait > 0) return;
    this.searchWait = 4;
    if (this.findWater(nagi)) {
      this.goal = 'refill';
      this.refillDelay = cfg.refillDelay;
    }
  }

  /** Procura em volta a água mais próxima em que dá para molhar o prato; o ponto fica em `water`. */
  private findWater(nagi: THREE.Vector3): boolean {
    const p = this.currPos;
    for (let r = 3; r <= cfg.reach; r += 2.5) {
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * TAU + r;
        const x = p.x + Math.sin(a) * r;
        const z = p.z + Math.cos(a) * r;
        if (Math.hypot(x - nagi.x, z - nagi.z) > cfg.reach) continue;
        const y = this.groundAt(x, z, p.y + 12, 40);
        if (y === null || this.world.waterDepth(x, y, z) < 0.5) continue;
        this.water.set(x, y, z);
        return true;
      }
    }
    return false;
  }

  /** Ficou para trás ou preso: reaparece uns passos atrás da Nagi, fora da vista de quem joga. */
  private catchUp(nagi: THREE.Vector3, nagiFacing: number): void {
    for (const [back, side] of [[5, 0], [4, 2.5], [4, -2.5], [2.5, 0], [0.8, 0]]) {
      const x = nagi.x - Math.sin(nagiFacing) * back + Math.cos(nagiFacing) * side;
      const z = nagi.z - Math.cos(nagiFacing) * back - Math.sin(nagiFacing) * side;
      // De perto da altura dela para baixo: assim ele não vai parar em cima de um telhado
      const y = this.groundAt(x, z, nagi.y + 1.4, 5);
      if (y === null) continue;
      const depth = this.world.waterDepth(x, y, z);
      this.target.set(x, depth > cfg.floatLine ? y + depth - cfg.floatLine : y + 0.03, z);
      this.place(this.target, Math.atan2(nagi.x - x, nagi.z - z));
      this.goal = 'follow';
      this.catchUps++;
      return;
    }
    this.stuck = 0;
  }

  /** O chão em (x, z), olhando de `fromY` para baixo (null se não achar em `reach` metros). */
  groundAt(x: number, z: number, fromY: number, reach: number): number | null {
    // Ele mesmo não é chão (o raio pode sair de onde ele está)
    const hit = this.physics.world.castRay(new RAPIER.Ray({ x, y: fromY, z }, DOWN), reach, true, QUERY_FLAGS, undefined, undefined, this.body);
    return hit ? fromY - hit.timeOfImpact : null;
  }

  /**
   * Põe ele ao lado dela (à direita, à esquerda ou atrás): o primeiro lugar com chão perto da altura
   * dela, sem parede entre os dois e fora d'água. False se não achou nenhum (ele fica onde está).
   * Os raios só enxergam o mapa depois de um passo da física.
   */
  settleBeside(nagi: THREE.Vector3, facing: number): boolean {
    const sides: [number, number][] = [
      [Math.cos(facing), -Math.sin(facing)],
      [-Math.cos(facing), Math.sin(facing)],
      [-Math.sin(facing), -Math.cos(facing)],
    ];
    for (const [sx, sz] of sides) {
      const x = nagi.x + sx * BESIDE;
      const z = nagi.z + sz * BESIDE;
      const y = this.groundAt(x, z, nagi.y + 1.4, 3);
      if (y === null || Math.abs(y - nagi.y) > 0.8 || this.world.waterDepth(x, y, z) > 0.3) continue;
      if (this.wallBetween(nagi, x, z)) continue;
      this.place(this.target.set(x, y + 0.03, z), facing);
      return true;
    }
    return false;
  }

  /** Há algo sólido (parede, cerca) entre ela e (x, z), na altura da cintura? */
  private wallBetween(nagi: THREE.Vector3, x: number, z: number): boolean {
    const dx = x - nagi.x;
    const dz = z - nagi.z;
    const d = Math.hypot(dx, dz);
    if (d < 1e-6) return false;
    // O raio sai de fora do corpo dela, para não bater nela mesma
    const start = 0.45;
    const origin = { x: nagi.x + (dx / d) * start, y: nagi.y + 0.6, z: nagi.z + (dz / d) * start };
    const hit = this.physics.world.castRay(new RAPIER.Ray(origin, { x: dx / d, y: 0, z: dz / d }), d - start + cfg.radius, true, QUERY_FLAGS, undefined, undefined, this.body);
    return hit !== null;
  }
}
