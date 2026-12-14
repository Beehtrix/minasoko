import { abbotConfig as cfg } from '../data/config';
import type { MapDefinition } from '../world/maps/map-definition';
import type { PickupLedger } from '../world/pickups';
import { distanceToSite, fromSite, toSite, type Site, type SitePiece } from '../world/village-layout';
import type { WaterLevels } from '../world/water-levels';
import { actPhase, angleDiff, type Abbot, type AbbotAct, type AbbotFoe, type AbbotStrike } from './abbot';

/**
 * A luta com o Abade no Salão dos Sinos (docs: a fase 7): quem manda nas fases, na água do salão,
 * nos três sinos laterais, no véu d'água, nos funayūrei que ele chama e na derrota. O corpo e os
 * golpes são do `Abbot` (abbot.ts); a ponte com o jogo (cena, sons, barra, interação) é a feature
 * `AbbotFeature` (abbot-feature.ts). Aqui só há lógica, para os testes rodarem sem o mundo.
 *
 *   As fases viram nos limites de `abbotConfig.phases` (frações da vida máxima, data/config.ts).
 *   Fase 1 (vida cheia até o 1º limite), água no tornozelo: varrida, estocada e "sino no chão" (salto + onda em anel);
 *     depois do salto ele fica preso: a janela de castigo. Golpes seguidos demais (2 ou 3) e ele entra
 *     em guarda: apara e contra-ataca (a brecha é esperar o golpe dele, não martelar).
 *   Fase 2 (do 1º ao 2º limite): toca o sino das costas → a água sobe à cintura, dois funayūrei aparecem e o véu
 *     d'água o protege. Cada sino lateral que a Nagi toca baixa um degrau; com os três, a água
 *     escoa e ele cai de joelhos (a janela grande, dano dobrado). Se a janela passar e ele ainda
 *     tiver vida, levanta e toca o sino das costas de novo.
 *   Fase 3 (do 2º limite a zero): quebra o selo do piso → a água funda, de vez. Mergulha, anda por baixo até onde
 *     ela estava e emerge (pega em volta); exposto depois de emergir; o jato do Mogu o faz cambalear.
 *   Derrota: ajoelha, o sino racha, desfaz-se em luz; o registro (`ABBOT_KEY`) guarda, e ele não
 *     volta mais. Se a Nagi morrer (ou sair do mapa), tudo volta ao começo.
 */

/** O registro de itens pegos (vai no save): o Abade vencido, e o selo de tinta que ele deixou. */
export const ABBOT_KEY = 'templo/abade';
export const ABBOT_SEAL_KEY = 'templo/abade-selo';
/**
 * O pergaminho do fim do templo já apareceu (o main marca ao mostrar). Vencido sem esta marca (a
 * coda se perdeu: voltou ao título, fechou a aba, saiu do mapa), a coda vem de novo.
 */
export const ABBOT_CHAPTER_KEY = 'templo/capitulo';
/** Os nomes do contrato do mapa (world/maps/temple.ts). */
export const HALL = {
  site: 'salão dos sinos',
  water: 'salao',
  bells: ['sino lateral 1', 'sino lateral 2', 'sino lateral 3'],
  column: /^coluna do salão \d+$/,
  piece: 'temple-hall',
  /** Nós do temple-hall.glb: o selo de bronze do piso (some na fase 3) e o escombro do atalho (some na derrota). */
  sealNode: 'temple-hall_seal',
  rubbleNode: 'temple-hall_rubble',
  /**
   * O vão do atalho (espaço da peça temple-hall: x à direita de quem olha a fachada, z para a
   * frente): o escombro fecha a passagem do lado leste até a derrota, com um colisor do código
   * (a peça deixa o vão livre na colisão). É o vão de build-temple-hall.py: parede leste de dentro
   * em x 12,5 (0,5 de espessura), passagem de z 4,25 a 6,75, 3 m de altura. Trocar junto se mudar.
   */
  rubble: { x: 12.75, z: 5.5, halfX: 0.9, halfZ: 1.35, height: 3.2 },
  /**
   * Os pilares com colisão do próprio temple-hall.glb (espaço da peça): ele dá a volta neles como nos
   * tocos de coluna do mapa. O toco de 1,4 m do leste (6,2; 0) é o apoio dos mizugumo.
   */
  pillars: [
    { x: -6.2, z: -4.2 },
    { x: 6.2, z: -4.2 },
    { x: 6.2, z: 4.2 },
    { x: -6.2, z: 4.2 },
    { x: 6.2, z: 0 },
  ],
};

