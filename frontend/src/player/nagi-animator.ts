import * as THREE from 'three';
import { noise } from '../core/noise';
import { playerConfig as cfg } from '../data/config';
import {
  ATTACK_CLIPS,
  HELD_OVERLAYS,
  NAGI_OVERLAYS,
  SEATED_CUES,
  SEATED_GESTURES,
  STAND_CUES,
  STAND_GESTURES,
  createNagiClips,
  createNagiOverlays,
  strideOf,
  type NagiClipName,
  type NagiOverlay,
  type SeatedGesture,
  type StandGesture,
} from './nagi-clips';
import type { NagiModel } from './nagi-model';
import type { PlayerState } from './player-controller';

/** O que o animador precisa saber do personagem (o PlayerController satisfaz isto). */
export interface AnimationInput {
  readonly state: PlayerState;
  readonly grounded: boolean;
  readonly crouching: boolean;
  readonly velocity: THREE.Vector3;
  readonly facing: number;
  /** Yaw já interpolado para o frame de render. */
  readonly visualFacing: number;
  readonly landImpact: number;
  readonly jumpCount: number;
  readonly airborneTime: number;
  readonly shimmyVelocity: number;
  readonly climbProgress: number;
  readonly rollProgress: number;
  readonly attackIndex: number;
  readonly attackProgress: number;
  /** O clipe do golpe em curso (sem ele, o do passo `attackIndex` do combo). */
  readonly attackClip?: NagiClipName;
  readonly flipProgress: number;
  /** Para onde o comando aponta (yaw); null sem comando. A cabeça antecipa a curva por ele. */
  readonly heading?: number | null;
  /** Rampa sob os pés na direção do movimento (subida por metro). */
  readonly groundSlope?: number;
  /** Água acima dos pés (m). */
  readonly waterDepth?: number;
  /** Empurrando contra uma parede: a normal dela (aponta para a Nagi). */
  readonly wallPush?: { readonly x: number; readonly z: number } | null;
  /** Quantas vezes ela bateu numa parede correndo. */
  readonly wallBumps?: number;
  /** De guarda (mira travada, sem correr): anda de lado e de costas encarando o alvo. */
  readonly guarding?: boolean;
  /** A Guarda levantada (aparo ou bloqueio, player/guard.ts): lâmina atravessada à frente. */
  readonly guardRaised?: boolean;
  /** Guarda quebrada: atordoada, braços abertos. */
  readonly guardBroken?: boolean;
  /**
   * Contadores da guarda (sobem a cada evento; o animador toca o pulso quando mudam): aparos,
   * golpes bloqueados, quebras e esquivas perfeitas.
   */
  readonly guardEvents?: { readonly parries: number; readonly blocks: number; readonly breaks: number; readonly perfects: number };
}

export type AnimGroup = 'ground' | 'crouch' | 'air' | 'land' | 'roll' | 'attack' | 'hang' | 'climb';
const GROUPS: AnimGroup[] = ['ground', 'crouch', 'air', 'land', 'roll', 'attack', 'hang', 'climb'];
/** Altura (m) do centro do corpo: o eixo do mortal. */
const FLIP_PIVOT = 0.85;

/** Tempo (s) do fade para entrar em cada grupo, e para sair dele. */
const FADE_IN: Record<AnimGroup, number> = { ground: 0.2, crouch: 0.24, air: 0.12, land: 0.08, roll: 0.13, attack: 0.09, hang: 0.1, climb: 0.06 };
const FADE_OUT: Record<AnimGroup, number> = { ground: 0.14, crouch: 0.24, air: 0.12, land: 0.22, roll: 0.22, attack: 0.22, hang: 0.12, climb: 0.2 };

/** Segundos do fade de entrada e de saída de um gesto sentada. */
const GESTURE_FADE = 0.3;

/** Segundos para a mão fechar no item, ou abrir. */
const FIST_TIME = 0.1;

/** Segundos do fade de um gesto em pé, e a velocidade (m/s) a partir da qual andar o interrompe. */
const STAND_FADE = 0.22;
const STAND_BREAK = 0.6;
/** Até onde a cabeça vira (rad) e baixa para olhar o companheiro, e a altura dos olhos dela (m). */
const LOOK_YAW = 62 * (Math.PI / 180);
const LOOK_DOWN = 0.5;
const EYES = 1.62;

/**
 * Segundos para uma camada mantida subir até o peso pedido, e para descer. A Guarda sobe depressa
 * (o aparo é nos primeiros 0,18 s), mas não num quadro só: seriam mais de 30° por quadro nos braços.
 */
const HELD_FADE: Partial<Record<NagiOverlay, [number, number]>> = { guard: [0.12, 0.15] };
const HELD_FADE_DEFAULT = 0.35;

/** Fôlego: segundos de corrida até ele acabar, segundos parada até voltar, e o quanto cada pulo gasta. */
const BREATH_FILL = 14;
const BREATH_REST = 12;
const BREATH_JUMP = 0.03;

/** Queda (m/s) a partir da qual a aterrissagem aparece, e a que dá a aterrissagem inteira. */
const LAND_MIN = 6;
const LAND_FULL = 14;

/** Metros por ciclo ao andar de lado pendurada. */
const STRIDE_SHIMMY = 1.2;
/** Filtro (1/s) da aceleração usada na inclinação do corpo. */
const ACCEL_FILTER = 10;

type GaitClip = 'walk' | 'jog' | 'run' | 'crouchWalk' | 'strafeL';

/**
 * Máquina de estados da animação. Em vez de trocar clipes de uma vez, cada grupo (chão, agachada,
 * ar, aterrissagem, pendurada, subindo) tem um peso que sobe e desce com fade; dentro do grupo,
 * clipes se misturam pela velocidade (parada → andar → correr). A soma dos pesos é sempre 1,
 * então nenhuma troca "estala".
 * A velocidade de cada passada vem da distância que o pé realmente cobre no chão (medida nos
 * próprios clipes), para o pé não deslizar.
 * Por cima, camadas procedurais: inclinar nas curvas, inclinar ao arrancar e frear, olhar em volta.
 */
