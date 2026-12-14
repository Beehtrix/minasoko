import * as THREE from 'three';
import { RAPIER, type Physics } from '../core/physics';
import type { Input } from '../core/input';
import { defenseConfig, playerConfig as cfg } from '../data/config';
import type { CombatTargets } from '../combat/targets';
import type { NagiDefense } from '../combat/defense';
import { ATTACKS, attackConfig, type AttackDef, type AttackId } from './attacks';
import { Guard } from './guard';

/**
 * move: chão/ar normal · roll: rolando no chão · attack: golpeando ·
 * hang: pendurada numa borda · climb: subindo a borda · ride: nas costas do Mogu (companion/ride.ts)
 */
export type PlayerState = 'move' | 'roll' | 'attack' | 'hang' | 'climb' | 'ride';

const QUERY_FLAGS = RAPIER.QueryFilterFlags.EXCLUDE_SENSORS | RAPIER.QueryFilterFlags.EXCLUDE_DYNAMIC;
/** Chão mais inclinado que isto é parede: não conta como chão (ver `onSteepWall`). */
const STEEP_WALL_DEG = 65;
const STEEP_WALL_COS = Math.cos((STEEP_WALL_DEG * Math.PI) / 180);
const STEEP_FLAGS = RAPIER.QueryFilterFlags.EXCLUDE_SENSORS;
const IDENTITY = { x: 0, y: 0, z: 0, w: 1 };
const UP = new THREE.Vector3(0, 1, 0);
/** Virar sozinha para o alvo de um gesto: constante de tempo (s) e giro máximo (rad/s). */
const TURN_TOWARD_TIME = 0.16;
const TURN_TOWARD_SPEED = 7;
/** De Guarda, sem a mira travada, ela vira devagar para o comando: constante de tempo (s) e giro máximo (rad/s). */
const GUARD_TURN_TIME = 0.22;
const GUARD_TURN_SPEED = 6;
/**
 * O contra-golpe puxa até o alvo mais perto neste cone (cosseno do meio ângulo) em volta do comando,
 * ou da frente dela sem comando, e para a esta folga (m) da beira dele. Na trava de mira, o alvo tem
 * este raio (m).
 */
const PULL_CONE_COS = Math.cos((75 * Math.PI) / 180);
const PULL_STOP = 0.5;
const PULL_LOCK_RADIUS = 0.4;
/** Bater numa parede acima desta velocidade (m/s) dá o tranco na animação. */
const WALL_BUMP_SPEED = 4;
/** Quanto da rampa nova entra a cada passo (suaviza os degraus da autoescada). */
const SLOPE_FILTER = 0.12;
/**
 * Sobre a água (mizugumo): do fundo raso ela sobe até a superfície a esta velocidade (m/s), sem
 * tranco; só se estiver a menos de `WATER_RISE_FROM` m abaixo dela (afundada, a água não a devolve).
 * Andando sobre ela, acompanha a superfície que desce até `WATER_SNAP` m.
 */
const WATER_RISE_SPEED = 3;
const WATER_RISE_FROM = 0.5;
const WATER_SNAP = 0.3;

/**
 * Controlador de personagem cinemático (Rapier KinematicCharacterController):
 * subida de degraus, aderência ao chão, limite de rampa, pulo com coyote time,
 * agachar e pendurar/subir em bordas.
 */
export class PlayerController {
  readonly body: RAPIER.RigidBody;
  readonly collider: RAPIER.Collider;
  readonly object = new THREE.Group(); // visual (interpolado)
  readonly velocity = new THREE.Vector3();
  state: PlayerState = 'move';
  grounded = false;
  crouching = false;
  /** 0 = em pé, 1 = agachada (suavizado; para visual e câmera). */
  crouchBlend = 0;
  /** Para onde o personagem está virado (yaw, radianos). */
  facing = 0;
  /** Para onde o comando aponta (yaw, rad); null sem comando. Só leitura: a animação antecipa a curva. */
  heading: number | null = null;
  /** Rampa sob os pés na direção em que ela anda (m de subida por m; negativo descendo), suavizada. */
  groundSlope = 0;
  /** Água acima dos pés dela (m), no último passo. */
  waterDepth = 0;
  /** Empurrando o comando contra uma parede, quase parada: a normal da parede (aponta para ela). */
  wallPush: { x: number; z: number } | null = null;
  /** Quantas vezes ela bateu numa parede correndo (para a animação do tranco). */
  wallBumps = 0;
  /** Velocidade lateral ao andar pendurada (m/s, com sinal). */
  shimmyVelocity = 0;
  /** Velocidade de queda (m/s, positiva) no último toque no chão. */
  landImpact = 0;
  /** Conta os pulos dados: o animador usa para tocar o impulso uma vez por pulo. */
  jumpCount = 0;
  /** Yaw do visual já interpolado (o que está na tela neste frame). */
  visualFacing = 0;
  /** O passo do combo em curso (0, 1 ou 2): o som varia por ele. */
  attackIndex = 0;
  /** Qual golpe está em curso (ou foi o último), da tabela `ATTACKS`. */
  attackId: AttackId = 'slash1';
  /** Quantos golpes já começaram (cada um, mesmo emendado no mesmo passo, é um som). */
  attackCount = 0;
  /** Quantas coisas os golpes já acertaram (para efeitos e testes). */
  attackHits = 0;
  /** Quantas vezes um golpe que acerta em volta (o giro, o pouso do mergulho) já soltou o acerto. */
  sweepingStrikes = 0;
  /**
   * Quanto de água tem acima de um ponto (m). Com ela, a Nagi anda mais devagar no raso
   * (`playerConfig.wadeSlow`). Sem ela (fase de teste), a água não existe.
   */
  waterDepthAt: ((x: number, y: number, z: number) => number) | null = null;
  /**
   * Os mizugumo (player/mizugumo.ts): a altura dos pés onde a água a segura em (x, z), ou null
   * onde não segura. Sem ela, a água nunca é chão.
   */
  waterFloor: ((x: number, z: number) => number | null) | null = null;
  /** De pé sobre a água (segura pelos mizugumo) no último passo; conta como chão (`grounded`). */
  onWater = false;
  /** Quem os golpes acertam além das caixas (os bonecos de treino, depois os inimigos). */
  combatTargets: CombatTargets | null = null;
  /**
   * A mira travada (player/lock-on.ts): onde está o alvo. Com ela, os golpes e o passo de guarda
   * encaram o alvo; correndo (Shift), ela corre solta. O main põe a cada passo.
   */
  lockTarget: { x: number; z: number } | null = null;
  /** Quantas vezes ela levou um empurrão (para a animação e os testes). */
  knocks = 0;
  /**
   * A Guarda (player/guard.ts): aparo, bloqueio, postura e a janela do contra-golpe. Quem pode guardar
   * (de pé, no chão, sem atacar nem rolar) é decidido aqui, a cada passo.
   */
  readonly guard = new Guard();

  private readonly cc: RAPIER.KinematicCharacterController;
  private readonly prevPos = new THREE.Vector3();
  private readonly currPos = new THREE.Vector3();
  private prevFacing = 0;
  private airTime = 0;
  /** Subindo de um pulo com o botão ainda segurado (soltar corta a subida). */
  private jumpRising = false;
  private landSlowTimer = 0;
  private rollT = 0;
  private airJumpsLeft = cfg.airJumps;
  /** Progresso do mortal (0 a 1); -1 = não está dando mortal. */
  private flipT = -1;
  private attackT = 0;
  private attackQueued = false;
  /** Segundos que faltam da pausa depois do 2º golpe (atacar nela dá o giro). */
  private comboPause = 0;
  /** Atacar apertado durante o rolamento: sai o corte subindo no fim dele. */
  private rollAttack = false;
  /** Golpes no ar que ainda dá para dar neste pulo. */
  private airAttacksLeft = attackConfig.airAttacks;
  /** Mergulho: o relógio desde que começou e o do impacto (< 0 até tocar o chão). */
  private plungeClock = 0;
  private plungeImpact = -1;
  /** Onde o clipe estava ao tocar o chão (pousando cedo, ele segue dali, sem pular a descida). */
  private plungeFrom = 0.5;
  /** Quantos dos instantes de acerto do golpe já passaram. */
  private attackHitsDone = 0;
  private readonly hitShapes = new Map<number, RAPIER.Ball>();
  private rollCooldown = 0;
  private readonly rollDir = new THREE.Vector3();
  private grabCooldown = 0;
  /** Segundos que faltam do empurrão de um golpe (o controle não responde). */
  private knockTimer = 0;
  /** Segundos que faltam do empurrão de um golpe bloqueado (o direcional não anda, a guarda fica). */
  private blockTimer = 0;
  /** O pico do passo do golpe em curso (m/s): o da tabela, ou o do contra-golpe, que puxa até o alvo. */
  private lungePeak = 0;
  /** Para onde o contra-golpe puxa (o alvo, no começo do golpe); null nos outros. */
  private pullAt: { x: number; z: number } | null = null;
  private readonly standHalf = cfg.height / 2 - cfg.radius;
  private readonly crouchHalf = cfg.crouchHeight / 2 - cfg.radius;
  private halfHeight = this.standHalf;
  private readonly wish = new THREE.Vector3();
  private sprinting = false;
  /** Para onde ela se vira sozinha, parada (o alvo de um gesto); null = nada. */
  private turnGoal: number | null = null;
  /** A parede mais de frente batida no último movimento (normal horizontal), e se já estava nela. */
  private wallHit: { x: number; z: number } | null = null;
  private againstWall = false;

