import type GUI from 'lil-gui';
import { RAPIER, type Physics } from '../core/physics';
import { playerConfig } from '../data/config';
import { sightIgnored } from '../world/stealth';
import type { PlayerController } from './player-controller';

/** Os números dos sapatos mizugumo (o painel de debug mexe aqui). */
export const mizugumoConfig = {
  /** Água (m, da superfície ao fundo) a partir da qual os sapatos a seguram: menos que isto, ela chapinha no raso. */
  minDepth: 0.25,
  /**
   * Quanto os pés ficam abaixo da superfície (m): as boias afundam um pouco com o peso dela. A água
   * lambe os tornozelos, e por isso os passos chapinham e fazem ondinha como no raso (sons e efeitos
   * de pé de sempre), sem chegar à lentidão do raso (`playerConfig.wadeFrom`).
   */
  sinkIn: 0.12,
  /**
   * Segundos de fôlego sobre a água funda (mais funda que `playerConfig.wadeDepth`); no raso não gasta.
   * Fase 8: medido no lago do claustro (tests/mizugumo-temple.test.ts), o trecho fundo mais longo é o
   * da praia da câmara até a primeira coluna, 16,7 m: 3,7 s no trote. Com 4 s sobravam 0,3 s (um
   * desvio do funayūrei e ela afundava); 4,7 s deixam ~1 s de folga. Os outros trechos (12–13 m,
   * 2,6–3 s) ficam com ~2 s, e na fase 3 do Abade (água funda no salão) dá para ir até ele e voltar.
   */
  seconds: 4.7,
  /** Segundos para o fôlego encher de zero, pisando em chão de verdade (terra, pedra, destroço). */
  refill: 2,
  /** Debug: o fôlego não acaba. */
  endless: false,
};
const cfg = mizugumoConfig;

/** deep: começou a andar sobre a água funda · sink: o fôlego acabou e ela afunda. */
export type StrideEvent = 'deep' | 'sink';

/** De onde a sonda do fundo sai, acima dos pés (m; um degrau: uma beira baixa já é chão), e até onde desce. */
const PROBE_UP = playerConfig.stepHeight;
const PROBE_REACH = 60;
const DOWN = { x: 0, y: -1, z: 0 };
/**
 * A sonda atravessa os corpos de personagem (`sightIgnored`: inimigos, Abade, a Nagi): a cápsula de
 * um funayūrei embaixo dos pés não é o fundo. As jangadas (world/floaters.ts) não estão lá e contam.
 */
const notCharacter = (c: { handle: number }): boolean => !sightIgnored.has(c.handle);

/**
 * Os sapatos mizugumo (item-chave `mizugumo`), passivos: com eles na bolsa, a água sob os pés com
 * pelo menos `minDepth` vira chão (o `PlayerController` a põe de pé nela por `waterFloor`). Sobre a
 * água funda gasta fôlego; zerado, ela afunda e vale o resgate de sempre (o Mogu ou a volta à
 * margem, player/deep-water-guard.ts). Em chão de verdade o fôlego volta. Vale em todos os mapas.
 */
export class WaterStride {
  /** Fôlego, de 0 a 1. */
  breath = 1;
  /** Agora sobre a água funda (gastando fôlego), de pé ou num pulo que saiu dela. */
  deep = false;
  /** Afundou (fôlego zerado): a água não a segura de novo até ela pisar no seco. */
  private sunk = false;
  /** Saiu da água num pulo e ainda não pisou em chão de verdade: o fôlego segue contando. */
  private afloat = false;
  private wasDeep = false;

  constructor(
    private readonly physics: Physics,
    private readonly player: PlayerController,
    /** Água acima de um ponto (m; zero ou menos fora d'água), como `Level.waterDepthAt`. */
    private readonly waterDepthAt: (x: number, y: number, z: number) => number,
    /** Ela tem os sapatos? (`inventory.has('mizugumo')`) */
    private readonly owned: () => boolean,
  ) {
    player.waterFloor = (x, z) => this.floorAt(x, z);
  }

  /** A água a seguraria agora (tem os sapatos, tem fôlego, não afundou). */
  get ready(): boolean {
    return this.owned() && this.breath > 0 && !this.sunk;
  }

  /** De pé sobre a água agora. */
  get onWater(): boolean {
    return this.player.onWater;
  }

