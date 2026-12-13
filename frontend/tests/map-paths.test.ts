import { describe, expect, it } from 'vitest';
import { MAPS } from '../src/world/maps';
import { samplePath } from '../src/world/paths';
import { buildWorldGround, type WorldGround } from '../src/world/world-level';
import { PlayerSim } from './support/player-sim';

/**
 * Os caminhos de Iwane e Homura, andados pela Nagi de verdade (o controle com o `onSteepWall`, que
 * tira o "chão" dos paredões): as trilhas sobem encostas e beiram penhascos, e nenhuma pode virar
 * parede. Só o chão do mapa, como em paths.test.ts para Minasoko.
 */
describe.each(['iwane', 'homura'])('caminhos de %s', (id) => {
  it('a Nagi percorre cada caminho andando, de ponta a ponta', async () => {
    const def = MAPS[id];
    let ground!: WorldGround;
    const sim = await PlayerSim.create({
      level: (physics) => {
        ground = buildWorldGround(physics, def);
        return { spawn: ground.spawn, sync: () => {} };
      },
    });
    sim.step(0.3);
    expect(def.paths?.length ?? 0).toBeGreaterThan(0);
    for (const path of def.paths ?? []) {
      const pts = samplePath(path, 2);
      let next = 1;
      sim.placeAt(pts[0].x, pts[0].z, ground.terrain.heightAt(pts[0].x, pts[0].z));
      sim.onStep = () => {
        const f = sim.feet;
        while (next < pts.length - 1 && Math.hypot(pts[next].x - f.x, pts[next].z - f.z) < 1.2) next++;
        const d = Math.hypot(pts[next].x - f.x, pts[next].z - f.z);
        if (d > 0.05) sim.move((pts[next].x - f.x) / d, -(pts[next].z - f.z) / d);
      };
      sim.input.sprint = true;
      sim.step(pts.length * 2 * 0.45 + 4); // folga: bem mais devagar que a corrida dela
      sim.onStep = null;
      const end = pts[pts.length - 1];
      expect(Math.hypot(end.x - sim.feet.x, end.z - sim.feet.z), `${id}: ${path.name}`).toBeLessThan(1.5);
    }
  }, 180_000);
});