/** Onde a luta acontece: tirado da definição do mapa. */
export interface BossArena {
  site: Site;
  /** O meio do salão (onde ele medita) e para onde ele olha (a entrada). */
  center: { x: number; z: number };
  facing: number;
  /** O piso do salão (m): a água `salao` vai de `floor + ankle` a `floor + deep`. */
  floor: number;
  /** Os três sinos laterais, na ordem dos tags. */
  bells: { piece: SitePiece; x: number; y: number; z: number; yaw: number; stand: { x: number; z: number } }[];
  /** Os tocos de coluna (ele dá a volta; ela recarrega o fôlego em cima). */
  columns: { x: number; z: number }[];
  /** A peça do salão (para o escombro e o selo). */
  hall: { piece: SitePiece; x: number; y: number; z: number; yaw: number } | null;
}

/** A Nagi fica a isto (m) à frente do sino para bater (o mesmo dos sinos de comporta). */
const BELL_STAND = 1.8;
/** Margem (m) das paredes do salão até onde ele anda. */
const WALL_MARGIN = 2;
/** Raio (m) em volta de um toco de coluna que ele contorna. */
const COLUMN_GAP = 1.2;

/** Acha o salão no mapa: o terreno, os sinos, as colunas e a peça. Null se o mapa não tem o salão. */
export function findArena(def: MapDefinition): BossArena | null {
  const site = def.sites.find((s) => s.name === HALL.site);
  if (!site) return null;
  const water = def.waters.find((w) => w.control?.id === HALL.water);
  const y = def.siteHeight(site);
  // O piso: a água no tornozelo (o mínimo) menos o tornozelo; sem a água, o chão do terreno
  const floor = water?.control ? water.control.min - cfg.water.ankle : y;
  const place = (p: SitePiece) => {
    const at = fromSite(site, p.dx ?? 0, p.dz ?? 0);
    return { piece: p, x: at.x, y: p.y ?? y, z: at.z, yaw: site.yaw + (p.dyaw ?? 0) };
  };
  const bells = HALL.bells.flatMap((tag) => {
    const p = site.pieces.find((piece) => piece.tag === tag);
    if (!p) return [];
    const b = place(p);
    return [{ ...b, stand: { x: b.x + Math.sin(b.yaw) * BELL_STAND, z: b.z + Math.cos(b.yaw) * BELL_STAND } }];
  });
  const columns = site.pieces.filter((p) => p.tag && HALL.column.test(p.tag)).map((p) => fromSite(site, p.dx ?? 0, p.dz ?? 0));
  const hallPiece = site.pieces.find((p) => p.model === HALL.piece);
  const hall = hallPiece ? place(hallPiece) : null;
  if (hall) for (const p of HALL.pillars) columns.push(pieceToWorld(hall, p.x, p.z));
  return {
    site,
    center: { x: site.x, z: site.z },
    // A entrada fica na frente do terreno (+z dele)
    facing: site.yaw,
    floor,
    bells,
    columns,
    hall,
  };
}

/** Um ponto (lx, lz) do espaço de uma peça levado para o mundo. */
export function pieceToWorld(piece: { x: number; z: number; yaw: number }, lx: number, lz: number): { x: number; z: number } {
  const c = Math.cos(piece.yaw);
  const s = Math.sin(piece.yaw);
  return { x: piece.x + lx * c + lz * s, z: piece.z - lx * s + lz * c };
}

/** O que o diretor conta à feature (sons, falas, barra, nós do salão). */
export type BossNews =
  | 'intro' // a Nagi entrou: ele se levanta, a barra aparece
  | 'fight' // a luta valendo
  | 'phase2' // tocou o sino das costas: a água sobe, o véu, os funayūrei
  | 'flood' // a água subiu de novo (outro toque do sino das costas)
  | 'veilOff' // os três sinos: a água escoa, o véu cai, ele ajoelha
  | 'phase3' // levanta para quebrar o selo
  | 'sealBroken' // o selo quebrou: a água funda
  | 'defeated' // a vida acabou: a derrota começa (o registro já guardou)
  | 'gone' // desfez-se: o atalho abre, o selo de tinta aparece
  | 'coda' // a luz subiu e a música fechou (`defeat.coda` depois de sumir): o fim do templo
  | 'reset'; // a luta voltou ao começo (a Nagi morreu, saiu, o debug)