  /** O anel do fôlego aparece: sobre a água funda, ou enchendo de volta. */
  get showing(): boolean {
    return this.owned() && (this.deep || this.breath < 1);
  }

  /**
   * Onde a água a segura em (x, z), a altura dos pés; null onde não segura (sem os sapatos, sem
   * fôlego, água rasa demais, chão de verdade por cima da água).
   */
  floorAt(x: number, z: number): number | null {
    if (!this.ready) return null;
    const water = this.waterAt(x, z, this.player.feet.y);
    if (!water) return null;
    // Já de pé nela, segura até quase o fim: saindo para a margem, o fundo sobe e encontra os pés
    const min = this.player.onWater ? cfg.sinkIn + 0.02 : cfg.minDepth;
    return water.column >= min ? water.surface - cfg.sinkIn : null;
  }

  /** Chamar a cada passo fixo, depois de `player.postPhysics()` e antes do `DeepWaterGuard`. */
  fixedUpdate(dt: number): StrideEvent | null {
    const p = this.player;
    if (!this.owned()) {
      this.breath = 1;
      this.sunk = this.afloat = this.deep = this.wasDeep = false;
      return null;
    }
    // Nas costas do Mogu, nem gasta nem enche
    if (p.state === 'ride') {
      this.afloat = this.deep = this.wasDeep = false;
      return null;
    }
    const f = p.feet;
    let event: StrideEvent | null = null;
    if (p.onWater) this.afloat = true;
    else if (p.grounded) {
      // Chão de verdade (até o fundo do raso): o fôlego volta; no seco, a água a segura de novo
      this.afloat = false;
      this.breath = Math.min(1, this.breath + dt / cfg.refill);
      if (this.waterDepthAt(f.x, f.y, f.z) < cfg.minDepth) this.sunk = false;
    }
    const water = this.afloat ? this.waterAt(f.x, f.z, f.y) : null;
    this.deep = !!water && water.column > playerConfig.wadeDepth;
    if (this.deep && !cfg.endless) this.breath = Math.max(0, this.breath - dt / cfg.seconds);
    if (this.afloat && this.breath <= 0) {
      this.sunk = true;
      this.afloat = this.deep = false;
      event = 'sink';
    } else if (this.deep && !this.wasDeep && p.onWater) event = 'deep';
    // Um pulo sobre a água funda não conta como chegar de novo nela
    if (event === 'deep') this.wasDeep = true;
    else if (!this.deep) this.wasDeep = false;
    return event;
  }

  /** Mapa novo, volta ao título, teleporte de debug: fôlego cheio, sem nada pela metade. */
  reset(): void {
    this.breath = 1;
    this.sunk = this.afloat = this.deep = this.wasDeep = false;
  }

  /** Pasta "Mizugumo" do painel de debug. */
  addDebug(gui: GUI): void {
    const g = gui.addFolder('Mizugumo');
    g.add(cfg, 'endless').name('Fôlego sem fim');
    g.add(cfg, 'seconds', 1, 20, 0.5).name('Fôlego (s)');
    g.add(cfg, 'refill', 0.5, 10, 0.5).name('Recarga (s)');
    g.add(cfg, 'minDepth', 0.1, 1, 0.05).name('Água mínima (m)');
    g.add(cfg, 'sinkIn', 0, 0.3, 0.01).name('Pés na água (m)');
    g.add({ fill: () => this.reset() }, 'fill').name('Encher o fôlego');
    g.close();
  }

  /**
   * A água em (x, z): a superfície e a coluna d'água até o que houver embaixo (o terreno, uma
   * passarela submersa, a laje de uma ponte). null sem água ali. A sonda sai um degrau acima de
   * `fromY` (os pés dela agora), para não pegar uma ponte por cima da cabeça.
   */
  private waterAt(x: number, z: number, fromY: number): { surface: number; column: number } | null {
    const from = fromY + PROBE_UP;
    const hit = this.physics.world.castRay(
      new RAPIER.Ray({ x, y: from, z }, DOWN),
      PROBE_REACH,
      true,
      RAPIER.QueryFilterFlags.EXCLUDE_SENSORS,
      undefined,
      this.player.collider,
      undefined,
      notCharacter,
    );
    const bottom = hit ? from - hit.timeOfImpact : from - PROBE_REACH;
    const column = this.waterDepthAt(x, bottom, z);
    return column > 0 ? { surface: bottom + column, column } : null;
  }
}
