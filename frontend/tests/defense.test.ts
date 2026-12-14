import { describe, expect, it } from 'vitest';
import { defenseConfig } from '../src/data/config';
import {
  ABBOT_GUARD_RULES,
  BLOCK_ONLY,
  ENEMY_GUARD_RULES,
  MELEE,
  NO_DEFENSE,
  UNGUARDABLE,
  abbotGuardRules,
  facesAttack,
  isPerfectDodge,
  resolveDefense,
  type NagiDefense,
} from '../src/combat/defense';

/** A Nagi olhando para +Z, com a guarda que o teste pedir. */
function nagi(over: Partial<NagiDefense> = {}): NagiDefense {
  return { ...NO_DEFENSE, facingX: 0, facingZ: 1, ...over };
}

/** A direção (no plano) a `deg` graus da frente dela (+Z), girando para +X. */
function from(deg: number): [number, number] {
  const a = (deg * Math.PI) / 180;
  return [Math.sin(a) * 2, Math.cos(a) * 2];
}

describe('o cone da frente', () => {
  const half = defenseConfig.guardCone / 2;

  it('de frente e até a beira do cone vale; de lado além dele e de trás, não', () => {
    const def = nagi();
    expect(facesAttack(def, ...from(0))).toBe(true);
    expect(facesAttack(def, ...from(half - 2))).toBe(true);
    expect(facesAttack(def, ...from(-(half - 2)))).toBe(true);
    expect(facesAttack(def, ...from(half + 2))).toBe(false);
    expect(facesAttack(def, ...from(180))).toBe(false);
  });

  it('em cima dela vale como de frente', () => {
    expect(facesAttack(nagi(), 0, 0)).toBe(true);
  });

  it('segue para onde ela olha', () => {
    const east = nagi({ facingX: 1, facingZ: 0 });
    expect(facesAttack(east, 3, 0.5)).toBe(true);
    expect(facesAttack(east, 0, 3)).toBe(false);
  });
});

describe('esquiva perfeita', () => {
  it('só no começo do rolamento', () => {
    expect(isPerfectDodge(null)).toBe(false);
    expect(isPerfectDodge(0.2)).toBe(true);
    expect(isPerfectDodge(defenseConfig.perfectWindow)).toBe(true);
    expect(isPerfectDodge(defenseConfig.perfectWindow + 0.01)).toBe(false);
  });
});

describe('resolveDefense', () => {
  const front = from(0);
  const back = from(180);

  it('sem guarda, pega', () => {
    expect(resolveDefense(NO_DEFENSE, MELEE, false, ...front)).toBe('hit');
  });

  it('aparando de frente: aparado; de trás, pega', () => {
    const def = nagi({ parrying: true });
    expect(resolveDefense(def, MELEE, false, ...front)).toBe('parried');
    expect(resolveDefense(def, MELEE, false, ...back)).toBe('hit');
  });

  it('bloqueando de frente: bloqueado; de trás, pega', () => {
    const def = nagi({ blocking: true });
    expect(resolveDefense(def, MELEE, false, ...front)).toBe('blocked');
    expect(resolveDefense(def, MELEE, false, ...back)).toBe('hit');
  });

  it('o que só se bloqueia, na janela do aparo, sai bloqueado', () => {
    expect(resolveDefense(nagi({ parrying: true }), BLOCK_ONLY, false, ...front)).toBe('blocked');
    expect(resolveDefense(nagi({ blocking: true }), BLOCK_ONLY, false, ...front)).toBe('blocked');
  });

  it('o golpe baixo e o de área passam pela guarda', () => {
    expect(resolveDefense(nagi({ parrying: true }), UNGUARDABLE, false, ...front)).toBe('hit');
    expect(resolveDefense(nagi({ blocking: true }), UNGUARDABLE, false, ...front)).toBe('hit');
  });

  it('nos iframes: perfeita no começo do rolamento (qualquer golpe, de qualquer lado); depois, não pega', () => {
    expect(resolveDefense(nagi({ rollT: 0.2 }), UNGUARDABLE, true, ...back)).toBe('perfect-dodge');
    expect(resolveDefense(nagi({ rollT: 0.2 }), MELEE, true, ...front)).toBe('perfect-dodge');
    expect(resolveDefense(nagi({ rollT: 0.5 }), MELEE, true, ...front)).toBeNull();
    expect(resolveDefense(NO_DEFENSE, MELEE, true, ...front)).toBeNull();
  });

  it('rolando fora dos iframes, o golpe pega (a guarda não vale rolando)', () => {
    expect(resolveDefense(nagi({ rollT: 0.05 }), MELEE, false, ...front)).toBe('hit');
  });
});

describe('o que cada golpe aceita', () => {
  it('inimigos comuns: estocada, investida e golpe se aparam; varredura e cauda se pulam; a concha só se bloqueia', () => {
    expect(ENEMY_GUARD_RULES.thrust).toEqual(MELEE);
    expect(ENEMY_GUARD_RULES.lunge).toEqual(MELEE);
    expect(ENEMY_GUARD_RULES.strike).toEqual(MELEE);
    expect(ENEMY_GUARD_RULES.sweep).toEqual(UNGUARDABLE);
    expect(ENEMY_GUARD_RULES.tail).toEqual(UNGUARDABLE);
    expect(ENEMY_GUARD_RULES.ladle).toEqual(BLOCK_ONLY);
  });

  it('abade: varredura, estocada e contra-ataque se aparam; o resto é área', () => {
    for (const act of ['sweep', 'thrust', 'counter'] as const) expect(abbotGuardRules(act)).toEqual(MELEE);
    expect(Object.keys(ABBOT_GUARD_RULES).sort()).toEqual(['counter', 'sweep', 'thrust']);
    expect(abbotGuardRules('slam')).toEqual(UNGUARDABLE);
  });
});