export class NagiAnimator {
  readonly mixer: THREE.AnimationMixer;
  group: AnimGroup = 'ground';
  /** Pesos finais dos grupos (com easing, somando 1). */
  readonly groupWeight: Record<AnimGroup, number> = { ground: 1, crouch: 0, air: 0, land: 0, roll: 0, attack: 0, hang: 0, climb: 0 };
  /** Quanto de cada freada está na pose agora (0 a 1): a poeira da derrapagem lê daqui. */
  readonly stopping = { brake: 0, skid: 0, pushOff: 0 };
  /** Passinhos dados ao girar parada (conta sempre; para efeitos e testes). */
  turnSteps = 0;
  /** Fôlego gasto (0 a 1): sobe correndo e pulando, volta parada. Ofegante a partir de ~1/3. */
  breath = 0;
  /** Metros percorridos por ciclo (dois passos) em cada passada, medidos nos clipes. */
  readonly stride: Record<GaitClip, number>;
  /** Rampas lineares de cada grupo, antes do easing. */
  private readonly groupRamp: Record<AnimGroup, number> = { ground: 1, crouch: 0, air: 0, land: 0, roll: 0, attack: 0, hang: 0, climb: 0 };
  /** Peso de cada golpe dentro do grupo de ataque (a troca entre golpes também tem fade). */
  private readonly attackRamp: number[] = ATTACK_CLIPS.map((_, i) => (i === 0 ? 1 : 0));
  /** Quanto cada mão está fechada (rampa linear, 0 a 1). */
  private fistR = 0;
  private fistL = 0;
  /** Ângulo do mortal (rad, 0 a 2π). */
  private flipAngle = 0;

  private readonly actions: Record<NagiClipName, THREE.AnimationAction>;
  /** Velocidades suavizadas: a física muda em 1 ou 2 quadros, a pose não pode. */
  private animSpeed = 0;
  private animShimmy = 0;
  private landTimer = 0;
  /** 0 a 1: quanto da pose de aterrissagem entra (pela força da queda). */
  private landAmount = 0;
  /** 0 = aterrissou parada, 1 = aterrissou em movimento. */
  private landMoving = 0;
  private launchTimer = 0;
  private lastJumpCount = 0;
  private bank = 0;
  private pitch = 0;
  private forwardSpeed = 0;
  /** De guarda: quanto do andar é de lado (0 a 1) e para que lado (-1 direita, 1 esquerda), suavizados. */
  private sideBlend = 0;
  private sideLR = 1;
  /** De guarda, andando para trás: a passada toca ao contrário (1 ou -1, suavizado no sinal). */
  private gaitSign = 1;
  /** Freadas: quanto de cada pose está entrando (rampa linear, antes do easing). */
  private brakeRamp = 0;
  private skidRamp = 0;
  private pushRamp = 0;
  private brakeKind: 'brake' | 'skid' | null = null;
  /** A cabeça adiantada na curva (rad) e o giro parada acumulado desde o último passinho. */
  private leadYaw = 0;
  /** A parte da inclinação que vem da rampa (rad; negativa descendo: a cabeça olha o chão). */
  private slopeLean = 0;
  private turnAccum = 0;
  private turnFacing: number | null = null;
  private turnIdle = 0;
  private turnFoot: 'L' | 'R' = 'L';
  private prevFacing: number | null = null;
  private time = 0;
  /** Sentada no chão (tela de início): cobre a máquina de estados enquanto dura. */
  private seat: 'none' | 'sitting' | 'rising' = 'none';
  /** Peso da camada de sentar (0 a 1) e, dentro dela, quanto já é o clipe de levantar. */
  private seatWeight = 0;
  private riseBlend = 0;
  /** Gesto que ela está fazendo sentada (conferir a lâmina, amolar...) e quanto dele já entrou. */
  private gesture: SeatedGesture | null = null;
  private gestureBlend = 0;
  /** Quanto sobra para os clipes normais enquanto a camada de sentar está por cima. */
  private bodyScale = 1;
  /** A lâmina está na mão por causa de um gesto sentada. */
  private seatedBlade = false;
  /** Gesto em pé (reverência, chamado, acender...) e quanto dele já entrou. */
  private stand: StandGesture | null = null;
  private standBlend = 0;
  /** A deixa do gesto em pé já saiu (ou ele não tem). */
  private standCued = true;
  /** Deixas que saíram e ainda não foram lidas (`takeCues`). */
  private readonly cues: StandGesture[] = [];
  /** Camadas aditivas (por cima de qualquer pose) e quais estão tocando uma vez. */
  private readonly overlays: Record<NagiOverlay, THREE.AnimationAction>;
  private readonly pulsing = new Set<NagiOverlay>();
  private readonly pulseWeight: Partial<Record<NagiOverlay, number>> = {};
  private lastWallBumps = 0;
  /** Camadas mantidas: o peso pedido pelo jogo e o peso atual (que vai até ele aos poucos). */
  private readonly heldTarget: Partial<Record<NagiOverlay, number>> = {};
  private readonly heldLevel: Partial<Record<NagiOverlay, number>> = {};
  /** Os contadores da guarda vistos no quadro anterior (null antes do primeiro: não toca nada ao começar). */
  private lastGuard: { parries: number; blocks: number; breaks: number } | null = null;
  /** Quanto das pernas da Guarda parada entra (suavizado). */
  private guardStanceW = 0;
  /** Caída (a vida acabou): caindo, ajoelhada ou levantando; cobre tudo enquanto dura. */
  private down: 'none' | 'falling' | 'kneeling' | 'rising' = 'none';
  private downWeight = 0;
  private downRise = 0;
  /** Quem ela olha (o Mogu), se alguém; `attentive`: sem desviar o olhar. */
  private readonly lookTarget = new THREE.Vector3();
  private looking = false;
  private attentive = false;
  private lookWeight = 0;
  private lookYaw = 0;
  private lookPitch = 0;