  // Borda atual
  private readonly ledgePoint = new THREE.Vector3(); // ponto na quina (topo da parede)
  private readonly ledgeNormal = new THREE.Vector3(); // normal horizontal da parede (aponta para fora)
  private readonly climbFrom = new THREE.Vector3();
  private readonly climbTo = new THREE.Vector3();
  private climbT = 0;

  constructor(
    private readonly physics: Physics,
    spawn: THREE.Vector3,
    visual: THREE.Object3D = makePlaceholderMesh(),
  ) {
    const world = physics.world;
    this.body = world.createRigidBody(
      RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(
        spawn.x,
        spawn.y + this.standHalf + cfg.radius,
        spawn.z,
      ),
    );
    this.collider = world.createCollider(RAPIER.ColliderDesc.capsule(this.standHalf, cfg.radius), this.body);

    this.cc = world.createCharacterController(0.02);
    this.cc.setUp({ x: 0, y: 1, z: 0 });
    this.cc.enableAutostep(cfg.stepHeight, 0.2, true);
    this.cc.enableSnapToGround(0.3);
    this.cc.setMaxSlopeClimbAngle(THREE.MathUtils.degToRad(cfg.maxSlopeDeg));
    this.cc.setMinSlopeSlideAngle(THREE.MathUtils.degToRad(cfg.maxSlopeDeg + 5));
    this.cc.setApplyImpulsesToDynamicBodies(true);
    this.cc.setCharacterMass(70);

    this.object.add(visual);
    this.readFeet(this.currPos);
    this.prevPos.copy(this.currPos);
  }

  /** Tempo no ar (s); 0 no chão. */
  get airborneTime(): number {
    return this.airTime;
  }

  /** Progresso do rolamento (0 a 1). */
  get rollProgress(): number {
    return this.state === 'roll' ? this.rollT : 0;
  }

  /** No meio do rolamento: nenhum golpe a acerta (a esquiva). */
  get dodging(): boolean {
    return this.state === 'roll' && this.rollT >= cfg.rollIframes[0] && this.rollT <= cfg.rollIframes[1];
  }

  /** Ainda sendo empurrada por um golpe. */
  get staggered(): boolean {
    return this.knockTimer > 0;
  }

  /** Andando de guarda: a mira travada, sem correr, no chão ou no ar. */
  get guarding(): boolean {
    return this.lockTarget !== null && this.state === 'move' && !this.sprinting;
  }

  /**
   * A guarda e o rolamento, para os golpes dos inimigos (combat/defense.ts). A frente é a mesma dos
   * golpes dela: (sen, cos) do `facing`.
   */
  get defense(): NagiDefense {
    return this.guard.defense(Math.sin(this.facing), Math.cos(this.facing), this.state === 'roll' ? this.rollT : null);
  }

  /** A Guarda levantada (aparo ou bloqueio): para a animação. */
  get guardRaised(): boolean {
    return this.guard.raised;
  }

  /** A guarda quebrou: atordoada, sem agir (para a animação). */
  get guardBroken(): boolean {
    return this.guard.broken;
  }

  /** Os contadores da guarda (aparos, bloqueios, quebras, esquivas perfeitas): o animador toca o pulso quando mudam. */
  get guardEvents(): Guard {
    return this.guard;
  }

  /** Progresso do golpe atual (0 a 1). */
  get attackProgress(): number {
    return this.state === 'attack' ? this.attackT : 0;
  }

  /** Progresso do mortal no ar (0 a 1); 0 quando não está dando mortal. */
  get flipProgress(): number {
    return Math.max(0, this.flipT);
  }

  /** Progresso da subida da borda (0 a 1). */
  get climbProgress(): number {
    return this.state === 'climb' ? this.climbT : 0;
  }

  /** Passo fixo. `cameraYaw` define o que é "frente" para o input. */
  fixedUpdate(dt: number, input: Input, cameraYaw: number): void {
    // Direção desejada relativa à câmera
    const sin = Math.sin(cameraYaw);
    const cos = Math.cos(cameraYaw);
    // frente da câmera = (-sin, 0, -cos); direita = (cos, 0, -sin)
    this.wish.set(
      input.move.x * cos - input.move.y * sin,
      0,
      -input.move.x * sin - input.move.y * cos,
    );
    if (this.wish.lengthSq() > 1) this.wish.normalize();
    this.heading = this.wish.lengthSq() > 0.01 ? Math.atan2(this.wish.x, this.wish.z) : null;
    this.waterDepth = this.waterDepthAt ? Math.max(0, this.waterDepthAt(this.currPos.x, this.currPos.y, this.currPos.z)) : 0;
    this.wallPush = null;
    this.prevFacing = this.facing;
    this.shimmyVelocity = 0;
    this.grabCooldown = Math.max(0, this.grabCooldown - dt);
    this.rollCooldown = Math.max(0, this.rollCooldown - dt);
    this.comboPause = Math.max(0, this.comboPause - dt);
    this.knockTimer = Math.max(0, this.knockTimer - dt);
    this.blockTimer = Math.max(0, this.blockTimer - dt);
    this.updateGuard(dt, input);
    // De guarda não se corre
    this.sprinting = input.sprint && !this.guard.raised;

    if (this.state !== 'move') this.turnGoal = null;
    // Montada, quem a leva é o Mogu: o Ride põe o corpo no assento a cada passo (ride())
    if (this.state === 'ride') return;
    if (this.state === 'roll') this.updateRoll(dt, input);
    else if (this.state === 'attack') this.updateAttack(dt, input);
    else if (this.state === 'hang') this.updateHang(dt, input);
    else if (this.state === 'climb') this.updateClimb(dt);
    else this.updateMove(dt, input);
    // Pular, rolar, agachar ou atacar baixa a guarda já neste passo: os golpes dos inimigos vêm depois
    if (this.guard.raised && !this.canGuard()) this.guard.fixedUpdate(0, false, false, false);

    const target = this.crouching ? 1 : 0;
    this.crouchBlend += (target - this.crouchBlend) * Math.min(1, dt * 14);
  }

  // ---------- guarda ----------

  /** De pé no chão, se movendo (sem golpe, rolamento, borda nem Mogu), sem agachar e sem empurrão. */
  private canGuard(): boolean {
    return this.state === 'move' && this.grounded && !this.crouching && this.knockTimer <= 0 && !this.jumpRising;
  }

  /**
   * A Guarda: o aperto abre a janela do aparo, segurando ela bloqueia. Apertada sem poder (no ar,
   * rolando, no começo de um golpe), o aperto fica guardado no Input e vale assim que der.
   */
  private updateGuard(dt: number, input: Input): void {
    let pressed = false;
    // No fim de um golpe (onde o direcional já solta), apertar Guarda solta o golpe e levanta a guarda
    const def = this.attack;
    if (this.state === 'attack' && this.grounded && !def.air && !def.plunge && this.attackT >= attackConfig.moveCancelAt && input.consume('guard')) {
      this.state = 'move';
      this.attackQueued = false;
      pressed = true;
    }
    // Agachada, o aperto a levanta (se houver espaço) para guardar
    if (this.state === 'move' && this.grounded && this.crouching && this.knockTimer <= 0 && !this.guard.broken && input.consume('guard')) {
      pressed = this.setCrouch(false);
    }
    const can = this.canGuard();
    if (can && !pressed) pressed = input.consume('guard');
    const still = this.wish.lengthSq() < 0.01 && Math.hypot(this.velocity.x, this.velocity.z) < 0.5;
    this.guard.fixedUpdate(dt, !!input.guardHeld, pressed, can, still);
  }