/** Os funayūrei que ele chama: quem os põe e tira do mapa (enemies.ts `spawn`/`despawn`). */
export interface ShadeSpawner {
  spawn(at: { x: number; z: number }, facing: number): unknown;
  remove(shade: unknown): void;
  /** Ainda de pé (não desmaiado nem afundado)? */
  alive(shade: unknown): boolean;
}

export interface DirectorHooks {
  waters: WaterLevels;
  ledger: PickupLedger;
  /** A altura do chão em (x, z): o piso do salão (o terreno). */
  groundAt(x: number, z: number): number;
  shades?: ShadeSpawner | null;
  /** O sorteio dos golpes e do fôlego (os testes fixam). */
  random?: () => number;
}

/** A Nagi para o diretor: os pés, o corpo, a esquiva e se está dentro do salão. */
export interface BossFoe extends AbbotFoe {
  readonly inside: boolean;
}

export type BossStage = 'idle' | 'intro' | 'fight' | 'defeat' | 'done';

export class BossDirector {
  stage: BossStage = 'idle';
  phase: 1 | 2 | 3 = 1;
  /** Os sinos laterais já tocados nesta subida da água. */
  readonly rung = [false, false, false];
  /** O selo do piso quebrou (fase 3 em diante, ou vencido). */
  sealBroken = false;
  /** O atalho (o escombro) está aberto: só depois que ele se desfaz. */
  shortcut = false;
  private readonly news: BossNews[] = [];
  private readonly shades: unknown[] = [];
  /** Os funayūrei que caíram: fora da conta, no mapa até a queda acabar (`left`, s; `shadeLinger`). */
  private readonly fallen: { shade: unknown; left: number }[] = [];
  /** O fôlego até o próximo golpe (s) e quantos golpes desde o último salto. */
  private rest = 1.5;
  private sinceSlam = 0;
  /** O que ele faz quando a ação de agora acabar. */
  private next: AbbotAct | null = null;
  private clock = 0;
  /** A Nagi morreu no meio da luta: quando ela voltar, recomeça. */
  private nagiDown = false;
  /** Segundos até a coda, depois que ele sumiu (-1: nenhuma; vencido pelo save só se o pergaminho não apareceu). */
  private codaLeft = -1;
  /** Segundos esperando ela pegar o selo de tinta antes de a coda contar (até `defeat.sealWait`). */
  private sealWait = 0;
  private readonly random: () => number;

  constructor(
    readonly arena: BossArena,
    readonly abbot: Abbot,
    private readonly hooks: DirectorHooks,
  ) {
    this.random = hooks.random ?? Math.random;
    this.reset();
  }

  /** O nível da água agora acima do piso, e o de cada degrau. */
  level(rel: number): number {
    return this.arena.floor + rel;
  }

  /** O limite da vida de cada fase: as frações de `abbotConfig.phases` sobre o máximo (a 3ª vai a zero). */
  floorOf(phase: 1 | 2 | 3): number {
    if (phase === 3) return 0;
    return Math.round(this.abbot.maxHp * cfg.phases[phase - 1]);
  }

  /** Vencido (no registro, que vai no save)? */
  get defeated(): boolean {
    return this.hooks.ledger.isTaken(ABBOT_KEY, Date.now());
  }

  /** O pergaminho do fim do templo já apareceu (no registro, que vai no save)? */
  get chapterSeen(): boolean {
    return this.hooks.ledger.isTaken(ABBOT_CHAPTER_KEY, Date.now());
  }

  /** A coda volta a contar do começo (e a espera pelo selo de tinta também). */
  private armCoda(): void {
    this.codaLeft = cfg.defeat.coda;
    this.sealWait = 0;
  }

  /** A barra aparece: do levantar até ele sumir. */
  get barVisible(): boolean {
    return this.stage === 'intro' || this.stage === 'fight' || (this.stage === 'defeat' && this.abbot.fade < 0.6);
  }

  /** O que aconteceu desde a última vez. */
  takeNews(): BossNews[] {
    return this.news.splice(0);
  }

  /** Os funayūrei chamados agora. */
  get shadeCount(): number {
    return this.shades.length;
  }

  // ---------------------------------------------------------------- começo e recomeço

  /**
   * Tudo de volta ao começo: ele ajoelhado no meio, vida cheia, água no tornozelo, os sinos e o selo
   * de volta, sem funayūrei. Vencido (no registro), só acerta o salão calmo.
   */
  reset(): void {
    this.clearShades();
    this.rung.fill(false);
    this.next = null;
    this.rest = 1.5;
    this.sinceSlam = 0;
    this.clock = 0;
    this.nagiDown = false;
    this.codaLeft = -1;
    if (this.defeated) {
      this.settle();
      return;
    }
    const { center, facing } = this.arena;
    this.abbot.reset(center.x, this.hooks.groundAt(center.x, center.z), center.z, facing);
    this.abbot.object.visible = true;
    this.stage = 'idle';
    this.phase = 1;
    this.sealBroken = false;
    this.shortcut = false;
    this.hooks.waters.set(HALL.water, this.level(cfg.water.ankle));
    this.news.push('reset');
  }

