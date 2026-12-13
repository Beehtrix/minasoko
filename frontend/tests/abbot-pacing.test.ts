import { describe, expect, it } from 'vitest';
import { sphereTouchesTarget } from '../src/combat/targets';
import { abbotConfig as cfg, healthConfig, playerConfig } from '../src/data/config';
import { Abbot, actPhase } from '../src/enemies/abbot';
import { BossDirector, HALL, findArena, type BossFoe } from '../src/enemies/boss-director';
import { ATTACKS, attackConfig, type AttackDef, type AttackId } from '../src/player/attacks';
import { mizugumoConfig } from '../src/player/mizugumo';
import type { MapDefinition, WaterBody } from '../src/world/maps/map-definition';
import { PickupLedger } from '../src/world/pickups';
import type { Site } from '../src/world/village-layout';
import { WaterLevels } from '../src/world/water-levels';

/**
 * O ritmo da luta com o Abade: uma Nagi-robô que bate combos sem parar (o pior caso do playtest: "a
 * fase 1 cai rápido com golpes seguidos"), rola quando vê o aviso de um golpe, toca os três sinos na
 * fase 2 e caça as janelas da fase 3 em cima d'água (com os mizugumo). Mede quanto dura cada fase.
 * A meta (fase 8): ~60–90 s por fase para quem joga. O robô é bom (reage em 0,3 s, nunca erra a
 * direção da esquiva e não perde vida), então para ele a faixa é ~50–65 s: um jogador de verdade fica
 * no meio da meta ou acima.
 *
 * O salão é o do mapa (as medidas de temple.ts), com o diretor, a água e o registro de verdade; só a
 * Nagi é de mentira: anda em linha reta, rola, e os golpes dela são os da tabela (player/attacks.ts)
 * com o acerto de verdade (`sphereTouchesTarget`).
 */
const FLOOR = 0.8;
const DT = 1 / 60;
/** O tempo de reação do robô (s) ao aviso de um golpe. */
const REACT = 0.3;
/** Quanto tempo o gesto de tocar o sino leva, e em que instante o tronco bate (nagi-clips.ts `ring`). */
const RING_TIME = 1.4;
const RING_AT = 0.9;
/** Os funayūrei da fase 2 atrapalham o caminho até os sinos: um tanto (s) a mais por sino. */
const SHADE_TAX = 1.5;

const site: Site = {
  name: HALL.site,
  x: 35,
  z: -52,
  yaw: 0,
  halfX: 12.5,
  halfZ: 9.5,
  blend: 1,
  height: FLOOR,
  pieces: [
    { model: 'temple-hall', piece: 'temple-hall' },
    { model: 'sunken-bell', piece: 'sunken-bell', dx: -11.2, dz: -1.5, dyaw: Math.PI / 2, tag: 'sino lateral 1' },
    { model: 'sunken-bell', piece: 'sunken-bell', dx: 11.2, dz: -1.5, dyaw: -Math.PI / 2, tag: 'sino lateral 2' },
    { model: 'sunken-bell', piece: 'sunken-bell', dx: 9, dz: -8.2, tag: 'sino lateral 3' },
    // As colunas do salão (temple.ts HALL_STUMPS): o fôlego dos mizugumo volta em cima delas
    ...[
      [-9.6, 6.2],
      [9.4, 8.2],
      [-3.4, 2.6],
      [3.4, -2.6],
    ].map(([dx, dz], i) => ({ model: 'temple-ruins', piece: 'temple-pillar-stump', dx, dz, tag: `coluna do salão ${i + 1}` })),
  ],
} as unknown as Site;

const salao: WaterBody = {
  name: 'salão',
  level: FLOOR + cfg.water.ankle,
  source: { x: site.x, z: site.z },
  look: {} as WaterBody['look'],
  control: { id: HALL.water, min: FLOOR + cfg.water.ankle, max: FLOOR + cfg.water.deep },
};
const def = { id: 'templo', sites: [site], waters: [salao], siteHeight: () => FLOOR } as unknown as MapDefinition;

/** O que o robô fez numa luta. */
interface Report {
  /** Duração (s) de cada fase, da luta valendo à troca; e a luta toda. */
  phases: [number, number, number];
  total: number;
  /** Golpes dela que contaram, e os que ele aparou. */
  landed: number;
  parried: number;
  /** Vida que a Nagi perdeu (pontos; ela tem `healthConfig.max`). */
  hurt: number;
  /** Quantas vezes ele entrou em guarda. */
  guards: number;
}