  /**
   * Um golpe bloqueado (o main, com o `outcome` 'blocked'): um empurrão menor, sem pulinho, que
   * desliza no chão e vai sumindo sozinho por `knockTime`. Não tira o controle nem baixa a guarda
   * (rolar e atacar ainda respondem); a guarda quebrada freia do mesmo jeito (o `guard.broken`
   * segura o resto). Fora do movimento (rolando, montada, pendurada), é o `knock` de sempre.
   */
  shove(dx: number, dz: number, speed: number): void {
    if (this.state !== 'move') return this.knock(dx, dz, speed);
    const len = Math.hypot(dx, dz) || 1;
    this.velocity.x = (dx / len) * speed;
    this.velocity.z = (dz / len) * speed;
    this.blockTimer = cfg.knockTime;
  }

  // ---------- estado: mover ----------

  private updateMove(dt: number, input: Input): void {
    // Empurrada por um golpe, ou com a guarda quebrada: o direcional não manda e nada começa até passar
    const broken = this.guard.broken;
    if (this.knockTimer > 0 || broken) {
      this.wish.set(0, 0, 0);
      this.heading = null;
    }
    const free = this.knockTimer <= 0 && !broken;
    // Bloqueou um golpe: o empurrão menor vai sumindo, mas rolar e atacar ainda respondem
    const pushed = this.blockTimer > 0;
    // Rolar (só no chão; apertado no ar, fica guardado e sai ao pousar)
    if (free && this.grounded && this.rollCooldown <= 0 && input.consume('roll')) {
      this.startRoll();
      this.updateRoll(dt);
      return;
    }

    // Atacar (só no chão; agachada, levanta para golpear se houver espaço)
    // Atacar: o contexto escolhe o golpe. Agachada, rasteira (sem levantar); logo depois do 2º
    // golpe, o giro; correndo, o corte em avanço; senão, o começo do combo
    if (free && this.grounded && input.consume('attack')) {
      const speed = Math.hypot(this.velocity.x, this.velocity.z);
      // Com a janela do contra-golpe aberta (aparou, ou esquivou no último instante), sai o contra-golpe
      if (this.guard.counterReady && this.setCrouch(false)) {
        this.guard.consumeCounter();
        this.startAttack('riposte');
      } else if (this.crouching && !input.sprint) this.startAttack('sweep');
      else if (this.setCrouch(false)) this.startAttack(this.comboPause > 0 ? 'spin' : speed > attackConfig.dashFrom ? 'dash' : 'slash1');
      if (this.state === 'attack') {
        this.updateAttack(dt, input);
        return;
      }
    }

    // Agachar (só no chão); correr ou pular levanta, se houver espaço
    // Agachar no chão alterna; no ar, mergulha com a lâmina para baixo
    if (!broken && input.consume('crouch')) {
      if (this.grounded) this.setCrouch(!this.crouching);
      else if (this.airTime > attackConfig.airAfter) {
        this.startAttack('plunge');
        this.updateAttack(dt, input);
        return;
      }
    }
    // Atacar no ar: até dois cortes por pulo
    if (free && !this.grounded && this.airTime > attackConfig.airAfter && this.airAttacksLeft > 0 && input.consume('attack')) {
      this.startAttack(this.airAttacksLeft === attackConfig.airAttacks ? 'air1' : 'air2');
      this.updateAttack(dt, input);
      return;
    }
    if (this.crouching && input.sprint) this.setCrouch(false);

    // De guarda (mira travada, sem correr) ela anda mais devagar, encarando o alvo
    let gait = this.crouching ? cfg.crouchSpeed : input.sprint ? cfg.runSpeed : input.walk ? cfg.walkSpeed : this.lockTarget ? cfg.guardSpeed : cfg.jogSpeed;
    // Com a Guarda levantada, devagar e sem correr
    if (this.guard.raised) gait = Math.min(gait, defenseConfig.guardSpeed);
    const speed = gait * this.wadeFactor();

    // Velocidade horizontal: vai até o alvo como vetor (a diagonal não acelera mais que a reta).
    // Arrancar, soltar e inverter têm taxas diferentes: é daí que vem a sensação de peso.
    const hasInput = this.wish.lengthSq() > 1e-4;
    const against = this.velocity.x * this.wish.x + this.velocity.z * this.wish.z < 0;
    let rate = !hasInput ? cfg.deceleration : against ? cfg.turnDeceleration : cfg.acceleration;
    if (!this.grounded) rate *= cfg.airControl;
    // O empurrão do golpe vai sumindo sozinho, sem o atrito todo de quem solta o direcional
    if (!free || pushed) rate = cfg.deceleration * 0.6;
    this.landSlowTimer = Math.max(0, this.landSlowTimer - dt);
    if (this.landSlowTimer > 0 && hasInput) rate *= 0.4; // recuperando de um pouso pesado
    const goal = pushed ? 0 : speed;
    const dx = this.wish.x * goal - this.velocity.x;
    const dz = this.wish.z * goal - this.velocity.z;
    const dist = Math.hypot(dx, dz);
    const maxDelta = rate * dt;
    if (dist <= maxDelta) {
      this.velocity.x += dx;
      this.velocity.z += dz;
    } else {
      this.velocity.x += (dx / dist) * maxDelta;
      this.velocity.z += (dz / dist) * maxDelta;
    }

    // Gravidade e pulo
    const wasGrounded = this.grounded;
    this.airTime = this.grounded ? 0 : this.airTime + dt;
    const canJump = this.grounded || this.airTime < cfg.coyoteTime;
    if (free && canJump && input.consume('jump') && (!this.crouching || this.setCrouch(false))) {
      this.jump();
    } else if (free && !canJump && this.airJumpsLeft > 0 && !this.groundIsClose() && input.consume('jump')) {
      // Segundo pulo, no ar, com mortal
      this.velocity.y = Math.sqrt(2 * cfg.gravity * cfg.airJumpHeight);
      this.airJumpsLeft--;
      this.jumpRising = true;
      this.flipT = 0;
    }
    if (this.flipT >= 0) {
      this.flipT += dt / cfg.flipTime;
      if (this.flipT >= 1) this.flipT = -1;
    }
    // Altura variável: soltar o botão durante a subida corta o pulo
    if (this.jumpRising) {
      if (this.velocity.y <= 0) this.jumpRising = false;
      else if (!input.jumpHeld) {
        this.velocity.y *= cfg.jumpCutScale;
        this.jumpRising = false;
      }
    }
    const fallSpeed = this.applyGravity(dt);
    const pushing = Math.hypot(this.velocity.x, this.velocity.z);
    const next = this.moveWithCollision(dt, wasGrounded);
    // Contra uma parede: empurrando o comando nela (a mão encosta), ou batendo nela correndo
    const wall = this.wallHit;
    const wishLen = this.wish.length();
    if (wall && this.grounded && wishLen > 0.3 && (this.wish.x * wall.x + this.wish.z * wall.z) / wishLen < -0.7) this.wallPush = wall;
    if (wall && !this.againstWall && pushing > WALL_BUMP_SPEED) this.wallBumps++;
    this.againstWall = !!wall;

    // Pouso: guarda o impacto; se for pesado, perde parte da velocidade e demora a rearrancar
    if (this.grounded) {
      this.airJumpsLeft = cfg.airJumps;
      this.airAttacksLeft = attackConfig.airAttacks;
      this.flipT = -1;
    }
    if (this.grounded && !wasGrounded) {
      this.jumpRising = false;
      this.landImpact = Math.max(0, fallSpeed);
      const heavy = THREE.MathUtils.clamp((this.landImpact - cfg.landImpactMin) / 6, 0, 1);
      if (heavy > 0) {
        const keep = THREE.MathUtils.lerp(1, cfg.landSlow, heavy);
        this.velocity.x *= keep;
        this.velocity.z *= keep;
        this.landSlowTimer = cfg.landSlowTime;
      }
    }

    // Giro amortecido para a direção do input: rápido no começo, assenta suave.
    // Correndo, o giro é um pouco mais largo. De guarda, ela encara o alvo, ande para onde andar.
    const guardYaw = this.guardYaw();
    if (guardYaw !== null) {
      const diff = angleDiff(this.facing, guardYaw);
      const maxStep = cfg.maxTurnSpeed * dt;
      this.facing += THREE.MathUtils.clamp(diff * (1 - Math.exp(-dt / cfg.guardTurnTime)), -maxStep, maxStep);
      this.turnGoal = null;
    } else if (this.wish.lengthSq() > 0.01) {
      // De Guarda (sem trava) ela vira devagar: a lâmina não varre de um lado ao outro
      const raised = this.guard.raised;
      const speedT = Math.min(1, Math.hypot(this.velocity.x, this.velocity.z) / cfg.runSpeed);
      const turnTime = raised ? GUARD_TURN_TIME : cfg.turnTime * (1 + 0.6 * speedT);
      const diff = angleDiff(this.facing, Math.atan2(this.wish.x, this.wish.z));
      const maxStep = (raised ? GUARD_TURN_SPEED : cfg.maxTurnSpeed) * dt;
      this.facing += THREE.MathUtils.clamp(diff * (1 - Math.exp(-dt / turnTime)), -maxStep, maxStep);
      this.turnGoal = null;
    } else if (this.turnGoal !== null && this.grounded) {
      // Parada, virando para o alvo de um gesto: mais devagar que o giro do controle, sem pressa
      const diff = angleDiff(this.facing, this.turnGoal);
      const maxStep = TURN_TOWARD_SPEED * dt;
      this.facing += THREE.MathUtils.clamp(diff * (1 - Math.exp(-dt / TURN_TOWARD_TIME)), -maxStep, maxStep);
      if (Math.abs(diff) < 0.01) this.turnGoal = null;
    }

    // Tentar agarrar uma borda: no ar, sem subir rápido, empurrando contra a parede
    // (airTime evita agarrar num quadro isolado "no ar" enquanto anda no chão)
    if (free && !this.grounded && this.airTime > 0.08 && this.grabCooldown <= 0 && this.velocity.y < 3 && this.wish.lengthSq() > 0.1) {
      this.tryGrab(next, this.wish.clone().normalize());
    }
  }

