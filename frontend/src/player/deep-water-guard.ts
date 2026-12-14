import * as THREE from 'three';
import { playerConfig as cfg } from '../data/config';
import type { Level } from '../world/level';
import type { PlayerController } from './player-controller';

/** Quem pode tirar a Nagi da água funda (o Mogu, por companion/ride.ts). */
export interface Rescuer {
  /** Dá para resgatá-la agora, com os pés em `feet`? */
  canRescue(feet: THREE.Vector3): boolean;
  /** Começa o resgate: daqui em diante ela está com ele. */
  rescue(): void;
}

/** safe: nada aconteceu · returned: voltou para o seco sozinha · rescued: o Mogu a buscou. */
export type WaterOutcome = 'safe' | 'returned' | 'rescued';

/**
 * A Nagi não sabe nadar: se a água passa do peito, o Mogu vem buscá-la (se estiver perto e com
 * água no prato) ou ela volta para o último lugar seco em que pisou.
 */
export class DeepWaterGuard {
  private readonly safeSpot = new THREE.Vector3();
  /**
   * Para onde ir se o lugar seco afundou (a água do templo sobe): na ordem, o primeiro seco. O main
   * dá a lanterna do ponto de retorno (player/checkpoint.ts) e a partida do mapa.
   */
  private fallbacks: () => readonly (Readonly<THREE.Vector3> | null)[] = () => [];
  /** Ver `onDryGround`. */
  private dryGround = false;

  constructor(
    private level: Pick<Level, 'spawn' | 'waterDepthAt'>,
    private readonly player: PlayerController,
    private rescuer: Rescuer | null = null,
  ) {
    this.safeSpot.copy(level.spawn);
  }

  /**
   * O último lugar seco em que ela pisou (é o que o jogo salva), conferido agora: se a água subiu
   * sobre ele, vira o primeiro ponto de reserva seco.
   */
  get safe(): Readonly<THREE.Vector3> {
    return this.checkedSafe();
  }

  /**
   * O mundo mudou (outro mapa): o lugar seguro volta a ser o ponto de partida do novo (se for seco;
   * na água, vale a reserva).
   */
  setLevel(level: Pick<Level, 'spawn' | 'waterDepthAt'>): void {
    this.level = level;
    this.safeSpot.copy(level.spawn);
    this.checkedSafe();
  }

  setRescuer(rescuer: Rescuer | null): void {
    this.rescuer = rescuer;
  }

  /** Os pontos de reserva, para quando o lugar seco afunda (ver `fallbacks`). */
  setFallbacks(fallbacks: () => readonly (Readonly<THREE.Vector3> | null)[]): void {
    this.fallbacks = fallbacks;
  }

  /** Pouca água (ou nenhuma) acima de `p`, agora. */
  private isDry(p: Readonly<THREE.Vector3>): boolean {
    return !this.level.waterDepthAt || this.level.waterDepthAt(p.x, p.y, p.z) < cfg.safeSpotDepth;
  }

  /**
   * O lugar seguro, conferido: a água pode ter subido sobre ele depois de guardado (a rampa e o salão
   * dos sinos do templo enchem). Afundou: troca pelo primeiro ponto de reserva seco. Nenhum seco:
   * fica o que era (não há para onde ir melhor).
   */
  private checkedSafe(): THREE.Vector3 {
    if (this.isDry(this.safeSpot)) return this.safeSpot;
    for (const p of this.fallbacks()) {
      if (p && this.isDry(p)) return this.safeSpot.copy(p);
    }
    return this.safeSpot;
  }

  /**
   * No último passo ela pisava chão seco e firme, e o lugar seguro foi guardado ali. Só então o
   * ponto de retorno da lanterna pode usar `safe` (montada, sobre a água ou numa jangada, ele é velho).
   */
  get onDryGround(): boolean {
    return this.dryGround;
  }

  /** Chamar depois de `player.postPhysics()`. */
  fixedUpdate(): WaterOutcome {
    this.dryGround = false;
    // Montada, a água funda é do Mogu; de pé sobre ela (mizugumo, player/mizugumo.ts), não há o que
    // resgatar, e a água não vira o lugar seguro
    if (!this.level.waterDepthAt || this.player.state === 'ride' || this.player.onWater) return 'safe';
    const feet = this.player.feet;
    const depth = this.level.waterDepthAt(feet.x, feet.y, feet.z);
    if (depth > cfg.wadeDepth) {
      if (this.rescuer?.canRescue(feet)) {
        this.rescuer.rescue();
        return 'rescued';
      }
      // Conferido antes: se a água subiu sobre ele, voltar ali era afundar de novo a cada passo
      this.player.teleport(this.checkedSafe());
      return 'returned';
    }
    // Em cima do que boia (a jangada deriva e gira) não: quando ela voltasse, ele já teria ido embora
    if (this.player.grounded && depth < cfg.safeSpotDepth && !this.player.standingOnMover()) {
      this.safeSpot.copy(feet).setY(feet.y + 0.05);
      this.dryGround = true;
    }
    return 'safe';
  }
}