  constructor(private readonly model: NagiModel) {
    this.mixer = new THREE.AnimationMixer(model.rig);
    const clips = createNagiClips();
    this.actions = {} as Record<NagiClipName, THREE.AnimationAction>;
    for (const name of Object.keys(clips) as NagiClipName[]) {
      const a = this.mixer.clipAction(clips[name]);
      a.setEffectiveWeight(0);
      a.play();
      this.actions[name] = a;
    }
    for (const once of ['land', 'landRun', 'jumpStart', 'standUp', 'collapse', 'kneelRise', ...SEATED_GESTURES, ...STAND_GESTURES] as const) {
      this.actions[once].setLoop(THREE.LoopOnce, 1);
      this.actions[once].clampWhenFinished = true;
    }
    this.stride = {
      walk: strideOf(clips.walk),
      jog: strideOf(clips.jog),
      run: strideOf(clips.run),
      // Agachada os passos são curtos demais para a velocidade: aceita um pouco de deslize
      crouchWalk: Math.max(strideOf(clips.crouchWalk), 1),
      // De lado, o pé desliza um pouco a mais do que ela anda: a passada medida é o piso
      strafeL: Math.max(strideOf(clips.strafeL), 0.4),
    };
    this.actions.climb.timeScale = 0; // tempo controlado pelo progresso da subida
    this.actions.roll.timeScale = 0; // idem, pelo progresso do rolamento
    for (const name of ATTACK_CLIPS) this.actions[name].timeScale = 0; // idem, pelo progresso do golpe
    const overlayClips = createNagiOverlays();
    this.overlays = {} as Record<NagiOverlay, THREE.AnimationAction>;
    for (const name of NAGI_OVERLAYS) {
      const a = this.mixer.clipAction(overlayClips[name]);
      if (!HELD_OVERLAYS.has(name)) {
        a.setLoop(THREE.LoopOnce, 1);
        a.clampWhenFinished = true;
      }
      a.setEffectiveWeight(0);
      a.play();
      this.overlays[name] = a;
    }
    this.actions.idle.setEffectiveWeight(1);
    this.mixer.update(0);
  }

  /** Senta a Nagi no chão, já na pose (sem transição): é como a tela de início a encontra. */
  sit(): void {
    this.seat = 'sitting';
    this.seatWeight = 1;
    this.riseBlend = 0;
  }

  /** Senta aos poucos (nas costas do Mogu): a pose entra em ~0,35 s, sem estalo. */
  sitDown(): void {
    if (this.seat === 'sitting') return;
    this.seat = 'sitting';
    this.riseBlend = 0;
    this.actions.standUp.setEffectiveWeight(0);
  }

  /** Sai da pose sentada sem o clipe de levantar (descendo do Mogu): a pose some em ~0,3 s. */
  leaveSeat(): void {
    this.seat = 'none';
    this.riseBlend = 0;
  }

  /**
   * Levanta do chão, mesmo no meio de um gesto. Devolve quantos segundos leva até ela estar de
   * pé, pronta para andar.
   */
  standUp(): number {
    if (this.seat !== 'sitting') return 0;
    this.seat = 'rising';
    this.actions.standUp.reset();
    return this.actions.standUp.getClip().duration;
  }

  get seated(): boolean {
    return this.seat !== 'none';
  }

  /**
   * Começa um gesto sentada; ao terminar ela volta sozinha a ficar parada. Devolve a duração
   * (s), ou 0 se não dá agora (não está sentada, ou já está no meio de outro).
   */
  playSeated(name: SeatedGesture): number {
    if (this.seat !== 'sitting' || this.gesture) return 0;
    this.gesture = name;
    this.gestureBlend = 0;
    this.actions[name].reset();
    return this.actions[name].getClip().duration;
  }

  /** O gesto em andamento, se houver. */
  get seatedGesture(): SeatedGesture | null {
    return this.gesture;
  }

  /** Segundos já passados do gesto em andamento. */
  get seatedGestureTime(): number {
    return this.gesture ? this.actions[this.gesture].time : 0;
  }

  /**
   * Começa um gesto em pé; só parada no chão. Andar, pular ou golpear o interrompe. Devolve a
   * duração (s), ou 0 se não dá agora.
   */
  playGesture(name: StandGesture): number {
    if (this.seat !== 'none' || this.group !== 'ground' || this.animSpeed > STAND_BREAK || this.guardUp) return 0;
    if (this.stand && this.stand !== name) this.actions[this.stand].setEffectiveWeight(0);
    // Um gesto que entra por cima de outro não engole a deixa dele
    this.cueStand();
    this.stand = name;
    this.standBlend = 0;
    this.standCued = STAND_CUES[name].at === undefined;
    this.actions[name].reset();
    return this.actions[name].getClip().duration;
  }

  /** O gesto em pé em andamento, se houver. */
  get standGesture(): StandGesture | null {
    return this.stand;
  }

  /**
   * As deixas que saíram desde a última leitura: o instante do efeito de cada gesto (STAND_CUES).
   * Um gesto interrompido antes da hora solta a deixa ao ser interrompido: a ação nunca se perde.
   */
  takeCues(): StandGesture[] {
    return this.cues.splice(0);
  }

  /** Toca uma camada aditiva uma vez, por cima do que estiver tocando (pegar um item andando). */
  pulse(name: NagiOverlay, weight = 1): void {
    this.overlays[name].reset();
    this.pulsing.add(name);
    this.pulseWeight[name] = weight;
  }

  /** Quanto (0 a 1) de uma camada mantida (`wary`, `teeter`) ela deve mostrar; o peso vai aos poucos. */
  hold(name: NagiOverlay, weight: number): void {
    this.heldTarget[name] = THREE.MathUtils.clamp(weight, 0, 1);
  }

  /** A Guarda está pedida (levantando ou levantada): nada de gestos nem de olhar o Mogu. */
  private get guardUp(): boolean {
    return (this.heldTarget.guard ?? 0) > 0;
  }

  /** Quanto da camada mantida está aparecendo agora (0 a 1). */
  holding(name: NagiOverlay): number {
    return smoothstep(0, 1, this.heldLevel[name] ?? 0);
  }

  /** A vida acabou: ela cambaleia e cai de joelhos. Devolve quanto (s) leva até estar no chão. */
  collapse(): number {
    this.down = 'falling';
    this.downRise = 0;
    this.actions.collapse.reset();
    this.actions.kneelRise.setEffectiveWeight(0);
    return this.actions.collapse.getClip().duration;
  }