  /** Aplica a gravidade (mais pesada na queda) e devolve a velocidade de queda resultante. */
  private applyGravity(dt: number, scale = 1): number {
    const gravity = cfg.gravity * (this.velocity.y < 0 ? cfg.fallGravityScale : 1) * scale;
    this.velocity.y = Math.max(this.velocity.y - gravity * dt, -cfg.maxFallSpeed);
    return -this.velocity.y;
  }

  /** Move a cápsula pela velocidade atual, com colisão; atualiza `grounded` e devolve a nova posição. */
  private moveWithCollision(dt: number, wasGrounded: boolean): THREE.Vector3 {
    // No chão não se empurra para baixo: a aderência (snap) já mantém os pés no piso. Empurrar
    // contra o chão fazia o Rapier devolver movimento zero em alguns passos (trancos no plano,
    // travar em escadas e rampas).
    const desiredY = wasGrounded && this.velocity.y < 0 ? 0 : this.velocity.y * dt;
    const desired = { x: this.velocity.x * dt, y: desiredY, z: this.velocity.z * dt };
    const len = Math.hypot(desired.x, desired.z);
    // Subindo uma rampa (as escadas das construções colidem como rampa): o passo já vai no plano
    // do chão, com o comprimento pedido. Só na horizontal, o Rapier o desliza pela rampa e devolve
    // ~cos²θ dele; como a velocidade é medida pelo que andou, a perda se acumulava passo a passo
    // e ela caía para menos de 1 m/s (o animador passava a andar).
    const climb = wasGrounded && this.velocity.y <= 0 && len > 1e-5 ? this.climbSlope(desired.x / len, desired.z / len) : null;
    if (climb) {
      desired.x *= climb.cos;
      desired.z *= climb.cos;
      desired.y = len * climb.sin;
    }
    this.cc.computeColliderMovement(this.collider, desired, QUERY_FLAGS);
    const moved = this.cc.computedMovement();
    // A parede mais de frente para o movimento (normal quase horizontal, contra o caminho)
    this.wallHit = null;
    if (len > 1e-5) {
      let best = -0.6;
      for (let i = 0; i < this.cc.numComputedCollisions(); i++) {
        const n = this.cc.computedCollision(i)?.normal1;
        if (!n || Math.abs(n.y) > 0.35) continue;
        const h = Math.hypot(n.x, n.z);
        const facing = (desired.x * n.x + desired.z * n.z) / (len * h);
        if (facing < best) [best, this.wallHit] = [facing, { x: n.x / h, z: n.z / h }];
      }
    }
    const t = this.body.translation();
    const next = new THREE.Vector3(t.x + moved.x, t.y + moved.y, t.z + moved.z);
    this.grounded = this.cc.computedGrounded() && !this.onSteepWall(next);
    this.standOnWater(next, t.y, dt);
    this.stepFromWater(next);
    this.body.setNextKinematicTranslation(next);

    if (this.grounded && this.velocity.y < 0) this.velocity.y = 0;
    if (this.velocity.y > 0 && moved.y < desired.y * 0.5) this.velocity.y = 0; // bateu a cabeça
    if (dt > 0) {
      // Na rampa a velocidade é a do passo ao longo dela: o encurtamento pela inclinação (cos θ)
      // não vira freio no passo seguinte; o que uma parede ou um obstáculo cortar, sim
      const along = climb ? dt * climb.cos : dt;
      this.velocity.x = moved.x / along;
      this.velocity.z = moved.z / along;
    }
    return next;
  }

  /**
   * Os mizugumo: onde `waterFloor` diz que a água a segura, ela fica de pé nela (ajusta `next`, a
   * posição do corpo depois do passo). Caindo, pousa na superfície; vindo do fundo raso, sobe até
   * ela aos poucos; subindo num pulo, a água não a segura.
   */
  private standOnWater(next: THREE.Vector3, fromY: number, dt: number): void {
    const was = this.onWater;
    this.onWater = false;
    if (!this.waterFloor || this.velocity.y > 0) return;
    const floor = this.waterFloor(next.x, next.z);
    if (floor === null) return;
    const lift = this.halfHeight + cfg.radius;
    const feetNow = fromY - lift;
    const feetNext = next.y - lift;
    if (feetNow < floor - WATER_RISE_FROM) return;
    let feet: number;
    if (feetNext < floor) feet = Math.max(feetNext, Math.min(floor, feetNow + WATER_RISE_SPEED * dt));
    else if (was && feetNext < floor + WATER_SNAP) feet = floor;
    else return;
    next.y = feet + lift;
    this.grounded = true;
    this.onWater = true;
  }

  /**
   * Os mizugumo: de pé na água e contra a beira de um degrau baixo (o topo de um toco de coluna), ela
   * sobe andando, como no chão. O autostep do Rapier não age aqui: a água não é colisor, e para ele
   * ela está no ar. Um raio para baixo logo depois da beira acha o topo; plano, até `stepHeight`
   * acima dos pés e com espaço para a cápsula em cima, os pés sobem até ele (o passo seguinte já anda
   * por cima). Parede mais alta que isso: nada (pula-se, como antes).
   */
  private stepFromWater(next: THREE.Vector3): void {
    const wall = this.wallHit;
    if (!this.onWater || !wall) return;
    const feet = next.y - this.halfHeight - cfg.radius;
    const ahead = cfg.radius + 0.1;
    const from = feet + cfg.stepHeight + 0.05;
    const hit = this.physics.world.castRayAndGetNormal(
      new RAPIER.Ray({ x: next.x - wall.x * ahead, y: from, z: next.z - wall.z * ahead }, { x: 0, y: -1, z: 0 }),
      cfg.stepHeight + 0.05,
      true,
      QUERY_FLAGS,
      undefined,
      this.collider,
    );
    if (!hit || hit.normal.y < Math.cos(THREE.MathUtils.degToRad(cfg.maxSlopeDeg))) return;
    const top = from - hit.timeOfImpact;
    if (top <= feet + 0.01 || top > feet + cfg.stepHeight) return;
    const center = { x: next.x, y: top + 0.02 + cfg.radius + this.halfHeight, z: next.z };
    if (!this.isFree(center, this.halfHeight)) return;
    next.y = center.y;
    this.onWater = false;
    this.grounded = true;
  }

  /**
   * A rampa subível logo à frente dos pés, na direção (dx, dz) (unitária): seno e cosseno da
   * subida. null no plano, na descida, em parede ou rampa íngreme demais.
   */
  private climbSlope(dx: number, dz: number): { sin: number; cos: number } | null {
    const t = this.body.translation();
    const feetY = t.y - this.halfHeight - cfg.radius;
    const ahead = cfg.radius * 0.5;
    const hit = this.physics.world.castRayAndGetNormal(
      new RAPIER.Ray({ x: t.x + dx * ahead, y: feetY + 0.5, z: t.z + dz * ahead }, { x: 0, y: -1, z: 0 }),
      0.9,
      true,
      QUERY_FLAGS,
      undefined,
      this.collider,
    );
    if (!hit) return null;
    const n = hit.normal;
    if (n.y < Math.cos(THREE.MathUtils.degToRad(cfg.maxSlopeDeg)) || n.y > 0.995) return null;
    // Quanto o chão sobe por metro andado nessa direção
    const rise = -(n.x * dx + n.z * dz) / n.y;
    if (rise <= 0) return null;
    const cos = 1 / Math.hypot(1, rise);
    return { sin: rise * cos, cos };
  }