  /** Já vencido (o save diz): o salão calmo, a água baixa, o selo quebrado, o atalho aberto, sem ele. */
  settle(): void {
    // O pergaminho ainda não apareceu (a coda se perdeu no meio): o fim do templo vem de novo
    if (this.codaLeft < 0 && this.defeated && !this.chapterSeen) this.armCoda();
    if (this.stage === 'done') return;
    this.clearShades();
    this.stage = 'done';
    this.phase = 3;
    this.sealBroken = true;
    this.shortcut = true;
    this.abbot.engaged = false;
    this.abbot.veil = false;
    this.abbot.hp = 0;
    this.abbot.fade = 1;
    this.abbot.wave = null;
    this.abbot.object.visible = false;
    this.hooks.waters.set(HALL.water, this.level(cfg.water.ankle));
  }

  /**
   * A vida da Nagi a cada passo: morta no meio da luta, a luta recomeça quando ela voltar (à
   * lanterna, com a vida cheia).
   */
  watchNagi(dead: boolean): void {
    if (dead && (this.stage === 'intro' || this.stage === 'fight')) this.nagiDown = true;
    // Um golpe que já ia (a kunai no ar) o venceu com ela caída: a derrota segue, não recomeça
    else if (!dead && this.nagiDown && (this.stage === 'defeat' || this.stage === 'done')) this.nagiDown = false;
    else if (!dead && this.nagiDown) this.reset();
  }

  // ---------------------------------------------------------------- passo

  /** Passo fixo: a fase, a cabeça dele e a água. Devolve os golpes que pegaram a Nagi. */
  fixedUpdate(dt: number, foe: BossFoe | null): AbbotStrike[] {
    this.clock += dt;
    if (this.stage !== 'done' && this.stage !== 'defeat' && this.defeated) this.settle();
    const a = this.abbot;
    switch (this.stage) {
      case 'done':
        // A coda só conta jogando (com ela de pé), e depois que ela pegou o selo de tinta (ou o teto
        // passou): o pergaminho conta os selos pela vida, e o selo deixado tem de entrar
        if (this.codaLeft >= 0 && foe) {
          if (!this.hooks.ledger.isTaken(ABBOT_SEAL_KEY, Date.now()) && this.sealWait < cfg.defeat.sealWait) this.sealWait += dt;
          else {
            this.codaLeft -= dt;
            if (this.codaLeft < 0) this.news.push('coda');
          }
        }
        return [];
      case 'idle':
        a.fixedUpdate(dt, null, this.hooks.groundAt);
        if (foe?.inside && Math.hypot(foe.x - a.position.x, foe.z - a.position.z) < cfg.wake) this.wake();
        return [];
      case 'intro': {
        const strikes = a.fixedUpdate(dt, foe, this.hooks.groundAt);
        if (foe) a.faceToward(foe.x, foe.z, dt, cfg.turn * 0.6);
        // Fica ajoelhado um instante (a pausa), depois levanta
        if (a.act === 'meditate' && this.clock > cfg.intro - cfg.rise) a.start('rise');
        if (this.clock >= cfg.intro) this.begin();
        return strikes;
      }
      case 'defeat': {
        a.fixedUpdate(dt, null, this.hooks.groundAt);
        if (a.done) this.vanish();
        return [];
      }
      case 'fight':
        return this.fight(dt, foe);
    }
  }

  /** A Nagi chegou: ele ergue a cabeça e levanta (a pausa dramática), a barra aparece. */
  private wake(): void {
    this.stage = 'intro';
    this.clock = 0;
    this.news.push('intro');
  }

  /** A luta valendo. */
  private begin(): void {
    this.stage = 'fight';
    this.phase = 1;
    this.abbot.engaged = true;
    this.abbot.hpFloor = this.floorOf(1);
    this.abbot.guardAfter = this.guardCount();
    this.abbot.start('stand');
    this.rest = 0.8;
    this.news.push('fight');
  }

  /** Depois de quantos golpes seguidos ele entra em guarda (sorteado entre os dois do config). */
  private guardCount(): number {
    const [lo, hi] = cfg.guard.after;
    return lo + Math.floor(this.random() * (hi - lo + 1));
  }