  /** Já de joelhos, sem transição (ao reaparecer diante da lanterna). */
  kneel(): void {
    this.down = 'kneeling';
    this.downWeight = 1;
    this.downRise = 0;
    const clip = this.actions.collapse;
    clip.reset();
    clip.time = clip.getClip().duration;
  }

  /** Levanta dos joelhos. Andar no meio encurta o levantar. Devolve a duração (s), ou 0. */
  rise(): number {
    if (this.down === 'none' || this.down === 'rising') return 0;
    this.down = 'rising';
    this.actions.kneelRise.reset();
    return this.actions.kneelRise.getClip().duration;
  }

  /** Caída ou levantando. */
  get fallen(): boolean {
    return this.down !== 'none';
  }

  private cueStand(): void {
    if (this.stand && !this.standCued) this.cues.push(this.stand);
    this.standCued = true;
  }

  /**
   * Quem está ao lado dela (o Mogu): parada ou andando devagar, a cabeça vira para ele de vez em
   * quando; com `attentive`, fica nele. `null`: ninguém por perto.
   */
  lookAt(target: THREE.Vector3 | null, attentive = false): void {
    this.looking = target !== null;
    this.attentive = attentive;
    if (target) this.lookTarget.copy(target);
  }

  update(dt: number, p: AnimationInput): void {
    this.time += dt;
    // ---- sentada: enquanto dura, os outros clipes ficam com o que sobra do peso ----
    if (this.seat === 'rising') {
      this.riseBlend = Math.min(1, this.riseBlend + dt / 0.22);
      if (this.actions.standUp.time >= this.actions.standUp.getClip().duration - 0.02) this.seat = 'none';
    }
    if (this.seat === 'none') this.seatWeight = Math.max(0, this.seatWeight - dt / 0.3);
    else if (this.seat === 'sitting') this.seatWeight = Math.min(1, this.seatWeight + dt / 0.35);
    const seatW = smoothstep(0, 1, this.seatWeight);
    // Caída: entra depressa; levantando, o clipe de levantar toma o lugar do de cair e, no fim
    // (que é a pose parada), a camada some. Sair andando encurta.
    if (this.down === 'rising') {
      this.downRise = Math.min(1, this.downRise + dt / 0.15);
      const rise = this.actions.kneelRise;
      if (rise.time >= rise.getClip().duration - 0.02 || this.animSpeed > STAND_BREAK) this.down = 'none';
    }
    this.downWeight = this.down === 'none' ? Math.max(0, this.downWeight - dt / 0.25) : Math.min(1, this.downWeight + dt / 0.18);
    const downW = smoothstep(0, 1, this.downWeight);
    this.actions.collapse.setEffectiveWeight(downW * (1 - this.downRise));
    this.actions.kneelRise.setEffectiveWeight(downW * this.downRise);
    this.bodyScale = (1 - seatW) * (1 - downW);
    // Gesto: entra e sai com um fade curto sobre a pose de sentar; levantar passa por cima dele
    let gestureW = 0;
    for (const name of SEATED_GESTURES) if (name !== this.gesture) this.actions[name].setEffectiveWeight(0);
    if (this.gesture) {
      const action = this.actions[this.gesture];
      const ending = action.time >= action.getClip().duration - GESTURE_FADE || this.seat !== 'sitting';
      this.gestureBlend = THREE.MathUtils.clamp(this.gestureBlend + (ending ? -dt : dt) / GESTURE_FADE, 0, 1);
      gestureW = seatW * (1 - this.riseBlend) * smoothstep(0, 1, this.gestureBlend);
      action.setEffectiveWeight(gestureW * (1 - downW));
      const cues = SEATED_CUES[this.gesture];
      const within = (span?: [number, number]): boolean => !!span && action.time >= span[0] && action.time <= span[1] && this.seat === 'sitting';
      this.seatedBlade = within(cues.blade);
      this.model.whetstone.visible = within(cues.whetstone);
      if (ending && this.gestureBlend <= 0) this.gesture = null;
    } else {
      this.seatedBlade = false;
      this.model.whetstone.visible = false;
    }
    this.actions.sit.setEffectiveWeight((seatW * (1 - this.riseBlend) - gestureW) * (1 - downW));
    this.actions.standUp.setEffectiveWeight(seatW * this.riseBlend * (1 - downW));
    // Montada ela vai sentada: a velocidade é a do Mogu, não de passada nenhuma
    const rawSpeed = p.state === 'ride' ? 0 : Math.hypot(p.velocity.x, p.velocity.z);
    const k = 1 - Math.exp(-16 * dt);
    // Rolando, a velocidade é a do rolamento, não a de uma passada: a passada fica como estava
    // (ela está sumindo) em vez de disparar a correr
    if (p.state !== 'roll' && p.state !== 'attack') this.animSpeed += (rawSpeed - this.animSpeed) * k;
    this.animShimmy += (p.shimmyVelocity - this.animShimmy) * k;
    const speed = this.animSpeed;

    // ---- escolha do grupo ----
    const airborne = !p.grounded && (p.airborneTime > 0.12 || p.velocity.y > 1);
    if (p.jumpCount !== this.lastJumpCount) {
      this.breath = Math.min(1, this.breath + BREATH_JUMP);
      this.lastJumpCount = p.jumpCount;
      this.launchTimer = 1;
      this.actions.jumpStart.reset();
    }
    let target: AnimGroup;
    if (p.state === 'climb') target = 'climb';
    else if (p.state === 'hang') target = 'hang';
    else if (p.state === 'roll' || p.state === 'attack') {
      target = p.state;
      this.landTimer = 0; // rolar ou golpear ao pousar substitui a aterrissagem
    } else if (airborne) target = 'air';
    else {
      if (this.group === 'air' && p.landImpact > LAND_MIN) {
        this.landMoving = smoothstep(1.5, 4.5, rawSpeed);
        const force = THREE.MathUtils.clamp((p.landImpact - LAND_MIN) / (LAND_FULL - LAND_MIN), 0, 1);
        // Em movimento a aterrissagem é mais leve e mais curta: ela não pode travar a corrida
        this.landAmount = THREE.MathUtils.lerp(0.45, 1, force) * THREE.MathUtils.lerp(1, 0.6, this.landMoving);
        this.landTimer = THREE.MathUtils.lerp(0.3, 0.16, this.landMoving);
        this.actions.land.reset();
        this.actions.landRun.reset();
      }
      this.landTimer = Math.max(0, this.landTimer - dt);
      target = this.landTimer > 0 ? 'land' : p.crouching ? 'crouch' : 'ground';
    }
    this.group = target;

    // Fôlego: correr gasta, parar devolve (trotar devolve devagar). Ofegante, o peito sobe e desce
    // depressa por cima do que ela fizer, menos correndo (aí a passada já respira por ela)
    const sprinting = p.grounded && rawSpeed > cfg.jogSpeed + 0.5 && p.state === 'move';
    const rest = speed < 1 ? BREATH_REST : BREATH_REST * 2.5;
    this.breath = THREE.MathUtils.clamp(this.breath + (sprinting ? dt / BREATH_FILL : -dt / rest), 0, 1);
    this.hold('pant', smoothstep(0.35, 0.9, this.breath) * (1 - smoothstep(2.5, 5, speed)));

    // Água pela cintura: as mãos sobem para fora da água
    const onGround = target === 'ground' && p.state === 'move';
    this.hold('wade', onGround ? smoothstep(cfg.wadeFrom, cfg.wadeDepth * 0.8, p.waterDepth ?? 0) : 0);
    // Empurrando contra a parede: a mão do lado dela encosta; batendo correndo, um tranco leve
    let wallL = 0;
    let wallR = 0;
    if (onGround && p.wallPush && speed < 1.5) {
      const side = angleDiff(p.visualFacing, Math.atan2(-p.wallPush.x, -p.wallPush.z));
      // +yaw é o lado esquerdo dela; de frente, a mão direita
      if (side > 0.25) wallL = 1;
      else wallR = 1;
    }
    this.hold('wallTouchL', wallL);
    this.hold('wallTouchR', wallR);
    if ((p.wallBumps ?? 0) !== this.lastWallBumps) {
      this.lastWallBumps = p.wallBumps ?? 0;
      this.pulse('hurt', 0.45);
    }
    this.updateGuard(p);

    // ---- passinho ao girar parada: um passo a cada tanto de giro, o pé de dentro da curva primeiro ----
    const pivoting = target === 'ground' && p.state === 'move' && this.seat === 'none' && this.down === 'none' && speed < 0.8;
    if (!pivoting || this.turnFacing === null) {
      this.turnAccum = 0;
      this.turnFacing = p.visualFacing;
    } else {
      const turned = angleDiff(this.turnFacing, p.visualFacing);
      this.turnFacing = p.visualFacing;
      this.turnIdle = Math.abs(turned) < 1e-3 ? this.turnIdle + dt : 0;
      if (this.turnIdle > 0.4) this.turnAccum = 0;
      // Giro no sentido de +yaw é para a esquerda dela (de +z para +x, o lado do _L)
      if (this.turnAccum === 0 && turned !== 0) this.turnFoot = turned > 0 ? 'L' : 'R';
      this.turnAccum += Math.abs(turned);
      if (this.turnAccum >= cfg.turnStepAngle * (Math.PI / 180)) {
        this.turnAccum -= cfg.turnStepAngle * (Math.PI / 180);
        this.pulse(this.turnFoot === 'L' ? 'turnStepL' : 'turnStepR');
        this.turnSteps++;
        this.turnFoot = this.turnFoot === 'L' ? 'R' : 'L';
      }
    }

    // ---- pesos dos grupos: cada um entra e sai no seu tempo, com easing; a soma é sempre 1 ----
    let sum = 0;
    for (const g of GROUPS) {
      const ramp = this.groupRamp[g];
      // Quem sai nunca some antes de quem entra chegar: senão a troca ficaria mais seca que o previsto
      const out = Math.max(FADE_OUT[g], FADE_IN[target]);
      this.groupRamp[g] = g === target ? Math.min(1, ramp + dt / FADE_IN[g]) : Math.max(0, ramp - dt / out);
      this.groupWeight[g] = smoothstep(0, 1, this.groupRamp[g]);
      sum += this.groupWeight[g];
    }
    for (const g of GROUPS) this.groupWeight[g] = sum > 1e-6 ? this.groupWeight[g] / sum : g === target ? 1 : 0;
    const G = this.groupWeight;

    // ---- aterrissagem: a parte que não é pose de pouso continua sendo chão ----
    const landW = G.land * this.landAmount;
    const ground = G.ground + G.land - landW;
    this.setWeight('land', landW * (1 - this.landMoving));
    this.setWeight('landRun', landW * this.landMoving);

    // ---- chão: parada → andar → trote → corrida ----
    const idleW = 1 - smoothstep(0.1, 0.9, speed);
    const jogT = THREE.MathUtils.clamp((speed - cfg.walkSpeed) / (cfg.jogSpeed - cfg.walkSpeed), 0, 1);
    const runT = THREE.MathUtils.clamp((speed - cfg.jogSpeed) / (cfg.runSpeed - cfg.jogSpeed), 0, 1);
    const moveW = 1 - idleW;
    // Gesto em pé: toma o lugar da pose de chão enquanto dura, com fade na entrada e na saída
    let standW = 0;
    let holding = false;
    let fist: 'right' | 'both' | undefined;
    if (this.stand) {
      const action = this.actions[this.stand];
      const cue = STAND_CUES[this.stand];
      const interrupted = target !== 'ground' || speed > STAND_BREAK || this.seat !== 'none' || this.guardUp;
      const ending = action.time >= action.getClip().duration - STAND_FADE || interrupted;
      if (interrupted || (cue.at !== undefined && action.time >= cue.at)) this.cueStand();
      holding = !interrupted && !!cue.hold && action.time >= cue.hold[0] && action.time <= cue.hold[1];
      if (holding) fist = cue.fist;
      this.standBlend = THREE.MathUtils.clamp(this.standBlend + (ending ? -dt : dt) / STAND_FADE, 0, 1);
      standW = smoothstep(0, 1, this.standBlend);
      this.setWeight(this.stand, ground * standW);
      if (ending && this.standBlend <= 0) this.stand = null;
    }
    this.model.held.visible = holding;
    // A mão fecha no item e abre quando ele sai (em ~0,1 s)
    this.fistR = THREE.MathUtils.clamp(this.fistR + (fist ? dt : -dt) / FIST_TIME, 0, 1);
    this.fistL = THREE.MathUtils.clamp(this.fistL + (fist === 'both' ? dt : -dt) / FIST_TIME, 0, 1);
    this.model.setFist(smoothstep(0, 1, this.fistR), smoothstep(0, 1, this.fistL));
    // Camadas aditivas tocadas uma vez: o clipe começa e termina sem soma nenhuma, então o peso
    // pode ser 1 o tempo todo e cair para 0 no fim sem estalo
    // Camadas mantidas: o peso vai até o pedido em ~0,35 s; caída, nenhuma
    for (const name of NAGI_OVERLAYS) {
      const action = this.overlays[name];
      if (HELD_OVERLAYS.has(name)) {
        const want = this.down === 'none' ? (this.heldTarget[name] ?? 0) : 0;
        const level = this.heldLevel[name] ?? 0;
        const [up, down] = HELD_FADE[name] ?? [HELD_FADE_DEFAULT, HELD_FADE_DEFAULT];
        this.heldLevel[name] = want > level ? Math.min(want, level + dt / up) : Math.max(want, level - dt / down);
        action.setEffectiveWeight(this.holding(name));
        continue;
      }
      if (this.pulsing.has(name) && action.time >= action.getClip().duration) this.pulsing.delete(name);
      action.setEffectiveWeight(this.pulsing.has(name) ? (this.pulseWeight[name] ?? 1) : 0);
    }
    // Freada: soltou o comando, ou ele aponta contra o movimento. Do trote, um pé à frente; da
    // corrida, derrapagem; invertendo, com o corpo já virado e ainda escorregando para trás, o
    // empurrão para a nova direção. Só pose: o movimento é o de sempre
    const fwd = p.velocity.x * Math.sin(p.visualFacing) + p.velocity.z * Math.cos(p.visualFacing);
    const moving = Math.hypot(p.velocity.x, p.velocity.z);
    const against =
      p.heading === null || p.heading === undefined ? true : Math.sin(p.heading) * p.velocity.x + Math.cos(p.heading) * p.velocity.z < -0.3 * moving;
    const braking = target === 'ground' && p.state === 'move' && p.grounded && against && this.stand === null;
    // Qual freada é decide-se no começo (a derrapagem não vira passo de freada ao perder velocidade)
    const forward = braking && fwd > cfg.brakeFrom;
    if (!forward) this.brakeKind = null;
    else if (this.brakeKind === null) this.brakeKind = fwd > cfg.skidFrom ? 'skid' : 'brake';
    const wantPush = braking && fwd < -cfg.brakeFrom ? 1 : 0;
    const wantSkid = this.brakeKind === 'skid' ? 1 : 0;
    const wantBrake = this.brakeKind === 'brake' ? 1 : 0;
    const ramp = (r: number, want: number): number => (want > r ? Math.min(want, r + dt / 0.14) : Math.max(want, r - dt / 0.22));
    this.brakeRamp = ramp(this.brakeRamp, wantBrake);
    this.skidRamp = ramp(this.skidRamp, wantSkid);
    this.pushRamp = ramp(this.pushRamp, wantPush);
    const brakeW = smoothstep(0, 1, this.brakeRamp);
    const skidW = smoothstep(0, 1, this.skidRamp);
    const pushW = smoothstep(0, 1, this.pushRamp);
    Object.assign(this.stopping, { brake: brakeW, skid: skidW, pushOff: pushW });
    const stopW = Math.min(1, brakeW + skidW + pushW);
    const stopSum = brakeW + skidW + pushW || 1;
    this.setWeight('brake', ground * stopW * (brakeW / stopSum));
    this.setWeight('skid', ground * stopW * (skidW / stopSum));
    this.setWeight('pushOff', ground * stopW * (pushW / stopSum));
    const posture = ground * (1 - standW) * (1 - stopW);
    // De guarda o andar se divide: a parte para a frente (ou para trás) é a passada de sempre, a de
    // lado é a passada de lado. A frente dela é o alvo, não para onde anda
    const fwdV = p.velocity.x * Math.sin(p.visualFacing) + p.velocity.z * Math.cos(p.visualFacing);
    const latV = p.velocity.x * Math.cos(p.visualFacing) - p.velocity.z * Math.sin(p.visualFacing);
    const guard = !!p.guarding && target === 'ground' && p.state === 'move';
    const wantSide = guard && speed > 0.15 ? Math.abs(latV) / (Math.abs(latV) + Math.abs(fwdV) + 1e-6) : 0;
    this.sideBlend += (smoothstep(0.25, 0.75, wantSide) - this.sideBlend) * (1 - Math.exp(-10 * dt));
    if (Math.abs(latV) > 0.2) this.sideLR += (Math.sign(latV) - this.sideLR) * (1 - Math.exp(-12 * dt));
    // Para trás a passada toca ao contrário; perto de parar para a frente, o sentido fica como estava
    if (!guard || fwdV > 0.2) this.gaitSign = 1;
    else if (fwdV < -0.2) this.gaitSign = -1;
    const ahead = 1 - this.sideBlend;
    this.setWeight('idle', posture * idleW);
    this.setWeight('walk', posture * moveW * (1 - jogT) * ahead);
    this.setWeight('jog', posture * moveW * jogT * (1 - runT) * ahead);
    this.setWeight('run', posture * moveW * runT * ahead);
    this.setWeight('strafeL', posture * moveW * this.sideBlend * (0.5 + 0.5 * this.sideLR));
    this.setWeight('strafeR', posture * moveW * this.sideBlend * (0.5 - 0.5 * this.sideLR));
    // Misturar com a parada encurta o passo na mesma proporção, então a passada efetiva também encolhe
    const stride =
      THREE.MathUtils.lerp(THREE.MathUtils.lerp(this.stride.walk, this.stride.jog, jogT), this.stride.run, runT) *
      Math.max(0.4, moveW);
    const cycleRate = (speed / stride) * this.gaitSign;
    this.actions.walk.timeScale = cycleRate;
    this.actions.jog.timeScale = cycleRate;
    this.actions.run.timeScale = cycleRate;
    const sideRate = Math.max(0.3, Math.abs(latV)) / (this.stride.strafeL * Math.max(0.4, moveW));
    this.actions.strafeL.timeScale = sideRate;
    this.actions.strafeR.timeScale = sideRate;
    // A Guarda: sobre a passada de lado ela é medida contra as mãos que a passada já leva à frente
    // (senão somaria duas vezes); parada, as pernas abrem na base. Só no chão: entrando num golpe ou
    // num rolamento, some junto com o chão
    const guardW = this.holding('guard') * G.ground;
    const sideW = moveW * this.sideBlend;
    this.overlays.guard.setEffectiveWeight(guardW * (1 - sideW));
    this.overlays.guardSide.setEffectiveWeight(guardW * sideW);
    // As pernas da base entram e saem aos poucos: arrancar de uma vez não pode dar tranco nos quadris
    const stanceWant = idleW * (1 - standW) * (1 - stopW);
    this.guardStanceW += (stanceWant - this.guardStanceW) * (1 - Math.exp(-10 * dt));
    this.overlays.guardStance.setEffectiveWeight(guardW * this.guardStanceW);

    // ---- agachada ----
    const crouchMove = smoothstep(0.1, 0.8, speed);
    this.setWeight('crouchIdle', G.crouch * (1 - crouchMove));
    this.setWeight('crouchWalk', G.crouch * crouchMove);
    this.actions.crouchWalk.timeScale = speed / (this.stride.crouchWalk * Math.max(0.4, crouchMove));

    // ---- ar: impulso → subindo → caindo ----
    this.launchTimer = Math.max(0, this.launchTimer - dt / 0.26);
    const launch = smoothstep(0, 1, this.launchTimer);
    const up = smoothstep(-2, 2, p.velocity.y);
    // Mortal: o corpo fecha no meio da volta e abre para pousar
    this.updateFlip(dt, p.flipProgress);
    const tuck = Math.sin((this.flipAngle / (2 * Math.PI)) * Math.PI) ** 0.6;
    const open = G.air * (1 - tuck);
    this.setWeight('flip', G.air * tuck);
    this.setWeight('jumpStart', open * launch);
    this.setWeight('jump', open * (1 - launch) * up);
    this.setWeight('fall', open * (1 - launch) * (1 - up));

    // ---- pendurada: parada ↔ andando de lado ----
    const shimmyW = smoothstep(0.05, 0.6, Math.abs(this.animShimmy));
    this.setWeight('hang', G.hang * (1 - shimmyW));
    this.setWeight('shimmy', G.hang * shimmyW);
    this.actions.shimmy.timeScale = this.animShimmy / STRIDE_SHIMMY;

    // ---- subindo: tempo = progresso da física ----
    // Fora da subida o clipe fica onde parou (no fim), para sumir sem pular de pose
    if (p.state === 'climb') this.actions.climb.time = Math.min(p.climbProgress, 0.999);
    this.setWeight('climb', G.climb);

    // ---- rolando: idem; fora do rolamento o clipe fica no fim (levantando) enquanto some ----
    if (p.state === 'roll') this.actions.roll.time = Math.min(p.rollProgress, 0.999);
    this.setWeight('roll', G.roll);

    // ---- golpes: idem; a troca de um golpe para o outro é um fade curto ----
    let attackSum = 0;
    const playing = p.attackClip ?? ATTACK_CLIPS[p.attackIndex] ?? ATTACK_CLIPS[0];
    // Entrando nos golpes de novo (o grupo já tinha sumido): começa direto no golpe de agora, em vez
    // de passar pelo último golpe congelado
    if (p.state === 'attack' && this.groupWeight.attack < 0.05) ATTACK_CLIPS.forEach((name, i) => (this.attackRamp[i] = name === playing ? 1 : 0));
    ATTACK_CLIPS.forEach((name, i) => {
      const current = name === playing;
      if (p.state === 'attack') {
        if (current) this.actions[name].time = Math.min(p.attackProgress, 0.999);
        this.attackRamp[i] = THREE.MathUtils.clamp(this.attackRamp[i] + (current ? dt : -dt) / 0.07, 0, 1);
      }
      attackSum += this.attackRamp[i];
    });
    ATTACK_CLIPS.forEach((name, i) => this.setWeight(name, G.attack * (attackSum > 1e-6 ? this.attackRamp[i] / attackSum : i === 0 ? 1 : 0)));
    // A lâmina também sai com a Guarda (e fica na mão enquanto a guarda quebrada dura)
    const guardBlade = this.holding('guard') > 0.2 || this.pulsing.has('guardBreak');
    this.model.blade.visible = (G.attack + (guardBlade ? 1 : 0)) * this.bodyScale > 0.25 || this.seatedBlade;

    this.mixer.update(dt);
    this.proceduralLayers(dt, p, speed, idleW);
  }