  /**
   * O Rapier dá `grounded` em qualquer contato com normal um tiquinho para cima, até numa parede
   * de terreno de 80° (no heightfield, um paredão é uma rampa de 1 célula). Encostada nela, ela
   * "pisava" a parede e pulava de novo: subia qualquer paredão pulando. Aqui, raios curtos para
   * baixo no centro e em volta (a 0,95 do raio): se algum acha chão pisável logo abaixo dos pés, é
   * chão; se nenhum acha, mas algum bate em chão íngreme demais (acima de STEEP_WALL_DEG), é parede.
   * Sem nada abaixo (na quina de uma caixa) fica o que o Rapier disse. Conta corpos dinâmicos (a
   * jangada é chão).
   */
  private onSteepWall(at: THREE.Vector3): boolean {
    const feetY = at.y - this.halfHeight - cfg.radius;
    const world = this.physics.world;
    let steep = false;
    for (let i = -1; i < 8; i++) {
      const a = (i * Math.PI) / 4;
      const off = i < 0 ? 0 : cfg.radius * 0.95;
      const ray = new RAPIER.Ray({ x: at.x + Math.cos(a) * off, y: feetY + 0.3, z: at.z + Math.sin(a) * off }, { x: 0, y: -1, z: 0 });
      const hit = world.castRayAndGetNormal(ray, 0.9, true, STEEP_FLAGS, undefined, this.collider);
      if (!hit) continue;
      // Começando dentro de um sólido (afundada no chão) não há normal: conta como chão
      if (hit.normal.y >= STEEP_WALL_COS || hit.timeOfImpact < 1e-4) return false;
      steep = true;
    }
    return steep;
  }

  /**
   * Os pés dela estão sobre um corpo que se move (a jangada, as tábuas que boiam: world/floaters.ts)?
   * Raios curtos para baixo no centro e em volta, como em `onSteepWall`: basta um bater num corpo que
   * não é fixo. Lugar assim não serve de "último lugar seco" (player/deep-water-guard.ts).
   */
  standingOnMover(): boolean {
    const t = this.body.translation();
    const feetY = t.y - this.halfHeight - cfg.radius;
    const world = this.physics.world;
    for (let i = -1; i < 8; i++) {
      const a = (i * Math.PI) / 4;
      const off = i < 0 ? 0 : cfg.radius * 0.95;
      const ray = new RAPIER.Ray({ x: t.x + Math.cos(a) * off, y: feetY + 0.3, z: t.z + Math.sin(a) * off }, { x: 0, y: -1, z: 0 });
      const hit = world.castRay(ray, 0.6, true, STEEP_FLAGS, undefined, this.collider);
      const body = hit?.collider.parent();
      if (body && !body.isFixed()) return true;
    }
    return false;
  }

  /** Caindo e já quase no chão? Aí o aperto de pulo fica guardado para o pulo normal ao pousar. */
  private groundIsClose(): boolean {
    if (this.velocity.y >= 0) return false;
    const t = this.body.translation();
    const feetY = t.y - this.halfHeight - cfg.radius;
    const hit = this.physics.world.castRay(
      new RAPIER.Ray({ x: t.x, y: feetY + 0.05, z: t.z }, { x: 0, y: -1, z: 0 }),
      0.45,
      true,
      QUERY_FLAGS,
      undefined,
      this.collider,
    );
    return hit !== null;
  }

  // ---------- estado: atacando ----------

  /** O golpe em curso (ou o último). */
  get attack(): AttackDef {
    return ATTACKS[this.attackId];
  }

  /** O clipe do golpe em curso, para a animação. */
  get attackClip(): AttackDef['clip'] {
    return ATTACKS[this.attackId].clip;
  }

  private startAttack(id: AttackId): void {
    this.state = 'attack';
    this.attackId = id;
    this.attackIndex = ATTACKS[id].step;
    this.attackCount++;
    this.attackT = 0;
    this.attackQueued = false;
    this.attackHitsDone = 0;
    const def = ATTACKS[id];
    this.lungePeak = def.lunge;
    this.pullAt = null;
    if (def.pull) this.aimPull(def, def.pull);
    if (def.air || def.plunge) {
      // No ar: o mortal acaba; o corte segura a queda (a subida que sobra fica pequena)
      this.flipT = -1;
      this.jumpRising = false;
    }
    if (def.air) {
      this.airAttacksLeft = Math.max(0, this.airAttacksLeft - 1);
      this.velocity.y = THREE.MathUtils.clamp(this.velocity.y, -0.2, 1.2);
    }
    if (def.plunge) {
      this.plungeClock = 0;
      this.plungeImpact = -1;
      this.airAttacksLeft = 0;
    }
  }

  /**
   * O contra-golpe puxa até o alvo: a trava de mira, ou o alvo vivo mais perto em volta do comando
   * (ou da frente dela). O pico do passo sai da distância, para ela parar com o alvo ao alcance.
   * Sem alvo, o passo é o da tabela.
   */
  private aimPull(def: AttackDef, pull: number): void {
    const p = this.currPos;
    let goal: { x: number; z: number; radius: number } | null = null;
    if (this.lockTarget) goal = { x: this.lockTarget.x, z: this.lockTarget.z, radius: PULL_LOCK_RADIUS };
    else if (this.combatTargets) {
      const aim = this.wish.lengthSq() > 0.01 ? Math.atan2(this.wish.x, this.wish.z) : this.facing;
      const ax = Math.sin(aim);
      const az = Math.cos(aim);
      let best = Infinity;
      for (const t of this.combatTargets.all) {
        if (!t.alive) continue;
        const dx = t.position.x - p.x;
        const dz = t.position.z - p.z;
        const d = Math.hypot(dx, dz);
        if (d < 1e-3 || d - t.radius - PULL_STOP > pull || (dx * ax + dz * az) / d < PULL_CONE_COS || d >= best) continue;
        best = d;
        goal = { x: t.position.x, z: t.position.z, radius: t.radius };
      }
    }
    if (!goal) return;
    const dist = Math.hypot(goal.x - p.x, goal.z - p.z);
    const travel = THREE.MathUtils.clamp(dist - goal.radius - PULL_STOP, 0, pull);
    // O passo em arco anda pico × duração do trecho × 2/π
    const [from, to] = def.lungeAt;
    this.lungePeak = travel / (def.time * (to - from) * (2 / Math.PI));
    this.pullAt = { x: goal.x, z: goal.z };
  }

  /** Pulo do chão (o botão, ou soltando um golpe). */
  private jump(): void {
    this.velocity.y = Math.sqrt(2 * cfg.gravity * cfg.jumpHeight);
    this.airTime = cfg.coyoteTime; // impede pulo duplo via coyote
    this.jumpRising = true;
    this.jumpCount++;
  }

  private updateAttack(dt: number, input: Input): void {
    const def = this.attack;
    if (def.plunge) return this.updatePlunge(dt, input);
    // Rolar cancela o golpe a qualquer momento (no chão): a esquiva tem que responder
    if (this.grounded && this.rollCooldown <= 0 && input.consume('roll')) {
      this.startRoll();
      this.updateRoll(dt);
      return;
    }
    if (def.air) return this.updateAirAttack(dt, input, def);
    if (def.next && input.consume('attack')) this.attackQueued = true;
    this.attackT = Math.min(1, this.attackT + dt / def.time);
    const t = this.attackT;
    const fx = Math.sin(this.facing);
    const fz = Math.cos(this.facing);

    // Depois do acerto, pular solta o golpe (a recuperação não prende)
    const lastHit = def.hits[def.hits.length - 1];
    if (this.grounded && t >= lastHit + attackConfig.jumpCancelAfter && input.consume('jump')) {
      this.state = 'move';
      this.jump();
      this.updateMove(dt, input);
      return;
    }

    // No começo do golpe ainda dá para mirar com o direcional (com a mira travada, no alvo)
    this.aimAttack(t, dt);

    // Passo à frente junto com o golpe: sobe e desce como um arco
    const [from, to] = def.lungeAt;
    const along = THREE.MathUtils.clamp((t - from) / (to - from), 0, 1);
    const lunge = def.lungeShape === 'carry' ? this.lungePeak * (1 - along * along * (3 - 2 * along)) : this.lungePeak * Math.sin(Math.PI * along);
    this.velocity.x = fx * lunge;
    this.velocity.z = fz * lunge;

    const wasGrounded = this.grounded;
    this.airTime = this.grounded ? 0 : this.airTime + dt;
    this.applyGravity(dt);
    this.moveWithCollision(dt, wasGrounded);

    while (this.attackHitsDone < def.hits.length && t >= def.hits[this.attackHitsDone]) {
      this.attackHitsDone++;
      this.strike(def, Math.sin(this.facing), Math.cos(this.facing));
    }

    if (this.attackQueued && def.next && t >= def.chainAt) this.startAttack(def.next);
    else if (t >= 1 || this.airTime > 0.15) {
      // Acabou (ou o chão sumiu). O 2º golpe terminado abre a pausa do giro
      this.state = 'move';
      if (t >= 1 && this.attackId === 'slash2') this.comboPause = attackConfig.pauseWindow;
    }
    // No fim da recuperação, o direcional já leva embora
    else if (!this.attackQueued && t >= attackConfig.moveCancelAt && this.wish.lengthSq() > 0.09) this.state = 'move';
  }

