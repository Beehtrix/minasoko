import type { AmbientShot } from '../core/ambience';
import { hoeLift } from './villager-acts';
import type { Villager } from './villagers';

/** Um som do trabalho de alguém: o quê, onde e a altura (1 = a de sempre). */
export interface WorkSound {
  kind: AmbientShot;
  x: number;
  z: number;
  vary: number;
}

interface Last {
  time: number;
  phase: number;
  carrying: boolean;
  pulls: number;
}

/**
 * Os sons do trabalho dos aldeões, tirados do próprio gesto (o mesmo relógio que move os braços):
 * a vassoura a cada varrida, a enxada quando bate na terra, a roldana a cada puxada (e o balde de
 * vez em quando), a palha do varal, a rede, o fardo largado, os passos de quem anda.
 * Só a conta; quem toca é core/ambience.ts.
 */
export class VillageSounds {
  private readonly last = new Map<Villager, Last>();

  update(villagers: readonly Villager[]): WorkSound[] {
    const out: WorkSound[] = [];
    for (const v of villagers) {
      const before = this.last.get(v);
      const now = { time: v.workTime, phase: v.stridePhase, carrying: v.carrying, pulls: before?.pulls ?? 0 };
      this.last.set(v, now);
      if (!before || !v.object.visible) continue;
      const at = (kind: AmbientShot, vary = 1): void => void out.push({ kind, x: v.position.x, z: v.position.z, vary });
      // Cruzou um ponto do ciclo entre o quadro passado e este (`period` s, no instante `at` do ciclo)
      const crossed = (period: number, mark = 0): boolean => {
        const a = (before.time - mark) / period;
        const b = (now.time - mark) / period;
        return Math.floor(b) > Math.floor(a);
      };
      const working = v.working > 0.5;
      switch (v.job) {
        case 'sweep':
          if (working && crossed((Math.PI * 2) / 2.5)) at('broom');
          break;
        case 'hoe':
          // A enxada desce entre 50% e 66% do golpe: o som é quando ela toca a terra
          if (working && crossed(2.6, 2.6 * 0.64) && hoeLift(now.time) < 0.2) at('hoe');
          break;
        case 'draw-water':
          if (working && crossed(Math.PI / 3.1)) {
            now.pulls++;
            at('pulley', now.pulls % 2 ? 1 : 0.86);
            if (now.pulls % 6 === 0) at('bucket');
          }
          break;
        case 'tend-rack':
          if (working && crossed((Math.PI * 2) / 1.5)) at('rustle');
          break;
        case 'mend-net':
          if (working && crossed((Math.PI * 2) / 4.7) && Math.random() < 0.5) at('net');
          break;
        case 'carry':
          if (before.carrying && !now.carrying) at('bale');
          break;
      }
      // Passos de quem anda: a cada meia passada
      if (v.speed > 0.3 && Math.floor(now.phase / Math.PI) !== Math.floor(before.phase / Math.PI)) at('step');
    }
    return out;
  }
}