  private fight(dt: number, foe: BossFoe | null): AbbotStrike[] {
    const a = this.abbot;
    const strikes = a.fixedUpdate(dt, foe, this.hooks.groundAt);
    // O alvo do salto e o ponto de emergir ficam fora dos tocos (o corpo não entra na pedra)
    if (a.act === 'slam') this.clearColumns(a.aim);
    else if (a.act === 'emerge') this.clearColumns(a.position);
    const events = a.takeEvents();
    // Os instantes que mudam o salão vêm das ações dele (o cajado no sino, no selo)
    for (const e of events) {
      if (e.kind === 'bell') this.flood();
      else if (e.kind === 'seal') this.breakSeal();
    }
    this.requeue(events);
    // Ela aparou o golpe dele: o cambaleio corta o que vinha na fila (a varrida antes de afundar, na fase 3)
    if (strikes.some((s) => s.outcome === 'parried')) this.next = null;

    // A vida chegou ao limite da fase: troca
    if (this.phase === 1 && a.hp <= this.floorOf(1)) this.enterPhase2();
    else if (this.phase === 2 && a.hp <= this.floorOf(2)) this.enterPhase3();
    else if (this.phase === 3 && a.hp <= 0) {
      this.defeat();
      // Morreu neste passo: os golpes calculados nele (o do emergir, a onda) não pegam mais
      return [];
    }
    // Os funayūrei desmaiados saem (depois da queda)
    this.pruneShades(dt);

    // Aparou: o contra-ataque sai logo (o preparo dele é o aviso), se ela está no alcance dele; aparou
    // de longe (a kunai): sai da guarda e volta a andar, com o fôlego curto
    if (a.act === 'guard' && a.parried && a.t >= cfg.guard.riposte) {
      const near = foe !== null && Math.hypot(foe.x - a.position.x, foe.z - a.position.z) <= cfg.guard.counter.reach;
      if (near) a.start('counter', foe);
      else {
        a.start('stand');
        this.rest = cfg.rest[0][0];
      }
      this.guarded();
    }
    if (a.done) this.afterAct(foe);
    if (a.act === 'stand') this.think(dt, foe);
    else if (a.act === 'under' && foe) this.stalk(dt, foe);
    // Fora do salto, o pé no chão: a troca de fase (ou o debug) pode cortar o salto no ar, e a ação
    // nova (o sino das costas, levantar, o selo) começa onde ele está
    // (e fora dos tocos: cortado no meio do arco, ele pode ter parado dentro do raio de um)
    else if (a.act !== 'slam') {
      this.clearColumns(a.position);
      a.position.y = this.hooks.groundAt(a.position.x, a.position.z);
    }
    this.keepInside();
    return strikes;
  }

  /** Os eventos do corpo voltam para a fila (o feature lê sons e efeitos deles depois). */
  private requeue(events: ReturnType<Abbot['takeEvents']>): void {
    this.pending.push(...events);
  }

  /** Os eventos do corpo já lidos pelo diretor (o feature os pega com `takeAbbotEvents`). */
  private readonly pending: ReturnType<Abbot['takeEvents']> = [];

  /** Os eventos do corpo dele (sons e efeitos), em qualquer estágio. */
  takeAbbotEvents(): ReturnType<Abbot['takeEvents']> {
    return [...this.pending.splice(0), ...this.abbot.takeEvents()];
  }

  /** A ação acabou: a próxima da fila, ou a de sempre da fase. */
  private afterAct(foe: BossFoe | null): void {
    const a = this.abbot;
    const was = a.act;
    if (this.next) {
      const next = this.next;
      this.next = null;
      a.start(next, foe ?? undefined);
      if (next === 'ringBack') a.veil = true;
      return;
    }
    switch (was) {
      case 'kneel':
        // A janela passou com vida acima do limite da fase 3: levanta e enche o salão de novo
        a.start('rise');
        this.next = 'ringBack';
        return;
      case 'guard':
        // Ninguém bateu na guarda: volta a andar, com o fôlego curto
        a.start('stand');
        this.guarded();
        this.rest = cfg.rest[0][0];
        return;
      case 'seal':
        a.start(this.phase === 3 ? 'sink' : 'stand');
        return;
      case 'stagger':
        // Do cambaleio (o jato, o aparo dela): na fase 3 afunda; nas outras, toma fôlego antes de atacar
        a.start(this.phase === 3 ? 'sink' : 'stand');
        this.rest = this.restTime();
        return;
      case 'sink':
        a.start('under', foe ?? undefined);
        return;
      case 'under':
        a.start('emerge');
        return;
      case 'emerge':
        a.start('exposed');
        return;
      case 'exposed':
        // Ela perto: uma varrida antes de afundar de novo
        if (foe && Math.hypot(foe.x - a.position.x, foe.z - a.position.z) < cfg.sweep.range[1]) {
          a.start('sweep');
          // Ele no piso, ela sobre a água funda (ou num toco): o cajado sobe até a altura dela, no
          // máximo rente à superfície (de pé no piso, a meia altura de sempre)
          a.sweepLevel = Math.min(this.hooks.waters.levelOf(HALL.water) + cfg.sweep.skim, foe.y + cfg.sweep.height);
          this.next = 'sink';
        } else a.start('sink');
        return;
      default:
        a.start(this.phase === 3 ? 'sink' : 'stand');
        this.rest = this.restTime();
    }
  }