  /**
   * Camadas por cima do mixer. Usam pivôs próprios (lean, headLook), nunca os ossos animados:
   * o mixer só reescreve um osso quando o valor muda, então mexer neles acumularia.
   */
  private proceduralLayers(dt: number, p: AnimationInput, speed: number, idleW: number): void {
    const onFoot = this.groupWeight.ground + this.groupWeight.crouch;

    // Inclinar para dentro da curva (como quem corre de verdade)
    const yawRate = this.prevFacing === null ? 0 : angleDiff(this.prevFacing, p.visualFacing) / Math.max(dt, 1e-4);
    this.prevFacing = p.visualFacing;
    const bankTarget = THREE.MathUtils.clamp(-yawRate * speed * 0.012, -0.3, 0.3) * onFoot;
    this.bank += (bankTarget - this.bank) * (1 - Math.exp(-10 * dt));

    // Inclinar para a frente ao arrancar e para trás ao frear. A aceleração sai da diferença entre
    // a velocidade e uma cópia atrasada dela (uma derivada já filtrada, sem dividir por dt).
    const forward = p.velocity.x * Math.sin(p.visualFacing) + p.velocity.z * Math.cos(p.visualFacing);
    this.forwardSpeed += (forward - this.forwardSpeed) * (1 - Math.exp(-ACCEL_FILTER * dt));
    const accel = (forward - this.forwardSpeed) * ACCEL_FILTER;
    // Na rampa o corpo inclina junto: para a frente subindo, para trás descendo
    const slopeLean = THREE.MathUtils.clamp((p.groundSlope ?? 0) * 0.3, -0.16, 0.18) * smoothstep(0.3, 1.5, speed);
    this.slopeLean += (slopeLean * onFoot - this.slopeLean) * (1 - Math.exp(-6 * dt));
    const pitchTarget = (THREE.MathUtils.clamp(accel * 0.006, -0.1, 0.12) + slopeLean) * onFoot;
    this.pitch += (pitchTarget - this.pitch) * (1 - Math.exp(-9 * dt));
    // O mortal gira o corpo inteiro em volta do seu centro (o pivô de inclinação fica nos pés)
    this.model.lean.rotation.set(this.pitch + this.flipAngle, 0, this.bank);
    this.model.lean.position.set(0, FLIP_PIVOT * (1 - Math.cos(this.flipAngle)), -FLIP_PIVOT * Math.sin(this.flipAngle));

    // Olhar em volta quando parada (Perlin: nunca repete igual)
    const idleLook = this.groupWeight.ground * idleW + this.groupWeight.crouch * 0.5 + this.groupWeight.hang * 0.6;
    const t = this.time;
    // Olhar para o companheiro: só se ele está no campo de visão dela, e em bocados (ninguém
    // encara o outro o tempo todo), a não ser que algo esteja acontecendo entre os dois
    const pos = this.model.object.position;
    const dx = this.lookTarget.x - pos.x;
    const dz = this.lookTarget.z - pos.z;
    const yaw = angleDiff(p.visualFacing, Math.atan2(dx, dz));
    const inView = Math.abs(yaw) < 1.75;
    const glance = this.attentive || noise.noise1(t * 0.13 + 40) > -0.1;
    const calm = this.groupWeight.ground * (1 - smoothstep(3, 6, speed)) + this.groupWeight.crouch;
    // Com medo da água, a cabeça fica na água (a camada de cautela já a baixa)
    const wanted = this.looking && inView && glance && !this.stand && !this.guardUp ? calm * (1 - this.holding('wary')) : 0;
    this.lookWeight += (wanted - this.lookWeight) * (1 - Math.exp(-(wanted > this.lookWeight ? 4 : 3) * dt));
    if (this.looking && inView) {
      const k = 1 - Math.exp(-8 * dt);
      const down = Math.atan2(pos.y + EYES - this.lookTarget.y, Math.max(0.6, Math.hypot(dx, dz)));
      this.lookYaw += (THREE.MathUtils.clamp(yaw, -LOOK_YAW, LOOK_YAW) - this.lookYaw) * k;
      this.lookPitch += (THREE.MathUtils.clamp(down, -0.2, LOOK_DOWN) - this.lookPitch) * k;
    }
    const w = smoothstep(0, 1, this.lookWeight);
    // De guarda os olhos ficam à frente: nada de olhar em volta
    const wander = idleLook * (1 - 0.75 * w) * (1 - this.holding('guard'));
    // A cabeça antecipa a curva: vira para onde o comando aponta antes do corpo chegar lá
    const leadMax = 50 * (Math.PI / 180);
    // De guarda a cabeça fica no alvo, não para onde ela anda
    const leadTarget =
      p.heading === null || p.heading === undefined || p.guarding ? 0 : THREE.MathUtils.clamp(angleDiff(p.visualFacing, p.heading) * cfg.headLead, -leadMax, leadMax) * onFoot;
    this.leadYaw += (leadTarget - this.leadYaw) * (1 - Math.exp(-14 * dt));
    this.model.headLook.rotation.set(
      noise.noise1(t * 0.25 + 11) * 0.12 * wander + this.lookPitch * w + Math.max(0, -this.slopeLean) * 1.2 * (1 - w),
      noise.noise1(t * 0.18) * 0.45 * wander + this.lookYaw * w + this.leadYaw * (1 - 0.6 * w),
      noise.noise1(t * 0.2 + 5) * 0.05 * wander,
    );
  }

