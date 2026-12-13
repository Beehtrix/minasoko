import * as THREE from 'three';
import type { Action } from '../core/input';
import type { PlayerController } from '../player/player-controller';
import type { Rescuer } from '../player/deep-water-guard';
import { moguConfig, type Mogu, type MoguWorld } from './mogu';

/** Os números da montaria (docs/design/mechanics.md, "Resgate" e "Montada no Mogu"). */
export const rideConfig = {
  /** Até onde (m) o Mogu vem buscá-la na água funda, e quanto do prato o resgate gasta. */
  rescueReach: 16,
  rescueCost: 0.25,
  /** Quanto dura (s) a subida para as costas dele: no resgate (ele vem de baixo) e por vontade dela. */
  rescueTime: 1,
  boardTime: 0.5,
  /** Ela sobe por vontade própria (Interagir) com ele nadando a até isto (m). */
  mountReach: 2.2,
  /**
   * O assento, medido dos pés dele (m): nadando ele deita, e o casco fica 0,66 m acima dos pés e
   * 0,23 m à frente deles (o corpo gira em torno do peito, ver Mogu.render).
   */
  seatHeight: 0.68,
  seatForward: 0.23,
  /** No resgate ela espera com a água por aqui, abaixo da superfície (m). */
  holdBelow: 1.15,
  /** Empurrando contra a margem por este tempo (s), ela desce. */
  shorePush: 0.3,
  /** Onde ela procura chão para descer: a estas distâncias (m) à frente dele. */
  landAt: [1.2, 1.8, 2.5, 3.2],
  /** Água (m) que ainda serve de chão para descer: no raso ela desce andando. */
  landDepth: 0.45,
  /** Ele fora da água funda por este tempo (s), com ela nas costas: ela desce. */
  stranded: 0.6,
};
const cfg = rideConfig;

/** off: ela anda sozinha · boarding: subindo nas costas dele · riding: montada */
export type RideState = 'off' | 'boarding' | 'riding';

/** O que a montaria lê do input. */
export interface RideInput {
  move: { x: number; y: number };
  sprint: boolean;
  consume(action: Action): boolean;
}

/** Ações que, montada, não fazem nada (e não podem ficar guardadas para quando ela descer). */
const IGNORED_WHILE_RIDING: Action[] = ['roll', 'attack', 'crouch', 'interact', 'lockOn'];

/**
 * A Nagi nas costas do Mogu. Na água funda ele vem buscá-la (o resgate, chamado pelo
 * DeepWaterGuard) ou ela sobe por vontade própria; montada, as teclas de movimento guiam os dois,
 * e ela desce empurrando contra a margem ou pulando perto do seco.
 *
 * A cada passo de física: `preStep` (input) antes de tudo, e `seat` depois do `mogu.fixedUpdate`
 * e antes do `physics.step` (é quando já se sabe para onde ele vai neste passo).
 */
export class Ride implements Rescuer {
  state: RideState = 'off';
  /** Quantas vezes ele a tirou da água funda. */
  rescues = 0;

  private clock = 0;
  private duration = 0;
  private push = 0;
  private strandedTime = 0;
  private readonly hold = new THREE.Vector3();
  private readonly seatPoint = new THREE.Vector3();
  private readonly at = new THREE.Vector3();
  private readonly wish = new THREE.Vector3();

  /** `available`: o Mogu está em cena (no acampamento da tela de início ele não está). */
  constructor(
    private readonly player: PlayerController,
    private readonly mogu: Mogu,
    private world: MoguWorld,
    private readonly available: () => boolean = () => true,
  ) {}

  /** Ela está com ele (subindo ou já montada). */
  get mounted(): boolean {
    return this.state !== 'off';
  }

  /** Troca de mapa: o mundo é outro. */
  setWorld(world: MoguWorld): void {
    this.world = world;
  }

  // ---------- resgate (DeepWaterGuard) ----------

  canRescue(feet: THREE.Vector3): boolean {
    const m = this.mogu.feet;
    // Na água parada das dungeons ele não a leva: ela volta ao seco (o caminho é o do quebra-cabeça)
    if (this.world.noRide?.(feet.x, feet.z)) return false;
    return this.state === 'off' && this.available() && this.mogu.dish >= cfg.rescueCost && Math.hypot(m.x - feet.x, m.z - feet.z) <= cfg.rescueReach;
  }

  /** Ela afundou: ele mergulha, aparece debaixo dela e a traz à tona, gastando parte do prato. */
  rescue(): void {
    const feet = this.player.feet;
    const surface = feet.y + Math.max(0, this.world.waterDepth(feet.x, feet.y, feet.z));
    this.hold.set(feet.x, surface - cfg.holdBelow, feet.z);
    this.mogu.spill(cfg.rescueCost, false);
    this.mogu.dive(feet.x, feet.z, surface, this.player.facing);
    this.board(cfg.rescueTime);
    this.rescues++;
  }

  // ---------- por vontade dela ----------

  /** Dá para subir agora: ele nadando em água funda, ela perto, de pé (na margem ou no raso). */
  canMount(): boolean {
    if (this.state !== 'off' || !this.available() || !this.mogu.swimming || this.player.state !== 'move') return false;
    const m = this.mogu.feet;
    const p = this.player.feet;
    if (Math.hypot(m.x - p.x, m.z - p.z) > cfg.mountReach || Math.abs(m.y - p.y) > 1.6) return false;
    if (this.world.noRide?.(m.x, m.z)) return false;
    // A fundura de verdade, do fundo até a superfície (ele boia acima do fundo)
    const floor = this.mogu.groundAt(m.x, m.z, m.y + 2, 10);
    return floor !== null && this.world.waterDepth(m.x, floor, m.z) >= moguConfig.rideMinDepth;
  }