  /** Golpe no ar: segura a queda, avança um pouco, e pousar o termina. Agachar vira o mergulho. */
  private updateAirAttack(dt: number, input: Input, def: AttackDef): void {
    if (this.airTime > attackConfig.airAfter && input.consume('crouch')) {
      this.startAttack('plunge');
      this.updatePlunge(dt, input);
      return;
    }
    if (def.next && this.airAttacksLeft > 0 && input.consume('attack')) this.attackQueued = true;
    this.attackT = Math.min(1, this.attackT + dt / def.time);
    const t = this.attackT;
    const fx = Math.sin(this.facing);
    const fz = Math.cos(this.facing);
    this.aimAttack(t, dt);
    // Leva parte do embalo e soma o avanço do golpe
    const [from, to] = def.lungeAt;
    const lunge = def.lunge * Math.sin(Math.PI * THREE.MathUtils.clamp((t - from) / (to - from), 0, 1));
    const keep = Math.exp(-3 * dt);
    this.velocity.x = this.velocity.x * keep + fx * lunge * (1 - keep);
    this.velocity.z = this.velocity.z * keep + fz * lunge * (1 - keep);
    const wasGrounded = this.grounded;
    this.airTime = this.grounded ? 0 : this.airTime + dt;
    const fallSpeed = this.applyGravity(dt, attackConfig.airGravity);
    this.moveWithCollision(dt, wasGrounded);
    while (this.attackHitsDone < def.hits.length && t >= def.hits[this.attackHitsDone]) {
      this.attackHitsDone++;
      this.strike(def, fx, fz);
    }
    if (this.grounded && !wasGrounded) {
      // Pousou no meio: o golpe acaba e o pouso é o de sempre
      this.landImpact = Math.max(0, fallSpeed);
      this.state = 'move';
    } else if (this.attackQueued && def.next && t >= def.chainAt) this.startAttack(def.next);
    else if (t >= 1) this.state = 'move';
  }

  /**
   * Mergulho: suspensa um instante erguendo a lâmina, desce rápido com ela para baixo e, ao tocar o
   * chão, acerta tudo em volta e levanta. O progresso do clipe: 0 a 0,3 preparando, 0,3 a 0,5
   * descendo (fica em 0,5 até tocar o chão), 0,5 a 1 o impacto e o levantar.
   */
  private updatePlunge(dt: number, input: Input): void {
    const def = this.attack;
    const wasGrounded = this.grounded;
    this.velocity.x = 0;
    this.velocity.z = 0;
    if (this.plungeImpact < 0) {
      this.plungeClock += dt;
      const windup = attackConfig.plungeWindup;
      if (this.plungeClock < windup) {
        this.velocity.y = 0.6;
        this.attackT = 0.3 * (this.plungeClock / windup);
      } else {
        this.velocity.y = -attackConfig.plungeSpeed;
        this.attackT = Math.min(0.5, 0.3 + ((this.plungeClock - windup) / 0.15) * 0.2);
      }
      this.airTime = this.grounded ? 0 : this.airTime + dt;
      this.moveWithCollision(dt, wasGrounded && this.plungeClock >= windup);
      if (this.grounded && this.plungeClock >= windup) {
        // Tocou o chão: o pouso pesa e a lâmina acerta tudo em volta
        this.plungeImpact = 0;
        this.landImpact = attackConfig.plungeSpeed;
        this.velocity.y = 0;
        this.plungeFrom = this.attackT;
        this.strike(def, Math.sin(this.facing), Math.cos(this.facing));
      }
      return;
    }
    // Levantando do impacto: rolar já solta
    if (this.rollCooldown <= 0 && input.consume('roll')) {
      this.startRoll();
      this.updateRoll(dt);
      return;
    }
    this.plungeImpact += dt;
    this.attackT = Math.min(1, this.plungeFrom + (1 - this.plungeFrom) * (this.plungeImpact / def.time));
    this.applyGravity(dt);
    this.moveWithCollision(dt, wasGrounded);
    if (this.attackT >= 1) this.state = 'move';
  }

  /** Para onde ela encara de guarda (o alvo travado), ou null: correndo, sem mira, rente ao alvo. */
  private guardYaw(): number | null {
    if (!this.lockTarget || this.sprinting) return null;
    const dx = this.lockTarget.x - this.currPos.x;
    const dz = this.lockTarget.z - this.currPos.z;
    return dx * dx + dz * dz > 0.04 ? Math.atan2(dx, dz) : null;
  }

  /**
   * No começo do golpe ela ainda mira: no alvo do contra-golpe, no alvo travado, ou para onde o
   * direcional aponta.
   */
  private aimAttack(t: number, dt: number): void {
    if (t >= attackConfig.aimUntil) return;
    let goal: number | null = null;
    const at = this.pullAt ?? this.lockTarget;
    if (at) {
      const dx = at.x - this.currPos.x;
      const dz = at.z - this.currPos.z;
      if (dx * dx + dz * dz > 0.04) goal = Math.atan2(dx, dz);
    }
    if (goal === null && this.wish.lengthSq() > 0.01) goal = Math.atan2(this.wish.x, this.wish.z);
    if (goal === null) return;
    const maxStep = cfg.maxTurnSpeed * dt;
    this.facing += THREE.MathUtils.clamp(angleDiff(this.facing, goal), -maxStep, maxStep);
  }

  /**
   * Leva um golpe: um empurrão de `speed` m/s na direção (dx, dz), que sai do golpe ou do rolamento
   * em curso e tira o controle por `knockTime`. Montada ou pendurada, nada acontece.
   */
  knock(dx: number, dz: number, speed: number, lift = 0): void {
    if (this.state === 'ride' || this.state === 'hang' || this.state === 'climb') return;
    const len = Math.hypot(dx, dz) || 1;
    if (this.state === 'roll') {
      this.rollCooldown = cfg.rollCooldown;
      this.setCrouch(false);
    }
    this.state = 'move';
    this.attackQueued = false;
    this.flipT = -1;
    this.jumpRising = false;
    this.velocity.x = (dx / len) * speed;
    this.velocity.z = (dz / len) * speed;
    if (lift > 0) this.velocity.y = Math.max(this.velocity.y, lift);
    this.knockTimer = cfg.knockTime;
    this.blockTimer = 0;
    this.knocks++;
  }

  /** O golpe acerta: empurra o que for empurrável dentro do alcance, à frente. */
  private strike(def: AttackDef, fx: number, fz: number): void {
    const t = this.body.translation();
    const center = { x: t.x + fx * def.reach, y: t.y + def.height, z: t.z + fz * def.reach };
    const around = !!def.around;
    if (around) this.sweepingStrikes++;
    let shape = this.hitShapes.get(def.radius);
    if (!shape) this.hitShapes.set(def.radius, (shape = new RAPIER.Ball(def.radius)));
    // Primeiro junta os corpos, depois empurra: o Rapier não deixa mexer num corpo no meio da consulta
    const struck = new Map<number, RAPIER.RigidBody>();
    this.physics.world.intersectionsWithShape(
      center,
      IDENTITY,
      shape,
      (collider) => {
        const body = collider.parent();
        if (body && body.isDynamic()) struck.set(body.handle, body);
        return true;
      },
      RAPIER.QueryFilterFlags.EXCLUDE_SENSORS,
    );
    for (const body of struck.values()) {
      const push = body.mass() * def.knockback;
      // Em volta (o giro): para fora dela; senão, para a frente
      let [dx, dz] = [fx, fz];
      if (around) {
        const b = body.translation();
        const len = Math.hypot(b.x - t.x, b.z - t.z) || 1;
        [dx, dz] = [(b.x - t.x) / len, (b.z - t.z) / len];
      }
      body.applyImpulse({ x: dx * push, y: push * def.lift, z: dz * push }, true);
      this.attackHits++;
    }
    // Os alvos de combate (bonecos, inimigos): cada um leva o golpe uma vez por acerto
    if (!this.combatTargets) return;
    for (const target of this.combatTargets.overlapSphere(center.x, center.y, center.z, def.radius)) {
      let [dx, dz] = [fx, fz];
      if (around) {
        const p = target.position;
        const len = Math.hypot(p.x - t.x, p.z - t.z);
        if (len > 1e-3) [dx, dz] = [(p.x - t.x) / len, (p.z - t.z) / len];
      }
      const counted = target.takeHit({
        damage: def.damage,
        dirX: dx,
        dirZ: dz,
        knockback: def.knockback,
        lift: def.lift,
        finisher: !!def.finisher,
        x: center.x,
        y: center.y,
        z: center.z,
        attack: this.attackId,
      });
      if (counted) this.attackHits++;
    }
  }