/** A Nagi-robô contra o Abade, até a derrota (ou `limit` s). */
function fight(seed = 7, limit = 600): Report {
  const waters = new WaterLevels('templo', def.waters);
  const ledger = new PickupLedger();
  const abbot = new Abbot(null, null);
  const arena = findArena(def)!;
  const director = new BossDirector(arena, abbot, { waters, ledger, groundAt: () => FLOOR, shades: null, random: seeded(seed) });

  // A Nagi: posição, frente, o que está fazendo
  const me = { x: site.x, z: site.z + 7, facing: Math.PI, feet: FLOOR };
  let attack: AttackId | null = null;
  let at = 0;
  let hitsDone = 0;
  let roll = -1;
  let rollDir = { x: 0, z: 0 };
  let rollCooldown = 0;
  let knock = 0;
  let knockDir = { x: 0, z: 0 };
  let iframes = 0;
  let ringing = -1;
  let ringingBell = -1;
  let shadeWait = 0;
  let breath = 1;
  let refilling = false;

  const report: Report = { phases: [0, 0, 0], total: 0, landed: 0, parried: 0, hurt: 0, guards: 0 };
  let clock = 0;
  let phaseStart = -1;
  let phase = 1;
  let wasGuard = false;

  const surface = (): number => waters.levelOf(HALL.water);
  const dodging = (): boolean => roll >= 0 && roll / playerConfig.rollTime >= playerConfig.rollIframes[0] && roll / playerConfig.rollTime <= playerConfig.rollIframes[1];
  const toward = (x: number, z: number): { x: number; z: number; d: number } => {
    const dx = x - me.x;
    const dz = z - me.z;
    const d = Math.hypot(dx, dz);
    return d > 1e-6 ? { x: dx / d, z: dz / d, d } : { x: 0, z: 0, d: 0 };
  };
  /** Anda `speed` m/s na direção (x, z), sem entrar no corpo dele (sólido fora d'água). */
  const walk = (dx: number, dz: number, speed: number): void => {
    let nx = me.x + dx * speed * DT;
    let nz = me.z + dz * speed * DT;
    if (abbot.act !== 'under' && abbot.act !== 'sink' && director.stage === 'fight') {
      const gap = cfg.radius + playerConfig.radius;
      const ox = nx - abbot.position.x;
      const oz = nz - abbot.position.z;
      const d = Math.hypot(ox, oz);
      if (d < gap && d > 1e-4) {
        nx = abbot.position.x + (ox / d) * gap;
        nz = abbot.position.z + (oz / d) * gap;
      }
    }
    me.x = nx;
    me.z = nz;
  };
  const startRoll = (dx: number, dz: number): void => {
    if (roll >= 0 || rollCooldown > 0 || knock > 0) return;
    attack = null;
    roll = 0;
    rollDir = { x: dx, z: dz };
  };
  /** O aviso de um golpe dele que a pegaria: rola (para longe, ou através da onda). */
  const dodge = (): void => {
    if (roll >= 0 || knock > 0) return;
    const a = abbot;
    const away = toward(a.position.x, a.position.z);
    const part = actPhase(a.act, a.t);
    const reach: Partial<Record<string, number>> = {
      sweep: cfg.sweep.reach + 0.8,
      thrust: cfg.thrust.reach + cfg.thrust.lunge + 0.8,
      counter: cfg.guard.counter.reach + 0.8,
    };
    const windup = a.act === 'sweep' ? cfg.sweep.windup : a.act === 'thrust' ? cfg.thrust.windup : a.act === 'counter' ? cfg.guard.counter.windup : 0;
    if (part === 'windup' && reach[a.act] !== undefined && away.d < reach[a.act]! && a.t >= Math.min(REACT, windup - 0.2)) return startRoll(-away.x, -away.z);
    // O salto: sai de baixo de onde ele vai cair; a onda: rola através dela, para o lado dele
    if (a.act === 'slam' && part === 'strike') {
      const land = toward(a.aim.x, a.aim.z);
      if (land.d < cfg.slam.impact + 1) {
        const left = cfg.slam.windup + cfg.slam.air - a.t;
        if (left < 0.4) return startRoll(-land.x || 1, -land.z);
      }
    }
    const w = a.wave;
    if (w && !w.struck) {
      const d = Math.hypot(me.x - w.x, me.z - w.z);
      const gap = d - w.radius;
      if (gap > 0 && gap < cfg.slam.waveWidth / 2 + playerConfig.radius + cfg.slam.waveSpeed * 0.12) {
        const back = toward(w.x, w.z);
        return startRoll(back.x, back.z);
      }
    }
  };
  /**
   * O mergulho: enquanto ele anda por baixo atrás dela, ela espera num toco de coluna (o fôlego
   * enche); quando as bolhas piscam (falta pouco), corre para longe de onde ele vai emergir, sem sair
   * do salão, até o golpe da subida passar. Devolve se está cuidando disso.
   */
  const flee = (): boolean => {
    const a = abbot;
    const left = a.act === 'under' ? cfg.dive.under - a.t : a.act === 'sink' ? Infinity : a.act === 'emerge' && a.t < cfg.dive.emerge * 0.6 ? 0 : -1;
    if (left < 0) return false;
    attack = null;
    if (left > cfg.dive.warn - REACT) {
      rest();
      return true;
    }
    const away = toward(a.aim.x, a.aim.z);
    if (away.d > cfg.dive.radius + playerConfig.radius + 1) return true;
    // Para longe; perto da parede, de lado (o salão é um retângulo alinhado aos eixos aqui)
    let dx = -away.x || 1;
    let dz = -away.z;
    const lx = me.x - site.x;
    const lz = me.z - site.z;
    if (Math.abs(lx) > site.halfX - 2 && Math.sign(dx) === Math.sign(lx)) dx = 0;
    if (Math.abs(lz) > site.halfZ - 2 && Math.sign(dz) === Math.sign(lz)) dz = 0;
    if (dx === 0 && dz === 0) dz = -Math.sign(lz) || 1;
    const len = Math.hypot(dx, dz);
    walk(dx / len, dz / len, playerConfig.runSpeed);
    return true;
  };
  /** Vai ao toco mais perto (correndo) e, em cima dele, o fôlego enche. */
  const rest = (): void => {
    const near = rests.reduce((b, c) => (Math.hypot(c.x - me.x, c.z - me.z) < Math.hypot(b.x - me.x, b.z - me.z) ? c : b));
    const go = toward(near.x, near.z);
    if (go.d > 0.6) walk(go.x, go.z, playerConfig.runSpeed);
    else breath = Math.min(1, breath + DT / mizugumoConfig.refill + DT / mizugumoConfig.seconds);
  };
  /** Os tocos onde ela recarrega o fôlego: as colunas do mapa e o toco baixo do leste da peça. */
  const rests = arena.columns.filter((_, i) => i < arena.columns.length - HALL.pillars.length || i === arena.columns.length - 1);

  for (; clock < limit; clock += DT) {
    // A água debaixo dela: com os sapatos, de pé na superfície quando passa de um palmo
    const column = surface() - FLOOR;
    me.feet = column >= mizugumoConfig.minDepth ? surface() - mizugumoConfig.sinkIn : FLOOR;
    const foe: BossFoe = { x: me.x, y: me.feet, z: me.z, radius: playerConfig.radius, height: playerConfig.height, dodging: dodging(), inside: true };
    const strikes = director.fixedUpdate(DT, foe);
    waters.update(DT);
    // A pose dele (o quanto está de joelhos muda a altura do corpo que leva golpe)
    abbot.update(DT, clock);
    for (const s of strikes) {
      if (iframes > 0) continue;
      report.hurt += s.damage;
      iframes = healthConfig.iframes;
      knock = playerConfig.knockTime;
      knockDir = { x: s.dirX, z: s.dirZ };
      attack = null;
      ringing = -1;
    }
    iframes -= DT;
    rollCooldown -= DT;

    // As fases
    if (director.stage === 'fight' && phaseStart < 0) phaseStart = clock;
    if (director.phase !== phase && phaseStart >= 0) {
      report.phases[phase - 1] = clock - phaseStart;
      phaseStart = clock;
      phase = director.phase;
    }
    if (director.stage === 'defeat' || director.stage === 'done') {
      report.phases[phase - 1] = clock - phaseStart;
      break;
    }
    const guarding = abbot.act === 'guard';
    if (guarding && !wasGuard) report.guards++;
    wasGuard = guarding;

    // Fôlego dos sapatos sobre a água funda (fase 3): acabou, ela volta ao toco mais perto
    const deep = column > playerConfig.wadeDepth;
    if (deep) breath -= DT / mizugumoConfig.seconds;

    // O empurrão do golpe: sem controle
    if (knock > 0) {
      knock -= DT;
      walk(knockDir.x, knockDir.z, 7 * (knock / playerConfig.knockTime));
      continue;
    }
    // O rolamento
    if (roll >= 0) {
      roll += DT;
      const u = roll / playerConfig.rollTime;
      walk(rollDir.x, rollDir.z, playerConfig.rollSpeed + (playerConfig.rollEndSpeed - playerConfig.rollSpeed) * u);
      if (u >= 1) {
        roll = -1;
        rollCooldown = playerConfig.rollCooldown;
      }
      continue;
    }
    dodge();
    if (roll >= 0 || (deep && flee())) continue;

    // Pouco fôlego: ela corre para o toco mais perto e espera encher (em cima dele não gasta)
    if (deep && (breath < 0.35 || refilling)) {
      attack = null;
      refilling = breath < 0.98;
      rest();
      continue;
    }
    if (!deep) breath = Math.min(1, breath + DT / mizugumoConfig.refill);

    // Tocando um sino
    if (ringing >= 0) {
      const before = ringing;
      ringing += DT;
      if (before < RING_AT && ringing >= RING_AT) director.ringBell(ringingBell);
      if (ringing >= RING_TIME) ringing = -1;
      continue;
    }

    // Golpeando: a tabela da Nagi, emendando sempre que dá (o botão martelado)
    if (attack) {
      const d: AttackDef = ATTACKS[attack];
      at = Math.min(1, at + DT / d.time);
      const aim = toward(abbot.position.x, abbot.position.z);
      if (at < attackConfig.aimUntil && aim.d > 0) me.facing = Math.atan2(aim.x, aim.z);
      const [from, to] = d.lungeAt;
      const lunge = d.lunge * Math.sin(Math.PI * Math.min(1, Math.max(0, (at - from) / (to - from))));
      walk(Math.sin(me.facing), Math.cos(me.facing), lunge);
      while (hitsDone < d.hits.length && at >= d.hits[hitsDone]) {
        hitsDone++;
        const fx = Math.sin(me.facing);
        const fz = Math.cos(me.facing);
        const c = { x: me.x + fx * d.reach, y: me.feet + playerConfig.height / 2 + d.height, z: me.z + fz * d.reach };
        if (abbot.alive && sphereTouchesTarget(c.x, c.y, c.z, d.radius, abbot)) {
          const took = abbot.takeHit({ damage: d.damage, dirX: fx, dirZ: fz, knockback: d.knockback, lift: d.lift, finisher: !!d.finisher, ...c, attack });
          if (took) report.landed++;
          else if (abbot.act === 'guard' || abbot.act === 'counter') report.parried++;
        }
      }
      if (d.next && at >= d.chainAt && wantsToHit()) {
        attack = d.next;
        at = 0;
        hitsDone = 0;
      } else if (at >= 1) attack = null;
      continue;
    }

    // Fase 2 com o véu: os sinos, um por um
    if (director.phase === 2 && abbot.veil && director.stage === 'fight') {
      const next = [0, 1, 2].find((i) => director.canRing(i));
      if (next !== undefined) {
        const stand = arena.bells[next].stand;
        const go = toward(stand.x, stand.z);
        if (go.d > 0.5) walk(go.x, go.z, playerConfig.jogSpeed);
        else if (shadeWait < SHADE_TAX) shadeWait += DT;
        else {
          shadeWait = 0;
          ringing = 0;
          ringingBell = next;
        }
        continue;
      }
    }

    // Atrás dele: chega perto e bate
    const aim = toward(abbot.position.x, abbot.position.z);
    if (aim.d > 0) me.facing = Math.atan2(aim.x, aim.z);
    if (wantsToHit() && aim.d < 2.1) {
      attack = 'slash1';
      at = 0;
      hitsDone = 0;
    } else if (aim.d > 1.6 && abbot.act !== 'under' && abbot.act !== 'sink') walk(aim.x, aim.z, playerConfig.jogSpeed);
  }
  report.total = clock;
  return report;

  /** Vale a pena bater agora? (ele pega golpe e não está debaixo d'água nem com o véu) */
  function wantsToHit(): boolean {
    return abbot.alive && !abbot.veil;
  }
}

