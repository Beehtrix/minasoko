import * as THREE from 'three';
import type { Assets } from '../core/assets';
import type { Physics } from '../core/physics';
import { loadBuilding, type BuildingModel } from '../world/buildings';
import { fromSite, type Site } from '../world/village-layout';
import { CombatTargets } from './targets';
import { TrainingDummy, type TrainingEvent, type TrainingSpot } from './training-dummy';
import { TrainingSpinner, type SpinnerStrike, type SpinnerVictim } from './training-spinner';

export type { TrainingEvent, TrainingSpot } from './training-dummy';

/** Os .glb dos bonecos; sem eles, os provisórios (poste, palha e bambu em formas simples). */
export interface TrainingModels {
  dummy: BuildingModel | null;
  spinner: BuildingModel | null;
}

/** Um boneco num terreno (village-layout.ts): posição e giro no espaço do terreno. */
export interface TrainingPiece {
  kind: TrainingSpot['kind'];
  dx: number;
  dz: number;
  dyaw?: number;
}

/** Os bonecos dos terrenos de um mapa, no mundo. */
export function siteTraining(sites: readonly Site[], siteHeight: (site: Site) => number): TrainingSpot[] {
  return sites.flatMap((site) =>
    (site.training ?? []).map((p): TrainingSpot => {
      const at = fromSite(site, p.dx, p.dz);
      return { kind: p.kind, x: at.x, y: siteHeight(site), z: at.z, yaw: site.yaw + (p.dyaw ?? 0) };
    }),
  );
}

/**
 * O pátio de treino de um mapa (ou da fase de teste): os bonecos de palha e os giratórios, e a
 * lista de alvos que os golpes da Nagi consultam.
 */
export class TrainingYard {
  readonly object = new THREE.Group();
  readonly dummies: TrainingDummy[] = [];
  readonly spinners: TrainingSpinner[] = [];

  /** `targets`: a lista de alvos do mapa, onde os bonecos entram (sem ela, uma só deles). */
  constructor(
    spots: readonly TrainingSpot[],
    physics: Physics,
    models: TrainingModels = { dummy: null, spinner: null },
    readonly targets: CombatTargets = new CombatTargets(),
  ) {
    this.object.name = 'training-yard';
    for (const spot of spots) {
      const one = spot.kind === 'dummy' ? new TrainingDummy(spot, physics, models.dummy) : new TrainingSpinner(spot, physics, models.spinner);
      if (one instanceof TrainingDummy) this.dummies.push(one);
      else this.spinners.push(one);
      this.targets.add(one);
      this.object.add(one.object);
    }
  }

  get empty(): boolean {
    return this.dummies.length + this.spinners.length === 0;
  }

  /**
   * Passo fixo. Devolve os golpes dos braços que tocaram a Nagi neste passo, cada um com o que a
   * guarda dela fez (`outcome`): quem aplica é o receiveStrike do main.ts.
   */
  fixedUpdate(dt: number, victim: SpinnerVictim | null): SpinnerStrike[] {
    for (const d of this.dummies) d.fixedUpdate(dt);
    const strikes: SpinnerStrike[] = [];
    for (const s of this.spinners) {
      const push = s.fixedUpdate(dt, victim);
      if (push) strikes.push(push);
    }
    return strikes;
  }

  render(frameDt: number): void {
    for (const d of this.dummies) d.render(frameDt);
    for (const s of this.spinners) s.render(frameDt);
  }

  /** O que aconteceu com os bonecos desde a última vez (para o som e a palha). */
  takeEvents(): TrainingEvent[] {
    return [...this.dummies.flatMap((d) => d.takeEvents()), ...this.spinners.flatMap((s) => s.takeEvents())];
  }

  dispose(): void {
    for (const d of this.dummies) d.dispose();
    for (const s of this.spinners) {
      s.dispose();
      this.targets.remove(s);
    }
    for (const d of this.dummies) this.targets.remove(d);
    this.object.removeFromParent();
  }
}

/** Carrega os modelos dos bonecos; o que faltar fica no provisório, sem derrubar o jogo. */
export async function loadTrainingModels(assets: Assets): Promise<TrainingModels> {
  const one = (name: string): Promise<BuildingModel | null> =>
    loadBuilding(assets, name).catch(() => {
      console.info(`Sem o modelo "${name}": vai o boneco provisório`);
      return null;
    });
  const [dummy, spinner] = await Promise.all([one('training-dummy'), one('training-spinner')]);
  return { dummy, spinner };
}