  // ---------- estado: rolando ----------

  /** Começa a rolar para onde o direcional aponta (ou para a frente, sem direcional). */
  private startRoll(): void {
    if (this.wish.lengthSq() > 0.01) this.rollDir.copy(this.wish).normalize();
    else this.rollDir.set(Math.sin(this.facing), 0, Math.cos(this.facing));
    this.state = 'roll';
    this.rollT = 0;
    this.rollAttack = false;
    this.jumpRising = false;
    this.landSlowTimer = 0;
    this.setCrouch(true); // cápsula baixa: rola por baixo do que só passa agachada
  }

  private updateRoll(dt: number, input?: Input): void {
    this.rollT = Math.min(1, this.rollT + dt / cfg.rollTime);
    // Atacar rolando: o aperto fica guardado e sai o corte subindo na segunda metade
    if (input?.consume('attack')) this.rollAttack = true;
    if (this.rollAttack && this.rollT >= attackConfig.rollAttackAt && this.grounded && this.setCrouch(false)) {
      this.rollAttack = false;
      this.rollCooldown = cfg.rollCooldown;
      // Esquivou no último instante: no lugar do corte subindo, o contra-golpe
      this.startAttack(this.guard.consumeCounter() ? 'riposte' : 'rising');
      this.updateAttack(dt, input!);
      return;
    }

    // Dá para curvar um pouco, não para mudar de ideia
    if (this.wish.lengthSq() > 0.01) {
      const diff = angleDiff(Math.atan2(this.rollDir.x, this.rollDir.z), Math.atan2(this.wish.x, this.wish.z));
      const maxStep = cfg.rollSteer * dt;
      this.rollDir.applyAxisAngle(UP, THREE.MathUtils.clamp(diff, -maxStep, maxStep));
    }
    const heading = Math.atan2(this.rollDir.x, this.rollDir.z);
    const turn = angleDiff(this.facing, heading);
    this.facing += THREE.MathUtils.clamp(turn, -cfg.maxTurnSpeed * dt, cfg.maxTurnSpeed * dt);

    // Sai rápido e perde velocidade na segunda metade, até a de levantar
    const speed = THREE.MathUtils.lerp(cfg.rollSpeed, cfg.rollEndSpeed, smoothstep(0.45, 1, this.rollT));
    this.velocity.x = this.rollDir.x * speed;
    this.velocity.z = this.rollDir.z * speed;

    const wasGrounded = this.grounded;
    this.airTime = this.grounded ? 0 : this.airTime + dt;
    this.applyGravity(dt);
    this.moveWithCollision(dt, wasGrounded);

    // Acabou: volta ao movimento normal. Sem espaço para levantar (rolou para baixo de algo),
    // fica agachada. Se rolar para fora de uma beirada, termina a cambalhota no ar.
    if (this.rollT >= 1) {
      this.state = 'move';
      this.rollCooldown = cfg.rollCooldown;
      this.setCrouch(false);
    }
  }

  /** Muda a altura da cápsula mantendo os pés no lugar. Retorna false se não há espaço para levantar. */
  private setCrouch(crouch: boolean): boolean {
    if (crouch === this.crouching) return true;
    const t = this.body.translation();
    const feetY = t.y - this.halfHeight - cfg.radius;
    const newHalf = crouch ? this.crouchHalf : this.standHalf;
    const center = { x: t.x, y: feetY + cfg.radius + newHalf, z: t.z };
    if (!crouch && !this.isFree(center, newHalf)) return false;
    this.collider.setHalfHeight(newHalf);
    this.halfHeight = newHalf;
    this.body.setTranslation(center, true);
    this.body.setNextKinematicTranslation(center);
    // O colisor só acompanha o corpo no próximo passo; sincroniza já para o cálculo deste quadro
    this.physics.world.propagateModifiedBodyPositionsToColliders();
    this.crouching = crouch;
    return true;
  }

  /** Verifica se uma cápsula (raio um pouco menor, para não tocar o chão) cabe ali. */
  private isFree(center: { x: number; y: number; z: number }, half: number): boolean {
    const probe = new RAPIER.Capsule(half, cfg.radius * 0.9);
    const lifted = { x: center.x, y: center.y + 0.05, z: center.z };
    return (
      this.physics.world.intersectionWithShape(lifted, IDENTITY, probe, QUERY_FLAGS, undefined, this.collider) === null
    );
  }

  // ---------- bordas ----------

  /**
   * Procura uma borda à frente: raio horizontal acha a parede, raio de cima para baixo acha o topo.
   * Se o topo estiver na altura das mãos e houver espaço em cima, a Nagi se pendura.
   */
  private tryGrab(center: THREE.Vector3, dir: THREE.Vector3): void {
    const feetY = center.y - this.halfHeight - cfg.radius;
    const ledge = this.findLedge(center.x, center.z, feetY, dir);
    if (!ledge) return;

    if (this.crouching) this.setCrouch(false);
    this.state = 'hang';
    this.grounded = false;
    this.onWater = false;
    this.velocity.set(0, 0, 0);
    this.ledgePoint.copy(ledge.point);
    this.ledgeNormal.copy(ledge.normal);
    this.facing = Math.atan2(-ledge.normal.x, -ledge.normal.z);
    this.body.setNextKinematicTranslation(this.hangCenter());
  }

  private findLedge(
    x: number,
    z: number,
    feetY: number,
    dir: THREE.Vector3,
  ): { point: THREE.Vector3; normal: THREE.Vector3 } | null {
    const world = this.physics.world;
    const chestY = feetY + cfg.ledgeMin + 0.05;
    const reach = cfg.radius + 0.45;
    const wallHit = world.castRayAndGetNormal(
      new RAPIER.Ray({ x, y: chestY, z }, { x: dir.x, y: 0, z: dir.z }),
      reach,
      true,
      QUERY_FLAGS,
      undefined,
      this.collider,
    );
    if (!wallHit || Math.abs(wallHit.normal.y) > 0.3) return null;
    const normal = new THREE.Vector3(wallHit.normal.x, 0, wallHit.normal.z).normalize();
    // Só agarra se estiver empurrando contra a parede
    if (dir.dot(normal) > -0.5) return null;

    const wall = new THREE.Vector3(x + dir.x * wallHit.timeOfImpact, 0, z + dir.z * wallHit.timeOfImpact);
    // Raio de cima para baixo, um pouco para dentro do topo
    const topY = feetY + cfg.ledgeMax + 0.3;
    const inX = wall.x - normal.x * 0.25;
    const inZ = wall.z - normal.z * 0.25;
    const range = cfg.ledgeMax - cfg.ledgeMin + 0.3;
    const topHit = world.castRayAndGetNormal(
      new RAPIER.Ray({ x: inX, y: topY, z: inZ }, { x: 0, y: -1, z: 0 }),
      range,
      true,
      QUERY_FLAGS,
      undefined,
      this.collider,
    );
    if (!topHit || topHit.normal.y < 0.8 || topHit.timeOfImpact <= 0.001) return null;
    const ledgeY = topY - topHit.timeOfImpact;
    const rel = ledgeY - feetY;
    if (rel < cfg.ledgeMin || rel > cfg.ledgeMax) return null;

    // Precisa haver espaço para ficar em pé em cima
    const standX = wall.x - normal.x * (cfg.radius + 0.15);
    const standZ = wall.z - normal.z * (cfg.radius + 0.15);
    if (!this.isFree({ x: standX, y: ledgeY + cfg.radius + this.standHalf + 0.02, z: standZ }, this.standHalf)) {
      return null;
    }
    return { point: new THREE.Vector3(wall.x, ledgeY, wall.z), normal };
  }

  private hangCenter(point = this.ledgePoint): THREE.Vector3 {
    return new THREE.Vector3(
      point.x + this.ledgeNormal.x * (cfg.radius + 0.02),
      point.y - cfg.hangDrop + cfg.radius + this.halfHeight,
      point.z + this.ledgeNormal.z * (cfg.radius + 0.02),
    );
  }

  // ---------- estado: pendurada ----------