/** Um sorteio repetível (os golpes e o fôlego dele). */
function seeded(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 2 ** 32;
  };
}

describe('o ritmo da luta com o Abade', () => {
  it('a Nagi batendo combos sem parar leva ~50–65 s em cada fase (o robô não erra: quem joga, mais)', () => {
    for (const seed of [7, 11, 23]) {
      const r = fight(seed);
      console.log(`Abade (sorteio ${seed}): fases ${r.phases.map((p) => p.toFixed(0)).join(' / ')} s; ${r.landed} golpes, ${r.parried} aparados, ${r.guards} guardas; a Nagi perdeu ${r.hurt}`);
      for (const [i, p] of r.phases.entries()) {
        expect(p, `fase ${i + 1} (sorteio ${seed})`).toBeGreaterThan(40);
        expect(p, `fase ${i + 1} (sorteio ${seed})`).toBeLessThan(80);
      }
      // A guarda trabalhou: martelando, ele aparou e contra-atacou várias vezes
      expect(r.guards).toBeGreaterThan(10);
      expect(r.parried).toBeGreaterThan(10);
    }
  });

  it('antes (48 de vida, sem guarda) a fase 1 caía em segundos: a guarda e a vida nova é que seguram', () => {
    const hp = cfg.hp;
    const phases = cfg.phases;
    const after = cfg.guard.after;
    try {
      Object.assign(cfg, { hp: 48, phases: [2 / 3, 1 / 3] });
      cfg.guard.after = [99, 99];
      expect(fight(7).phases[0]).toBeLessThan(10);
    } finally {
      Object.assign(cfg, { hp, phases });
      cfg.guard.after = after;
    }
  });
});
