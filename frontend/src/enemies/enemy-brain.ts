import type { Hit } from '../combat/targets';
import { enemyAiConfig as cfg } from '../data/config';
import type { Site } from '../world/village-layout';
import type { Awareness, EnemyAiContext, NagiStealth, SenseReport, StealthWorld } from './enemy-ai';
import type { AttackBody } from './enemy-attacks';
import type { EnemyGround, EnemyPost } from './enemy-plan';
import type { Tactics } from './enemy-tactics';

type Point = { x: number; z: number };
type Point3 = { x: number; y: number; z: number };

/** O lado do inimigo de que a cabeça precisa (o `Enemy` serve). */
export interface BrainBody extends AttackBody {
  readonly post: EnemyPost;
  readonly ground: EnemyGround;
  readonly tactics: Tactics;
  readonly height: number;
  readonly alive: boolean;
  /** O terreno em que ele pode pisar mesmo sendo de construção (o portão do sentinela). */
  readonly homeSite: Site | undefined;
  readonly attacks: { readonly busy: boolean; choose(body: AttackBody, nagi: NagiStealth): string | null; start(id: string, body: AttackBody): boolean };
  /** Volta para a ronda pelo caminho livre. */
  resume(): void;
}

const dist = (a: Point, b: Point): number => Math.hypot(a.x - b.x, a.z - b.z);