  /** De pé: anda atrás dela, mantendo distância, e escolhe o golpe quando o fôlego volta. */
  private think(dt: number, foe: BossFoe | null): void {
    const a = this.abbot;
    const p = a.position;
    p.y = this.hooks.groundAt(p.x, p.z);
    if (!foe) {
      a.speed *= Math.exp(-dt * 5);
      return;
    }
    a.faceToward(foe.x, foe.z, dt);
    const d = Math.hypot(foe.x - p.x, foe.z - p.z);
    this.rest -= dt;
    if (this.rest <= 0) {
      const attack = this.choose(d);
      if (attack) {
        a.start(attack, foe);
        if (attack === 'slam') this.sinceSlam = 0;
        else this.sinceSlam++;
        a.speed = 0;
        return;
      }
    }
    // Água à cintura (ou funda) pesa no passo
    const wet = this.hooks.waters.levelOf(HALL.water) - this.arena.floor;
    const pace = cfg.walk * (wet > 0.6 ? 0.7 : 1);
    let want = 0;
    if (d > cfg.keep + 0.4) want = pace;
    else if (d < cfg.keep - 0.9) want = -pace * 0.5;
    a.speed += (Math.abs(want) - a.speed) * (1 - Math.exp(-dt * 4));
    const ahead = angleDiff(a.facing, Math.atan2(foe.x - p.x, foe.z - p.z));
    if (want !== 0 && Math.abs(ahead) < 1.2) {
      const s = Math.sign(want) * a.speed * dt;
      this.step(Math.sin(a.facing) * s, Math.cos(a.facing) * s);
    }
  }

  /** Qual golpe agora, pela distância (null: nenhum alcança, ele anda). */
  private choose(d: number): AbbotAct | null {
    const r = this.random();
    const inRange = (range: [number, number]) => d >= range[0] && d <= range[1];
    // Na vez do salto ele salta mesmo com ela colada (um pulo curto e alto onde ela está): senão
    // quem luta de perto nunca via o sino no chão nem a janela de castigo
    const due = this.sinceSlam >= cfg.slamEvery && d <= cfg.slam.range[1];
    if (this.phase === 1 && (due || (inRange(cfg.slam.range) && (d > cfg.thrust.range[1] || r < 0.3)))) return 'slam';
    if (inRange(cfg.sweep.range)) return d > 2 && r < 0.4 ? 'thrust' : 'sweep';
    if (inRange(cfg.thrust.range)) return 'thrust';
    return null;
  }

  /** A guarda acabou: a próxima vem depois de outro sorteio de golpes seguidos. */
  private guarded(): void {
    this.abbot.guardAfter = this.phase === 1 ? this.guardCount() : 0;
    this.abbot.streak = 0;
  }

  private restTime(): number {
    const [lo, hi] = cfg.rest[this.phase - 1];
    return lo + (hi - lo) * this.random();
  }

  /** Debaixo d'água: vai até onde ela está; perto do fim (`dive.warn`), para de seguir (dá para fugir das bolhas). */
  private stalk(dt: number, foe: BossFoe): void {
    const a = this.abbot;
    const p = a.position;
    const left = cfg.dive.under - a.t;
    if (left < cfg.dive.warn) return;
    const dx = foe.x - p.x;
    const dz = foe.z - p.z;
    const d = Math.hypot(dx, dz);
    if (d < 0.05) return;
    const s = Math.min(d, cfg.dive.speed * dt);
    // Contorna os tocos como em pé: ela em cima de um, ele espera na borda (não emerge dentro da pedra)
    this.step((dx / d) * s, (dz / d) * s);
    a.facing = Math.atan2(dx, dz);
    a.aim.set(p.x, p.y, p.z);
  }