  /**
   * A Guarda: a camada sobe com a guarda levantada (só de pé, fora de golpe e rolamento) e cada
   * evento novo da guarda (os contadores subiram) toca o seu pulso. A quebra vem junto com um golpe
   * bloqueado (os dois contadores sobem): toca só ela, por cima dos outros.
   */
  private updateGuard(p: AnimationInput): void {
    this.hold('guard', p.guardRaised && !p.guardBroken && p.state === 'move' ? 1 : 0);
    const ev = p.guardEvents;
    if (!ev) return;
    const last = this.lastGuard;
    if (last) {
      if (ev.breaks !== last.breaks) {
        this.pulsing.delete('parry');
        this.pulsing.delete('blockHit');
        this.pulse('guardBreak');
      } else if (ev.parries !== last.parries) this.pulse('parry');
      else if (ev.blocks !== last.blocks) this.pulse('blockHit');
    }
    this.lastGuard = { parries: ev.parries, blocks: ev.blocks, breaks: ev.breaks };
  }

  /**
   * Avança o ângulo do mortal seguindo o progresso da física. Se o mortal for interrompido
   * (pousou antes de completar), termina a volta depressa em vez de saltar de pose.
   */
  private updateFlip(dt: number, progress: number): void {
    const full = 2 * Math.PI;
    if (progress > 0) {
      // sai e chega mais devagar do que passa pelo meio
      const eased = progress + Math.sin(progress * full) * -0.08;
      this.flipAngle = Math.max(this.flipAngle, eased * full);
    } else if (this.flipAngle > 0) {
      this.flipAngle += (full / 0.22) * dt;
    }
    if (this.flipAngle >= full || (progress <= 0 && this.flipAngle <= 0)) this.flipAngle = progress > 0 ? Math.min(this.flipAngle, full) : 0;
  }

  private setWeight(name: NagiClipName, w: number): void {
    this.actions[name].setEffectiveWeight(w * this.bodyScale);
  }
}

function smoothstep(e0: number, e1: number, x: number): number {
  const t = THREE.MathUtils.clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
}

function angleDiff(a: number, b: number): number {
  return Math.atan2(Math.sin(b - a), Math.cos(b - a));
}
