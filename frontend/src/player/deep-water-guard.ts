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

  constructor(
    private level: Pick<Level, 'spawn' | 'waterDepthAt'>,
    private readonly player: PlayerController,
    private rescuer: Rescuer | null = null,
  ) {
    this.safeSpot.copy(level.spawn);
  }

  /** O último lugar seco em que ela pisou (é o que o jogo salva). */
  get safe(): Readonly<THREE.Vector3> {
    return this.safeSpot;
  }

  /** O mundo mudou (outro mapa): o lugar seguro volta a ser o ponto de partida do novo. */
  setLevel(level: Pick<Level, 'spawn' | 'waterDepthAt'>): void {
    this.level = level;
    this.safeSpot.copy(level.spawn);
  }

  setRescuer(rescuer: Rescuer | null): void {
    this.rescuer = rescuer;
  }

  /** Chamar depois de `player.postPhysics()`. */
  fixedUpdate(): WaterOutcome {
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
      this.player.teleport(this.safeSpot);
      return 'returned';
    }
    if (this.player.grounded && depth < 0.25) this.safeSpot.copy(feet).setY(feet.y + 0.05);
    return 'safe';
  }
}