function angleDiff(from: number, to: number): number {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

/**
 * Os inimigos de um mapa juntos: o turno de ataque (no máximo `maxAttackers` atacando ao mesmo
 * tempo) e os avisos entre vizinhos.
 */
export class EnemySquad {
  readonly brains: EnemyBrain[] = [];
  private readonly holders = new Set<EnemyBrain>();

  constructor(readonly maxAttackers = cfg.maxAttackers) {}

  join(brain: EnemyBrain): void {
    if (!this.brains.includes(brain)) this.brains.push(brain);
    brain.squad = this;
  }

  /** Pede a vez de atacar; devolve se tem (quem já tem continua tendo). */
  request(brain: EnemyBrain): boolean {
    if (this.holders.has(brain)) return true;
    if (this.holders.size >= this.maxAttackers) return false;
    this.holders.add(brain);
    return true;
  }

  release(brain: EnemyBrain): void {
    this.holders.delete(brain);
  }

  holds(brain: EnemyBrain): boolean {
    return this.holders.has(brain);
  }

  /** Quantos estão com a vez agora. */
  get attackers(): number {
    return this.holders.size;
  }

  /**
   * `from` grita: quem estiver a até `radius` m dele, de pé e com linha de visão, entra em alerta
   * sabendo que a Nagi estava em `at`. Devolve quem ouviu.
   */
  alarm(from: EnemyBrain, at: Point3, radius: number, world: StealthWorld): EnemyBrain[] {
    const a = from.body;
    const told: EnemyBrain[] = [];
    if (!a || radius <= 0) return told;
    for (const b of this.brains) {
      const o = b.body;
      if (b === from || !o || !o.alive) continue;
      if (dist(a.position, o.position) > radius) continue;
      // Ninguém sai do posto atrás dela longe demais
      if (dist(at, o.post.route[0]) > cfg.giveUp) continue;
      const ay = a.position.y + a.height * 0.9;
      const by = o.position.y + o.height * 0.9;
      if (!world.lineOfSight(a.position.x, ay, a.position.z, o.position.x, by, o.position.z)) continue;
      b.hearAlarm(at);
      told.push(b);
    }
    return told;
  }
}

/** Gerador de números do próprio inimigo (o mesmo mapa dá sempre a mesma luta). */
function rng(seed: number): () => number {
  let s = Math.floor(seed * 2654435761) >>> 0 || 1;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * A cabeça de um inimigo: o ciclo ronda → suspeita → alerta → busca → volta, a perseguição e o
 * turno de ataque (docs/design/mechanics.md, "A IA dos inimigos").
 *
 * Roda no passo fixo: lê o que ele percebeu (`SenseReport`) e deixa os objetivos de movimento
 * (`goal`, `pace`, `look`, `lookAround`) para o `Enemy.update` andar no quadro, como a ronda. Na
 * ronda e na volta (`patrolling`), quem anda é a ronda de sempre.
 */
export class EnemyBrain {
  awareness: Awareness = 'patrol';
  /** 0 a 1: em 0,5 desconfia, em 1 entra em alerta (no alerta fica em 1). */
  suspicion = 0;
  /** O ponto que interessa agora: onde viu ou ouviu algo, ou onde a Nagi foi vista por último. */
  target: Point3 | null = null;
  /** Onde a Nagi foi vista (ou sentida) por último, no alerta e na busca. */
  lastKnown: Point3 | null = null;
  /** Segundos sem vê-la (alerta). */
  unseen = 0;
  /** Segundos no estado de agora. */
  stateTime = 0;
  /** Segundos que faltam de atenção redobrada (depois de uma volta). */
  vigilance = 0;

  // O que o Enemy.update faz no quadro
  /** Para onde andar agora (o próximo canto do caminho), ou null: fica. */
  goal: Point | null = null;
  /** Velocidade desejada até o `goal` (m/s). */
  pace = 0;
  /** Para onde virar o corpo (se null, para onde anda). */
  look: Point | null = null;
  /** Olhando em volta (a cabeça varre mais e mais depressa). */
  lookAround = false;
  /** O Enemy.update não conseguiu dar o passo (parede, beira): refaz o caminho. */
  blocked = false;

  squad: EnemySquad;

  private calm = 0;
  private sinceStimulus = 0;
  private alarmClock = 0;
  private repathClock = 0;
  private route: Point[] = [];
  private routeFor: Point | null = null;
  private unreachable = false;
  private pendingRanged = false;
  private inspectBody = false;
  private readonly knownFallen: { x: number; z: number; t: number }[] = [];
  private clock = 0;
  private searchPoints: Point[] = [];
  private scanTime = 0;
  private scanBase = 0;
  private side = 1;
  private sideClock = 0;
  private rest = 0;
  private wasBusy = false;
  private holdTime = 0;
  private retreat = 0;
  private retreatTo: Point | null = null;
  private nagi: NagiStealth | null = null;
  private knockedOut = false;
  private readonly random: () => number;

  constructor(readonly body: BrainBody | null = null) {
    const p = body?.post.route[0];
    this.random = rng(p ? Math.abs(p.x * 12.9898 + p.z * 78.233) + 1 : 1);
    this.side = this.random() < 0.5 ? -1 : 1;
    this.squad = new EnemySquad();
    this.squad.join(this);
  }

  /** Seguindo a ronda de sempre (sem perseguir nem procurar). */
  get patrolling(): boolean {
    return this.awareness === 'patrol' || this.awareness === 'return';
  }

  /** Com a vez de atacar. */
  get attacking(): boolean {
    return this.squad.holds(this);
  }

  /** Para a marca acima da cabeça: 0 a 1 (alerta = 1). */
  get alertAmount(): number {
    return this.awareness === 'alert' ? 1 : this.suspicion;
  }

  /** Passo fixo: lê o que ele percebeu e decide. */
  fixedUpdate(dt: number, sense: SenseReport, ctx: EnemyAiContext): void {
    this.knockedOut = false;
    this.nagi = ctx.nagi;
    this.clock += dt;
    this.stateTime += dt;
    this.vigilance = Math.max(0, this.vigilance - dt);
    this.alarmClock -= dt;
    this.repathClock -= dt;
    this.rest -= dt;
    this.sideClock -= dt;
    this.retreat = Math.max(0, this.retreat - dt);

    // Golpe sem ninguém à vista (kunai do escuro): procura na direção de onde veio
    if (this.pendingRanged) {
      this.pendingRanged = false;
      if (!sense.sees && this.lastKnown) this.enterSearch(this.lastKnown);
    }

    const stimulus = this.feel(dt, sense);
    this.decide(dt, sense, ctx, stimulus);
    this.attackTurn(dt);
    this.plan(dt);
  }

  /** Apanhou (antes do dano): alerta na hora, virado para quem bateu. */
  onHit(hit: Hit): void {
    const p = this.body?.position;
    if (!p) return;
    const ranged = hit.attack === null;
    // Quem bateu está do lado contrário ao empurrão: perto (golpe) ou longe (kunai)
    const back = ranged ? cfg.hitGuess : 1.2;
    const at = { x: p.x - hit.dirX * back, y: p.y, z: p.z - hit.dirZ * back };
    if (this.awareness !== 'alert') this.enterAlert(at);
    else if (this.unseen > 0.3) {
      this.lastKnown = at;
      this.target = at;
    }
    this.unseen = 0;
    this.pendingRanged = ranged;
  }

  /**
   * Empurrado sem golpe (o jato do Mogu, vindo de `from`): fica desconfiado e vai ver de onde
   * veio. Em alerta ou procurando, não muda nada.
   */
  onPush(from: Point3 | null): void {
    if (this.awareness === 'alert' || this.awareness === 'search') return;
    this.suspicion = Math.max(this.suspicion, cfg.pushSuspicion);
    if (from) this.target = { x: from.x, y: from.y, z: from.z };
    if (this.target) this.enterSuspicious();
    this.sinceStimulus = 0;
  }

  /** Um vizinho gritou: ela estava em `at`. */
  hearAlarm(at: Point3): void {
    if (this.awareness !== 'alert') this.enterAlert(at, false);
    else if (this.unseen > 0) {
      this.lastKnown = { ...at };
      this.target = this.lastKnown;
      this.unseen = 0;
    }
  }

  /** Desmaiou ou afundou: larga a vez e, quando voltar, volta para a ronda mais atento. */
  knockOut(): void {
    if (this.knockedOut) return;
    this.knockedOut = true;
    this.squad.release(this);
    this.awareness = 'return';
    this.stateTime = 0;
    this.suspicion = Math.min(this.suspicion, cfg.returnSuspicion);
    this.vigilance = cfg.vigilanceTime;
    this.clearMove();
  }

  /** A suspeita: sobe com o que ele vê e ouve, desce devagar sem nada. Devolve se percebeu algo. */
  private feel(dt: number, sense: SenseReport): boolean {
    const body = this.body;
    const gain = this.vigilance > 0 ? cfg.vigilance : 1;
    let stimulus = false;
    const post = body?.post.route[0];
    // Quem desistiu não volta a correr atrás dela longe do posto
    const tooFar = (at: Point | null): boolean => !!at && !!post && dist(at, post) > cfg.giveUp;

    if (sense.sees && sense.sight > 0 && sense.seenAt && !(this.patrolling && tooFar(sense.seenAt))) {
      const range = body?.tactics.sightRange ?? 14;
      const near = body ? 1 - Math.min(1, dist(body.position, sense.seenAt) / range) : 0;
      this.suspicion += cfg.sightRate * sense.sight * (1 + cfg.nearBoost * near) * gain * dt;
      this.target = { ...sense.seenAt };
      stimulus = true;
    }
    if (sense.heard > cfg.hearFloor && sense.heardAt && !tooFar(sense.heardAt)) {
      // O ruído sozinho deixa desconfiado, mas não põe em alerta
      const cap = Math.max(this.suspicion, cfg.noiseCap);
      this.suspicion = Math.min(cap, this.suspicion + cfg.noiseGain * Math.min(1, sense.heard) * gain);
      if (!sense.sees) this.target = { ...sense.heardAt };
      stimulus = true;
    }
    // Um companheiro desmaiado à vista: vai olhar o corpo (cada um, uma vez)
    const fallen = sense.fallenAt;
    if (fallen && this.awareness !== 'alert' && this.awareness !== 'search') {
      for (let i = this.knownFallen.length - 1; i >= 0; i--) if (this.clock - this.knownFallen[i].t > cfg.fallenMemory) this.knownFallen.splice(i, 1);
      if (!this.knownFallen.some((k) => dist(k, fallen) < 2)) {
        this.knownFallen.push({ x: fallen.x, z: fallen.z, t: this.clock });
        this.suspicion = Math.max(this.suspicion, cfg.fallenSuspicion);
        if (!sense.sees) this.target = { ...fallen };
        this.inspectBody = !sense.sees;
        stimulus = true;
      }
    }

    this.sinceStimulus = stimulus ? 0 : this.sinceStimulus + dt;
    if (!stimulus && this.awareness !== 'alert' && this.sinceStimulus > cfg.holdTime) this.suspicion -= cfg.decay * dt;
    this.suspicion = Math.min(1, Math.max(0, this.suspicion));
    if (this.awareness === 'alert') this.suspicion = 1;
    return stimulus;
  }

  private decide(dt: number, sense: SenseReport, ctx: EnemyAiContext, stimulus: boolean): void {
    const body = this.body;
    const post = body?.post.route[0];
    switch (this.awareness) {
      case 'patrol':
      case 'return':
        if (this.suspicion >= 1) this.enterAlert(sense.seenAt ?? this.target ?? body?.position ?? null);
        else if (this.suspicion >= cfg.suspicious) this.enterSuspicious();
        else if (this.awareness === 'return' && this.backOnRoute()) {
          this.awareness = 'patrol';
          this.stateTime = 0;
        }
        break;

      case 'suspicious': {
        if (this.suspicion >= 1) {
          this.enterAlert(sense.seenAt ?? this.target);
          break;
        }
        const there = this.arrived(cfg.lookReach) || this.stateTime > cfg.lookTime;
        if (this.inspectBody && there && this.target) {
          this.enterSearch(this.target);
          break;
        }
        this.calm = stimulus ? 0 : this.calm + (there ? dt : 0);
        if (this.calm >= cfg.calmTime || this.suspicion <= 0) this.enterReturn();
        break;
      }

      case 'alert': {
        this.suspicion = 1;
        if (sense.sees && sense.seenAt) {
          this.lastKnown = { ...sense.seenAt };
          this.target = this.lastKnown;
          this.unseen = 0;
        } else this.unseen += dt;
        // Grita para os vizinhos enquanto a vê
        if (this.alarmClock <= 0 && this.unseen < 0.3 && this.lastKnown && body) {
          this.squad.alarm(this, this.lastKnown, body.tactics.callRadius, ctx.world);
          this.alarmClock = cfg.alarmEvery;
        }
        const nagi = ctx.nagi ?? this.lastKnown;
        const away = body && post ? dist(body.position, post) : 0;
        if (post && nagi && (dist(nagi, post) > cfg.giveUp || away > cfg.giveUp + 10)) this.enterReturn();
        else if (this.unseen >= cfg.loseTime && this.lastKnown) this.enterSearch(this.lastKnown);
        break;
      }

      case 'search': {
        // A vê de novo: alerta
        if (sense.sees && sense.seenAt && sense.sight > 0) {
          this.enterAlert(sense.seenAt);
          break;
        }
        // Um ruído no meio da busca: vai até ele
        if (sense.heard > cfg.hearFloor && sense.heardAt) {
          this.target = { ...sense.heardAt };
          this.searchPoints = [{ x: sense.heardAt.x, z: sense.heardAt.z }];
          this.scanTime = 0;
          this.resetRoute();
          this.stateTime = Math.min(this.stateTime, cfg.searchTime * 0.5);
        }
        this.suspicion = Math.max(cfg.suspicious, this.suspicion - cfg.decay * dt);
        if (this.stateTime >= cfg.searchTime || (post && this.target && dist(this.target, post) > cfg.giveUp)) this.enterReturn();
        break;
      }
    }
  }

  /** O turno de ataque: pede a vez perto dela, larga depois de cada golpe. */
  private attackTurn(dt: number): void {
    const body = this.body;
    if (!body) return;
    const busy = body.attacks.busy;
    if (this.wasBusy && !busy) {
      // Acabou um ataque: descansa, recua um passo e dá a vez a outro
      this.squad.release(this);
      const [a, b] = body.tactics.attackRest;
      this.rest = a + (b - a) * this.random();
      // Recua `retreatAfterAttack` m, de costas para ela
      const n = this.lastKnown;
      const p = body.position;
      const d = n ? dist(p, n) : 0;
      const back = body.tactics.retreatAfterAttack;
      this.retreatTo = n && d > 0.01 && back > 0 ? { x: p.x + ((p.x - n.x) / d) * back, z: p.z + ((p.z - n.z) / d) * back } : null;
      this.retreat = this.retreatTo ? cfg.retreatTime : 0;
      this.resetRoute();
    }
    this.wasBusy = busy;
    if (this.awareness !== 'alert' || !body.alive) {
      this.squad.release(this);
      this.holdTime = 0;
      return;
    }
    if (this.attacking && !busy) {
      this.holdTime += dt;
      // Segurou a vez sem conseguir atacar: passa adiante
      if (this.holdTime > cfg.tokenHold) {
        this.squad.release(this);
        this.rest = cfg.tokenHold * 0.5;
        this.holdTime = 0;
      }
    } else this.holdTime = 0;
  }

  /** Os objetivos de movimento para o quadro. */
  private plan(dt: number): void {
    const body = this.body;
    this.goal = null;
    this.look = null;
    this.pace = 0;
    this.lookAround = false;
    if (!body) return;
    const kind = body.kind;
    const slow = kind.speed > 0 ? kind.speed : 1;
    switch (this.awareness) {
      case 'patrol':
        return;
      case 'return':
        // O funayūrei volta pela água funda até a deriva dele; quem anda segue a ronda (resume)
        if (body.tactics.roams === 'deep' && dist(body.position, body.post.route[0]) > (body.post.drift ?? 6)) this.goTo(body.post.route[0], 0, slow);
        return;
      case 'suspicious':
        if (!this.target) return;
        this.look = { x: this.target.x, z: this.target.z };
        // Para e vira antes de ir olhar, devagar
        if (this.stateTime > cfg.pauseTime) this.goTo(this.target, this.inspectBody ? 1 : cfg.lookStop, slow * cfg.lookPace);
        if (this.arrived(cfg.lookReach)) this.scan(dt);
        return;
      case 'search':
        this.searchStep(dt, slow * cfg.searchPace);
        return;
      case 'alert':
        this.fight();
        return;
    }
  }

  /** Alerta: persegue, guarda a distância de luta, rodeia e ataca na sua vez. */
  private fight(): void {
    const body = this.body!;
    const n = this.lastKnown;
    if (!n || body.attacks.busy) return;
    const t = body.tactics;
    const p = body.position;
    const d = dist(p, n);
    this.look = { x: n.x, z: n.z };
    // Perdeu de vista: vai aonde ela estava
    if (this.unseen > 0.5) {
      this.goTo(n, 0.5, t.chaseSpeed);
      return;
    }
    const [lo, hi] = t.fightRange;
    if (!this.attacking && this.rest <= 0 && d <= t.attackReach + cfg.tokenReach) this.squad.request(this);
    const turn = this.attacking;
    // Recuo depois do golpe
    if (this.retreat > 0 && this.retreatTo) {
      if (dist(p, this.retreatTo) > 0.15 && this.canStand(this.retreatTo)) {
        this.goal = this.retreatTo;
        this.pace = Math.max(body.kind.speed, t.circleSpeed);
        return;
      }
      this.retreat = 0;
    }
    const [ringLo, ringHi] = turn ? [lo, hi] : t.waitRange;
    if (turn && d >= lo - 0.1 && d <= Math.min(hi + 0.2, t.attackReach) && this.rest <= 0) {
      // Na distância e com a vez: ataca, se está mais ou menos de frente
      const want = Math.atan2(n.x - p.x, n.z - p.z);
      if (Math.abs(angleDiff(body.facing, want)) < cfg.attackCone) {
        const id = this.nagi ? body.attacks.choose(body, this.nagi) : null;
        if (id && body.attacks.start(id, body)) {
          this.wasBusy = true;
          return;
        }
        // Não deu (o ataque recusou): tenta de novo daqui a pouco
        this.rest = cfg.retryRest;
      }
    }
    if (d > ringHi + 0.3) this.goTo(n, (ringLo + ringHi) / 2, t.chaseSpeed);
    else if (d < Math.max(0.6, ringLo - 0.3) && d > 0.01) {
      // Perto demais (ou sem a vez, logo depois do próprio golpe): sai de costas, depressa
      this.goal = { x: p.x + ((p.x - n.x) / d) * 1.2, z: p.z + ((p.z - n.z) / d) * 1.2 };
      this.pace = Math.max(body.kind.speed, t.chaseSpeed * cfg.backPace);
      if (!this.canStand(this.goal)) this.goal = null;
    } else this.circle(n, d);
  }

  /** Rodeia em volta dela, de lado; em dupla do mesmo tipo, cada um busca um lado. */
  private circle(n: Point, d: number): void {
    const body = this.body!;
    const t = body.tactics;
    if (t.circleSpeed <= 0 || t.roams === 'fixed') return;
    const p = body.position;
    const here = Math.atan2(p.x - n.x, p.z - n.z);
    if (t.circleSide !== 0) this.side = t.circleSide;
    else if (this.sideClock <= 0) {
      this.side = this.random() < 0.5 ? -1 : 1;
      this.sideClock = 3 + 3 * this.random();
    }
    let side = this.side;
    // Cercar: o outro do mesmo tipo em alerta perto dela; o segundo da lista vai para o lado oposto
    if (t.flankAngle > 0) {
      const mate = this.squad.brains.find((b) => b !== this && b.body && b.body.kind.id === body.kind.id && b.awareness === 'alert' && b.body.alive && dist(b.body.position, n) < 8);
      if (mate && this.squad.brains.indexOf(mate) < this.squad.brains.indexOf(this)) {
        const theirs = Math.atan2(mate.body!.position.x - n.x, mate.body!.position.z - n.z);
        const off = angleDiff(here, theirs + t.flankAngle);
        if (Math.abs(off) < 0.15) return;
        side = Math.sign(off) || side;
      }
    }
    const r = Math.max(0.5, d);
    const step = cfg.strafeStep / r;
    const goal = { x: n.x + Math.sin(here + side * step) * r, z: n.z + Math.cos(here + side * step) * r };
    if (!this.canStand(goal)) {
      // Parede ou beira: troca de lado
      this.side = -this.side;
      this.sideClock = 3;
      return;
    }
    this.goal = goal;
    this.pace = t.circleSpeed;
  }

  /** Busca: o último ponto, olha em volta, depois 2 ou 3 pontos perto. */
  private searchStep(dt: number, pace: number): void {
    const body = this.body!;
    const point = this.searchPoints[0];
    if (!point) {
      this.scan(dt);
      return;
    }
    if (body.tactics.roams === 'fixed') {
      this.scan(dt);
      if (this.scanTime > cfg.searchLook) this.nextSearchPoint();
      return;
    }
    if (this.arrived(1) || (this.unreachable && this.repathClock > 0)) {
      this.scan(dt);
      if (this.scanTime > cfg.searchLook) this.nextSearchPoint();
      return;
    }
    this.look = null;
    this.goTo(point, 0, pace);
  }

  private nextSearchPoint(): void {
    this.searchPoints.shift();
    this.scanTime = 0;
    this.resetRoute();
  }

  /** Para e olha em volta: o corpo gira devagar de um lado para o outro. */
  private scan(dt: number): void {
    const body = this.body!;
    if (this.scanTime === 0) this.scanBase = body.facing;
    this.scanTime += dt;
    const a = this.scanBase + Math.sin(this.scanTime * 1.3) * 1.4;
    this.look = { x: body.position.x + Math.sin(a) * 3, z: body.position.z + Math.cos(a) * 3 };
    this.goal = null;
    this.pace = 0;
    this.lookAround = true;
  }

  /**
   * Vai até `to`, parando a `stop` m dele, pelo caminho livre: reto se dá, senão pelo
   * `EnemyGround.path`, refeito a cada `repath` s (ou quando o alvo anda). O funayūrei só vai pela
   * água funda (quem desliza pela beira é o Enemy.update); a nure-onna não sai do lugar.
   */
  private goTo(to: Point, stop: number, pace: number): void {
    const body = this.body!;
    const roams = body.tactics.roams;
    if (roams === 'fixed' || pace <= 0) return;
    const p = body.position;
    const d = dist(p, to);
    let dest: Point = d > stop && d > 0.01 ? { x: to.x + ((p.x - to.x) / d) * stop, z: to.z + ((p.z - to.z) / d) * stop } : { x: p.x, z: p.z };
    if (stop > 0 && d <= stop) return;
    if (roams === 'deep') {
      this.goal = dest;
      this.pace = pace;
      return;
    }
    const moved = this.routeFor ? dist(this.routeFor, dest) : Infinity;
    const stale = this.repathClock <= 0 && (moved > 0.3 || this.route.length === 0 || this.blocked);
    if (stale || moved > cfg.repathMove || (this.blocked && this.repathClock <= cfg.repath * 0.5)) {
      this.repathClock = cfg.repath;
      this.routeFor = dest;
      this.blocked = false;
      this.unreachable = false;
      const home = body.homeSite;
      // Fora do chão livre (na água, num terreno): o ponto livre mais perto dali
      if (!body.ground.clear(dest.x, dest.z, home)) {
        const near = body.ground.nearestClear(dest.x, dest.z, 3, home);
        if (near) dest = near;
      }
      if (body.ground.clearLine(p, dest, home)) this.route = [dest];
      else if (d < cfg.pathMax) {
        const from = { x: Math.round(p.x), z: Math.round(p.z) };
        const path = body.ground.path(from, { x: Math.round(dest.x), z: Math.round(dest.z) }, cfg.pathSlack, home);
        this.route = path ?? [];
        this.unreachable = !path;
      } else {
        this.route = [];
        this.unreachable = true;
      }
    }
    while (this.route.length > 1 && dist(p, this.route[0]) < 0.6) this.route.shift();
    const next = this.route[0];
    if (!next || (this.route.length === 1 && dist(p, next) < 0.2)) return;
    this.goal = next;
    this.pace = pace;
  }

  private canStand(at: Point): boolean {
    const body = this.body!;
    if (body.tactics.roams === 'deep') return body.ground.depthAt(at.x, at.z) > cfg.deepWater;
    if (body.tactics.roams === 'fixed') return false;
    return body.ground.clear(at.x, at.z, body.homeSite);
  }

  /** Chegou ao ponto que interessa (ou não tem como chegar)? */
  private arrived(reach: number): boolean {
    const body = this.body;
    if (!body) return true;
    if (body.tactics.roams === 'fixed') return true;
    const at = this.awareness === 'search' ? this.searchPoints[0] : this.target;
    if (!at) return true;
    if (dist(body.position, at) < reach) return true;
    // Quem não consegue ir adiante (beira, sem caminho) conta como chegado
    return this.unreachable || (this.blocked && body.tactics.roams === 'deep');
  }

  private backOnRoute(): boolean {
    const body = this.body;
    if (!body) return true;
    if (this.stateTime > cfg.returnTime) return true;
    if (body.kind.mover !== 'walker') return body.tactics.roams !== 'deep' || dist(body.position, body.post.route[0]) <= (body.post.drift ?? 6);
    return body.post.route.some((r) => dist(r, body.position) < 0.8);
  }

  private enterSuspicious(): void {
    this.awareness = 'suspicious';
    this.stateTime = 0;
    this.calm = 0;
    this.resetRoute();
  }

  private enterAlert(at: Point3 | null, shout = true): void {
    this.awareness = 'alert';
    this.stateTime = 0;
    this.suspicion = 1;
    this.unseen = 0;
    this.inspectBody = false;
    if (at) {
      this.lastKnown = { ...at };
      this.target = this.lastKnown;
    }
    this.alarmClock = shout ? 0 : cfg.alarmEvery;
    this.resetRoute();
  }

  private enterSearch(at: Point3): void {
    const body = this.body;
    this.awareness = 'search';
    this.stateTime = 0;
    this.suspicion = Math.max(this.suspicion, 0.9);
    this.inspectBody = false;
    this.lastKnown = { ...at };
    this.target = this.lastKnown;
    this.squad.release(this);
    this.scanTime = 0;
    this.resetRoute();
    // O último ponto, e mais 2 ou 3 em volta dele (no chão livre, ou na água funda)
    this.searchPoints = [{ x: at.x, z: at.z }];
    if (!body) return;
    const base = this.random() * Math.PI * 2;
    for (let i = 0; i < cfg.searchPoints; i++) {
      const a = base + (i * Math.PI * 2) / cfg.searchPoints + (this.random() - 0.5) * 0.8;
      const r = cfg.searchSpread * (0.7 + 0.5 * this.random());
      const x = at.x + Math.sin(a) * r;
      const z = at.z + Math.cos(a) * r;
      if (body.tactics.roams === 'deep') {
        if (body.ground.depthAt(x, z) > cfg.deepWater) this.searchPoints.push({ x, z });
      } else if (body.tactics.roams === 'land') {
        const c = body.ground.nearestClear(x, z, 2, body.homeSite);
        if (c) this.searchPoints.push(c);
      }
    }
  }

  private enterReturn(): void {
    this.awareness = 'return';
    this.stateTime = 0;
    this.suspicion = Math.min(this.suspicion, cfg.returnSuspicion);
    this.vigilance = cfg.vigilanceTime;
    this.inspectBody = false;
    this.squad.release(this);
    this.clearMove();
    this.body?.resume();
  }

  private resetRoute(): void {
    this.route = [];
    this.routeFor = null;
    this.repathClock = 0;
    this.unreachable = false;
    this.blocked = false;
  }

  private clearMove(): void {
    this.resetRoute();
    this.goal = null;
    this.look = null;
    this.pace = 0;
    this.lookAround = false;
  }
}
