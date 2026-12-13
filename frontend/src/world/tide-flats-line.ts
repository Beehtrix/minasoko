import type { FeatureContext, MapFeature } from './map-features';
import { SANDBAR, sandbarDistance } from './tide-flats';

/**
 * A primeira vez que a Nagi vê o banco de areia do Alagado fora d'água, ela comenta (fase 8): o
 * jogo não aponta o caminho, mas ela repara nele. Uma vez só: a marca vai nas marcas das conversas
 * (`talk`, dialogue/flags.ts), que vão no save. Quem já abriu o baú do porão (save de antes) já
 * conhece o caminho: a marca entra calada.
 */
export const SANDBAR_LINE = {
  map: 'minasoko',
  /** A marca nas conversas (as conversas podem perguntar por ela). */
  flag: 'nagi:banco',
  line: 'A água baixou… tem um caminho de areia até a ilhota.',
  /** Até onde (m) do traçado do banco ela precisa estar para vê-lo (o alto do sino fica a ~6 m da ponta). */
  sight: 30,
  /**
   * Quanto tempo (s) o banco fica seco com ela por perto antes da fala: não fala no meio de uma
   * chegada (viagem, carregar o jogo) e dá tempo de a água acabar de escorrer.
   */
  wait: 1.5,
  /** Onde se confere o topo seco: pontos do meio do banco (m andados no traçado). */
  samples: [6, 11, 16, 21],
};

/** Um ponto do traçado do banco a `s` m do começo. */
function sandbarPoint(s: number): { x: number; z: number } {
  const pts = SANDBAR.points;
  let left = s;
  for (let i = 0; i + 1 < pts.length; i++) {
    const [ax, az] = pts[i];
    const [bx, bz] = pts[i + 1];
    const len = Math.hypot(bx - ax, bz - az);
    if (left <= len || i + 2 === pts.length) {
      const t = Math.min(1, left / len);
      return { x: ax + (bx - ax) * t, z: az + (bz - az) * t };
    }
    left -= len;
  }
  return { x: pts[0][0], z: pts[0][1] };
}

const SAMPLES = SANDBAR_LINE.samples.map(sandbarPoint);

/** O topo do banco está fora d'água agora (todos os pontos do meio secos)? */
export function sandbarDry(world: Pick<FeatureContext['world'], 'terrain' | 'waterDepthAt'>): boolean {
  return SAMPLES.every((p) => world.waterDepthAt(p.x, world.terrain.heightAt(p.x, p.z) + 0.01, p.z) <= 0);
}

/** Ela está perto o bastante do banco para vê-lo? */
export function seesSandbar(x: number, z: number): boolean {
  return sandbarDistance(x, z).d <= SANDBAR_LINE.sight;
}

/** O relógio da fala: quanto tempo seguido o banco está seco com ela por perto. */
let seen = 0;

export const SANDBAR_LINE_FEATURE: MapFeature = {
  id: 'sandbar-line',

  load() {
    seen = 0;
  },

  update(ctx, dt) {
    if (ctx.world.def.id !== SANDBAR_LINE.map || !ctx.playing || ctx.talk.has(SANDBAR_LINE.flag)) return;
    const chest = ctx.world.tideChests[0];
    if (chest && ctx.ledger.isTaken(chest.key, Date.now())) {
      ctx.talk.add(SANDBAR_LINE.flag);
      return;
    }
    const feet = ctx.player.feet;
    if (!seesSandbar(feet.x, feet.z) || !sandbarDry(ctx.world)) {
      seen = 0;
      return;
    }
    seen += dt;
    if (seen < SANDBAR_LINE.wait) return;
    ctx.talk.add(SANDBAR_LINE.flag);
    ctx.say(SANDBAR_LINE.line);
  },

  reset() {
    seen = 0;
  },
};