  /** Anda (dx, dz) contornando os tocos de coluna. */
  private step(dx: number, dz: number): void {
    const p = this.abbot.position;
    p.x += dx;
    p.z += dz;
    this.clearColumns(p);
  }

  /** Empurra (x, z) para fora dos tocos de coluna (a `COLUMN_GAP` do meio de cada um). */
  private clearColumns(v: { x: number; z: number }): void {
    for (const c of this.arena.columns) {
      const ox = v.x - c.x;
      const oz = v.z - c.z;
      const d = Math.hypot(ox, oz);
      if (d < COLUMN_GAP && d > 1e-4) {
        v.x = c.x + (ox / d) * COLUMN_GAP;
        v.z = c.z + (oz / d) * COLUMN_GAP;
      }
    }
  }

  /** Ele não sai do salão (nem pelo salto, nem debaixo d'água). */
  private keepInside(): void {
    const { site } = this.arena;
    const clampIn = (v: { x: number; z: number }) => {
      const l = toSite(site, v.x, v.z);
      const hx = Math.max(0.5, site.halfX - WALL_MARGIN);
      const hz = Math.max(0.5, site.halfZ - WALL_MARGIN);
      if (Math.abs(l.x) <= hx && Math.abs(l.z) <= hz) return;
      const w = fromSite(site, Math.max(-hx, Math.min(hx, l.x)), Math.max(-hz, Math.min(hz, l.z)));
      v.x = w.x;
      v.z = w.z;
    };
    clampIn(this.abbot.position);
    clampIn(this.abbot.aim);
  }

  // ---------------------------------------------------------------- fases

  /** 1º limite de `abbotConfig.phases`: toca o sino das costas (a água sobe quando o cajado bate). */
  private enterPhase2(): void {
    const a = this.abbot;
    this.phase = 2;
    a.hpFloor = this.floorOf(2);
    a.guardAfter = 0;
    a.veil = true;
    a.wave = null;
    a.start('ringBack');
    this.next = null;
    this.news.push('phase2');
  }

  /** O cajado bateu no sino das costas: a água à cintura, os sinos laterais voltam a valer, os funayūrei. */
  private flood(): void {
    this.hooks.waters.target(HALL.water, this.level(cfg.water.waist), cfg.water.rise);
    this.rung.fill(false);
    this.abbot.veil = true;
    this.topUpShades();
    this.news.push('flood');
  }

  /** Pode tocar este sino lateral agora? (fase 2, com o véu, ainda não tocado nesta subida) */
  canRing(i: number): boolean {
    return this.stage === 'fight' && this.phase === 2 && this.abbot.veil && this.abbot.act !== 'ringBack' && !this.rung[i];
  }

  /**
   * A Nagi bateu no sino lateral `i`: a água baixa um degrau. Com os três, escoa até o tornozelo, o
   * véu cai e ele cai de joelhos (a janela grande). Devolve se valeu.
   */
  ringBell(i: number): boolean {
    if (!this.canRing(i)) return false;
    this.rung[i] = true;
    const count = this.rung.filter(Boolean).length;
    const w = cfg.water;
    if (count < 3) {
      this.hooks.waters.target(HALL.water, this.level(w.steps[count - 1]), w.step);
      return true;
    }
    this.hooks.waters.target(HALL.water, this.level(w.ankle), w.drain);
    const a = this.abbot;
    a.veil = false;
    a.wave = null;
    a.start('kneel');
    this.next = null;
    this.clearShades();
    this.news.push('veilOff');
    return true;
  }

  /** 2º limite de `abbotConfig.phases`: levanta e quebra o selo do piso. */
  private enterPhase3(): void {
    const a = this.abbot;
    this.phase = 3;
    a.hpFloor = 0;
    a.veil = false;
    a.start('rise');
    this.next = 'seal';
    this.clearShades();
    this.news.push('phase3');
  }

  /** O selo quebrou: a água funda, de vez. */
  private breakSeal(): void {
    this.sealBroken = true;
    this.hooks.waters.target(HALL.water, this.level(cfg.water.deep), cfg.water.flood);
    this.news.push('sealBroken');
  }