  // ---------- passo de física ----------

  /** Ela sobe nas costas dele por vontade própria (Interagir; quem decide é o jogo). Devolve se subiu. */
  mount(): boolean {
    if (!this.canMount()) return false;
    this.hold.copy(this.player.feet);
    this.board(cfg.boardTime);
    return true;
  }

  /** Antes de tudo no passo: lê o input (guiar, descer). */
  preStep(dt: number, input: RideInput, cameraYaw: number): void {
    if (this.state === 'off') return;
    const jump = input.consume('jump');
    for (const action of IGNORED_WHILE_RIDING) input.consume(action);
    if (this.state === 'boarding') {
      this.mogu.steer(this.wish.set(0, 0, 0), false);
      return;
    }
    // Para onde, relativo à câmera (como a Nagi a pé: frente = (-sin, -cos))
    const sin = Math.sin(cameraYaw);
    const cos = Math.cos(cameraYaw);
    this.wish.set(input.move.x * cos - input.move.y * sin, 0, -input.move.x * sin - input.move.y * cos);
    if (this.wish.lengthSq() > 1) this.wish.normalize();
    this.mogu.steer(this.wish, input.sprint);

    this.push = this.mogu.atShore && this.wish.length() > 0.5 ? this.push + dt : 0;
    this.strandedTime = this.mogu.swimming ? 0 : this.strandedTime + dt;
    if (jump || this.push > cfg.shorePush) this.dismount();
    else if (this.strandedTime > cfg.stranded && !this.dismount()) this.dropOff();
  }

  /** Depois do `mogu.fixedUpdate`, antes do `physics.step`: põe a Nagi no assento. */
  seat(dt: number): void {
    if (this.state === 'off') return;
    const f = this.mogu.nextFeet;
    const facing = this.mogu.facing;
    this.seatPoint.set(f.x + Math.sin(facing) * cfg.seatForward, f.y + cfg.seatHeight, f.z + Math.cos(facing) * cfg.seatForward);
    if (this.state === 'boarding') {
      this.clock += dt;
      const t = Math.min(1, this.clock / this.duration);
      this.at.lerpVectors(this.hold, this.seatPoint, t * t * (3 - 2 * t));
      if (t >= 1) this.state = 'riding';
    } else {
      this.at.copy(this.seatPoint);
    }
    this.player.ride(this.at, facing, dt);
  }

  /**
   * Desce para o seco à frente dele (ou para o raso). Devolve false se não há onde pisar: ela
   * continua montada.
   */
  dismount(): boolean {
    if (this.state !== 'riding') return false;
    const w = this.wish.lengthSq() > 0.01 ? Math.atan2(this.wish.x, this.wish.z) : this.mogu.facing;
    const at = this.landToward(w);
    if (!at) return false;
    this.leave(at, w);
    return true;
  }

  /**
   * Montada: o seco mais à mão em volta dele (à frente primeiro), onde ela pisaria se descesse; null
   * no meio da água. É o que o jogo salva, em vez do lugar onde ela subiu.
   */
  landNear(): THREE.Vector3 | null {
    if (this.state === 'off') return null;
    for (let i = 0; i < 8; i++) {
      const at = this.landToward(this.mogu.facing + (i / 8) * Math.PI * 2);
      if (at) return at;
    }
    return null;
  }

  /** O primeiro seco na direção `w` a partir dele (às distâncias de `landAt`), ou null. */
  private landToward(w: number): THREE.Vector3 | null {
    const m = this.mogu.feet;
    for (const k of cfg.landAt) {
      const x = m.x + Math.sin(w) * k;
      const z = m.z + Math.cos(w) * k;
      const y = this.mogu.groundAt(x, z, m.y + moguConfig.floatLine + 3, 10);
      if (y === null || this.world.waterDepth(x, y, z) > cfg.landDepth) continue;
      return new THREE.Vector3(x, y + 0.05, z);
    }
    return null;
  }

  /** Larga tudo (troca de mapa, volta ao título, jogo carregado): ela fica onde está, a pé. */
  reset(): void {
    if (this.state === 'off') return;
    this.state = 'off';
    this.mogu.unmount();
    this.push = 0;
    this.strandedTime = 0;
  }

  private board(duration: number): void {
    this.state = 'boarding';
    this.clock = 0;
    this.duration = duration;
    this.push = 0;
    this.strandedTime = 0;
    this.mogu.mount();
    // Ela sobe: ele afunda um pouco com o peso
    this.mogu.play('carry');
  }

  /** Ele encalhou e não há seco à frente: ela desce ali mesmo, ao lado dele. */
  private dropOff(): void {
    const m = this.mogu.feet;
    this.leave(new THREE.Vector3(m.x, m.y + 0.05, m.z), this.mogu.facing);
  }

  private leave(at: THREE.Vector3, facing: number): void {
    this.reset();
    this.player.teleport(at);
    this.player.face(facing);
    // Ela desceu: ele vira para ela e acena com a cabeça
    this.mogu.play('nod');
  }
}
