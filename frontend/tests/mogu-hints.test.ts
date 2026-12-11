import { describe, expect, it } from 'vitest';
import { HintScout, hintConfig, type HintInput } from '../src/companion/mogu-hints';

const STEP = 1 / 60;
const nagi = { x: 0, y: 0, z: 0, facing: 0 }; // olhando para +z
const item = (key: string, x: number, z: number) => ({ key, x, y: 0, z });

function run(scout: HintScout, s: HintInput, seconds: number) {
  const out = [];
  for (let t = 0; t < seconds; t += STEP) {
    const h = scout.update(STEP, s);
    if (h) out.push(h);
  }
  return out;
}

describe('dicas do Mogu', () => {
  it('aponta o item que ela não viu (atrás dela), uma vez só', () => {
    const scout = new HintScout();
    const s: HintInput = { nagi, items: [item('a', 0, -6)], lanterns: [] };
    const hints = run(scout, s, 40);
    expect(hints).toHaveLength(1);
    expect(hints[0]).toMatchObject({ kind: 'item', at: { x: 0, z: -6 } });
  });

  it('o que ela tem de frente e perto ela já viu: ele não aponta, nem depois', () => {
    const scout = new HintScout();
    const s: HintInput = { nagi, items: [item('a', 0.5, 3)], lanterns: [] };
    expect(run(scout, s, 5)).toHaveLength(0);
    // Ela se virou: o item ficou atrás, mas ela já tinha visto
    expect(run(scout, { ...s, nagi: { ...nagi, facing: Math.PI } }, 30)).toHaveLength(0);
  });

  it('longe demais, nada; entre dois itens, o mais perto; um intervalo entre as dicas', () => {
    const scout = new HintScout();
    expect(run(scout, { nagi, items: [item('far', 0, -(hintConfig.itemReach + 1))], lanterns: [] }, 5)).toHaveLength(0);
    const s: HintInput = { nagi, items: [item('b', 7, -2), item('c', -3, -3)], lanterns: [] };
    const hints = run(scout, s, hintConfig.itemWait + 4);
    expect(hints.map((h) => h.at.x)).toEqual([-3, 7]);
  });

  it('lanterna apagada perto: aponta uma vez; acesa ou longe, não', () => {
    const scout = new HintScout();
    const lit = { x: 3, y: 1.3, z: 3, lit: true };
    const dark = { x: -4, y: 1.3, z: 2, lit: false };
    const far = { x: 30, y: 1.3, z: 0, lit: false };
    const hints = run(scout, { nagi, items: [], lanterns: [lit, dark, far] }, 90);
    expect(hints).toHaveLength(1);
    expect(hints[0]).toMatchObject({ kind: 'lantern', at: { x: -4 } });
    scout.reset();
    expect(run(scout, { nagi, items: [], lanterns: [dark] }, 10)).toHaveLength(1);
  });
});