  /**
   * O jato do Mogu chegou em `at`: na fase 3, de pé (exposto), ele cambaleia (a janela). Nas outras
   * fases o empurrão não faz nada. Devolve se fez efeito.
   */
  jet(at: { x: number; y: number; z: number }): boolean {
    const a = this.abbot;
    if (this.stage !== 'fight' || !a.alive) return false;
    const p = a.position;
    if (Math.hypot(at.x - p.x, at.z - p.z) > cfg.radius + 1.2 || at.y < p.y - 0.8 || at.y > p.y + a.height + 0.8) return false;
    if (this.phase !== 3 || (a.act !== 'exposed' && a.act !== 'stand')) {
      a.shrug();
      return false;
    }
    a.start('stagger');
    this.next = null;
    return true;
  }

  /** A vida acabou: a derrota começa e o registro guarda na hora (morrer agora não o traz de volta). */
  private defeat(): void {
    const a = this.abbot;
    this.stage = 'defeat';
    a.veil = false;
    a.wave = null;
    a.start('defeat');
    this.hooks.ledger.claim(ABBOT_KEY);
    this.clearShades();
    // A água escoa enquanto ele ajoelha: no tornozelo antes da rachadura e da luz (`water.calm`)
    this.hooks.waters.target(HALL.water, this.level(cfg.water.ankle), cfg.water.calm);
    this.news.push('defeated');
  }

  /** Desfez-se de vez: o atalho abre. */
  private vanish(): void {
    this.stage = 'done';
    this.armCoda();
    this.shortcut = true;
    this.abbot.engaged = false;
    this.abbot.object.visible = false;
    this.news.push('gone');
  }

  // ---------------------------------------------------------------- funayūrei

  private topUpShades(): void {
    const spawner = this.hooks.shades;
    if (!spawner) return;
    this.pruneShades();
    const { center, facing } = this.arena;
    for (let i = this.shades.length; i < cfg.shades; i++) {
      // Dos dois lados dele, um pouco à frente
      const side = i % 2 === 0 ? 1 : -1;
      const yaw = facing + side * (Math.PI / 3);
      const at = { x: center.x + Math.sin(yaw) * cfg.shadeRing, z: center.z + Math.cos(yaw) * cfg.shadeRing };
      this.shades.push(spawner.spawn(at, facing));
    }
  }

  /**
   * Quem caiu (desmaio, dardo de sono, afundou) sai da conta na hora, mas fica no mapa `shadeLinger`
   * s, para a queda (ou o afundar) aparecer; daí some de vez, antes de levantar ou voltar ao posto.
   */
  private pruneShades(dt = 0): void {
    const spawner = this.hooks.shades;
    if (!spawner) return;
    for (let i = this.shades.length - 1; i >= 0; i--) {
      if (spawner.alive(this.shades[i])) continue;
      this.fallen.push({ shade: this.shades[i], left: cfg.shadeLinger });
      this.shades.splice(i, 1);
    }
    for (let i = this.fallen.length - 1; i >= 0; i--) {
      const f = this.fallen[i];
      f.left -= dt;
      if (f.left > 0) continue;
      spawner.remove(f.shade);
      this.fallen.splice(i, 1);
    }
  }

  private clearShades(): void {
    const spawner = this.hooks.shades;
    for (const s of this.shades) spawner?.remove(s);
    for (const f of this.fallen) spawner?.remove(f.shade);
    this.shades.length = 0;
    this.fallen.length = 0;
  }

  // ---------------------------------------------------------------- debug

  /** Debug: pula para a fase `n` (começa a luta se for preciso). */
  jumpTo(n: 1 | 2 | 3): void {
    if (this.stage === 'done' || this.stage === 'defeat') return;
    if (this.stage !== 'fight') this.begin();
    const a = this.abbot;
    if (n === 1) {
      this.reset();
      this.begin();
      return;
    }
    if (n === 2 && this.phase === 1) {
      a.hp = this.floorOf(1);
      this.enterPhase2();
    } else if (n === 3 && this.phase !== 3) {
      if (this.phase === 1) this.phase = 2;
      a.hp = this.floorOf(2);
      this.enterPhase3();
    }
  }

  /** Debug: a fase de agora pelo que o corpo está fazendo (para o painel). */
  describe(): string {
    const a = this.abbot;
    const part = actPhase(a.act, a.t);
    return `${this.stage} · fase ${this.phase} · ${a.act}${part ? ` (${part})` : ''} · ${a.hp}/${a.maxHp}${a.veil ? ' · véu' : ''}`;
  }

  /** O meio do salão está a até `d` m deste ponto e o ponto está dentro dele? */
  inside(x: number, z: number): boolean {
    return distanceToSite(this.arena.site, x, z) === 0;
  }
}