  private updateHang(dt: number, input: Input): void {
    this.grounded = false;
    this.airTime = 0;
    this.airJumpsLeft = cfg.airJumps;
    this.flipT = -1;
    this.velocity.set(0, 0, 0);
    const n = this.ledgeNormal;

    // Soltar: C, ou empurrar para longe da parede
    if (input.consume('crouch') || this.wish.dot(n) > 0.7) {
      this.state = 'move';
      this.grabCooldown = cfg.grabCooldown;
      return;
    }

    // Subir
    if (input.consume('jump')) {
      this.state = 'climb';
      this.climbT = 0;
      const t = this.body.translation();
      this.climbFrom.set(t.x, t.y, t.z);
      this.climbTo.set(
        this.ledgePoint.x - n.x * (cfg.radius + 0.15),
        this.ledgePoint.y + cfg.radius + this.halfHeight + 0.02,
        this.ledgePoint.z - n.z * (cfg.radius + 0.15),
      );
      return;
    }

    // Andar de lado ao longo da borda (shimmy)
    const tangent = new THREE.Vector3(-n.z, 0, n.x);
    const lateral = this.wish.dot(tangent);
    if (Math.abs(lateral) > 0.2) {
      const step = tangent.multiplyScalar(lateral * cfg.shimmySpeed * dt);
      this.cc.computeColliderMovement(this.collider, { x: step.x, y: 0, z: step.z }, QUERY_FLAGS);
      const moved = this.cc.computedMovement();
      const t = this.body.translation();
      const cx = t.x + moved.x;
      const cz = t.z + moved.z;
      const feetY = this.ledgePoint.y - cfg.hangDrop;
      const ledge = this.findLedge(cx, cz, feetY, n.clone().negate());
      if (ledge && Math.abs(ledge.point.y - this.ledgePoint.y) < 0.2) {
        this.shimmyVelocity = (Math.hypot(moved.x, moved.z) / dt) * Math.sign(lateral);
        this.ledgePoint.copy(ledge.point);
        this.ledgeNormal.copy(ledge.normal);
        this.facing = Math.atan2(-ledge.normal.x, -ledge.normal.z);
        this.body.setNextKinematicTranslation(this.hangCenter());
      }
    }
  }

  // ---------- estado: subindo ----------

  private updateClimb(dt: number): void {
    this.climbT = Math.min(1, this.climbT + dt / cfg.climbTime);
    const t = this.climbT;
    const up = smoothstep(0, 0.6, t); // primeiro sobe…
    const fwd = smoothstep(0.45, 1, t); // …depois vai para cima do topo
    const p = new THREE.Vector3(
      THREE.MathUtils.lerp(this.climbFrom.x, this.climbTo.x, fwd),
      THREE.MathUtils.lerp(this.climbFrom.y, this.climbTo.y, up),
      THREE.MathUtils.lerp(this.climbFrom.z, this.climbTo.z, fwd),
    );
    this.body.setNextKinematicTranslation(p);
    if (t >= 1) {
      this.state = 'move';
      this.grounded = true;
      // Já empurrando para a frente? Sai andando em vez de parar em cima da borda.
      const forward = -(this.wish.x * this.ledgeNormal.x + this.wish.z * this.ledgeNormal.z);
      if (forward > 0.3) this.velocity.set(this.wish.x * cfg.walkSpeed, 0, this.wish.z * cfg.walkSpeed);
      else this.velocity.set(0, 0, 0);
      this.grabCooldown = cfg.grabCooldown;
    }
  }

  // ---------- render ----------

  /** Depois do physics.step(): guarda a posição para interpolar. */
  postPhysics(): void {
    this.prevPos.copy(this.currPos);
    this.readFeet(this.currPos);
    // A rampa sob os pés: quanto subiu pelo quanto andou (a autoescada vira rampa na média)
    const run = Math.hypot(this.currPos.x - this.prevPos.x, this.currPos.z - this.prevPos.z);
    const slope = this.grounded && this.state === 'move' && run > 0.005 ? THREE.MathUtils.clamp((this.currPos.y - this.prevPos.y) / run, -1.5, 1.5) : 0;
    this.groundSlope += (slope - this.groundSlope) * SLOPE_FILTER;
  }

  /** Atualiza o visual interpolando entre os dois últimos passos de física. */
  render(alpha: number): void {
    this.object.position.lerpVectors(this.prevPos, this.currPos, alpha);
    this.visualFacing = this.prevFacing + angleDiff(this.prevFacing, this.facing) * alpha;
    this.object.rotation.y = this.visualFacing;
  }

  /** Posição dos pés no último passo de física. */
  get feet(): THREE.Vector3 {
    return this.currPos;
  }

  /** Na água rasa ela anda mais devagar: de 1 (canela) até `wadeSlow` (com a água no peito). */
  private wadeFactor(): number {
    // Sobre a água (mizugumo) ela não está com as pernas dentro dela
    if (!this.waterDepthAt || !this.grounded || this.onWater) return 1;
    const f = this.currPos;
    const depth = this.waterDepthAt(f.x, f.y, f.z);
    const t = THREE.MathUtils.clamp((depth - cfg.wadeFrom) / (cfg.wadeDepth - cfg.wadeFrom), 0, 1);
    return 1 + (cfg.wadeSlow - 1) * t * t * (3 - 2 * t);
  }

  /**
   * Vira a Nagi para `yaw` (rad) aos poucos, parada: para quem ela vai fazer um gesto (a lanterna,
   * o aldeão, o Mogu). Qualquer comando de andar cancela.
   */
  turnToward(yaw: number): void {
    this.turnGoal = yaw;
  }

  /** Vira a Nagi de uma vez para `yaw` (rad), sem girar até lá. */
  face(yaw: number): void {
    this.turnGoal = null;
    this.facing = yaw;
    this.prevFacing = yaw;
    this.visualFacing = yaw;
    this.object.rotation.y = yaw;
  }

  /**
   * Nas costas do Mogu: o corpo vai direto para `at` (os pés, no assento), virada para `facing`.
   * Sem gravidade, sem pulo e sem esbarrar em nada: chamar a cada passo enquanto ela estiver montada.
   * Para descer, `teleport` (volta ao estado 'move').
   */
  ride(at: THREE.Vector3, facing: number, dt: number): void {
    if (this.crouching) this.setCrouch(false);
    this.state = 'ride';
    this.facing = facing;
    this.velocity.set((at.x - this.currPos.x) / dt, (at.y - this.currPos.y) / dt, (at.z - this.currPos.z) / dt);
    this.grounded = true;
    this.onWater = false;
    this.airTime = 0;
    this.landImpact = 0;
    this.jumpRising = false;
    this.body.setNextKinematicTranslation({ x: at.x, y: at.y + this.halfHeight + cfg.radius, z: at.z });
  }

  teleport(p: THREE.Vector3): void {
    if (this.crouching) this.setCrouch(false);
    this.turnGoal = null;
    this.state = 'move';
    this.body.setTranslation({ x: p.x, y: p.y + this.halfHeight + cfg.radius, z: p.z }, true);
    this.velocity.set(0, 0, 0);
    this.onWater = false;
    this.jumpRising = false;
    this.landSlowTimer = 0;
    this.rollCooldown = 0;
    this.knockTimer = 0;
    this.blockTimer = 0;
    this.guard.reset();
    this.airJumpsLeft = cfg.airJumps;
    this.flipT = -1;
    this.readFeet(this.currPos);
    this.prevPos.copy(this.currPos);
  }

  private readFeet(out: THREE.Vector3): void {
    const t = this.body.translation();
    out.set(t.x, t.y - this.halfHeight - cfg.radius, t.z);
  }

  dispose(): void {
    this.physics.world.removeCharacterController(this.cc);
  }
}

function angleDiff(a: number, b: number): number {
  return Math.atan2(Math.sin(b - a), Math.cos(b - a));
}

function smoothstep(e0: number, e1: number, x: number): number {
  const t = THREE.MathUtils.clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
}

/** Cápsula provisória com um "nariz" para ver a direção (fase 2 troca por modelo animado). */
function makePlaceholderMesh(): THREE.Object3D {
  const g = new THREE.Group();
  const body = new THREE.Mesh(
    new THREE.CapsuleGeometry(cfg.radius, cfg.height - cfg.radius * 2, 6, 16),
    new THREE.MeshStandardMaterial({ color: 0x3fa34d, roughness: 0.6 }),
  );
  body.position.y = cfg.height / 2;
  body.castShadow = true;
  const nose = new THREE.Mesh(
    new THREE.BoxGeometry(0.15, 0.15, 0.3),
    new THREE.MeshStandardMaterial({ color: 0xf2d16b }),
  );
  nose.position.set(0, cfg.height * 0.78, cfg.radius);
  nose.castShadow = true;
  g.add(body, nose);
  return g;
}
