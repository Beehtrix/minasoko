import { describe, expect, it } from 'vitest';
import { IDLE_GESTURES } from '../src/player/nagi-clips';
import { IdleDirector, idleConfig, type IdleSnapshot } from '../src/player/nagi-idle';
import { chooseLook, lookConfig } from '../src/player/look-target';

const DT = 1 / 60;
const calm: IdleSnapshot = { still: true, bondBusy: false, breath: 0 };

/** Roda `seconds` segundos e devolve os gestos que saíram, com o instante de cada um. */
function run(d: IdleDirector, seconds: number, s: IdleSnapshot = calm): [number, string][] {
  const out: [number, string][] = [];
  for (let t = 0; t < seconds; t += DT) {
    const g = d.update(DT, s);
    if (g) out.push([t, g]);
  }
  return out;
}

describe('a Nagi parada à toa', () => {
  it('faz um gesto depois de 7 a 14 s parada, nunca o mesmo duas vezes seguidas', () => {
    const d = new IdleDirector();
    const got = run(d, 200);
    expect(got[0][0]).toBeGreaterThanOrEqual(idleConfig.wait - DT);
    for (let i = 1; i < got.length; i++) {
      const gap = got[i][0] - got[i - 1][0];
      expect(gap).toBeGreaterThanOrEqual(idleConfig.wait - DT);
      expect(gap).toBeLessThanOrEqual(idleConfig.wait + idleConfig.spread + DT);
      expect(got[i][1]).not.toBe(got[i - 1][1]);
    }
    // Com tempo, todos aparecem
    expect(new Set(got.map(([, g]) => g))).toEqual(new Set(IDLE_GESTURES));
  });

  it('andando, ou com uma cena com o Mogu no ar, a espera recomeça', () => {
    const d = new IdleDirector();
    run(d, 6);
    expect(run(d, 1, { ...calm, still: false })).toEqual([]);
    expect(run(d, 6.5)).toEqual([]); // recomeçou do zero
    expect(run(d, 30, { ...calm, bondBusy: true })).toEqual([]);
  });

  it('cansada de correr, ao parar põe as mãos nos joelhos uma vez, até recuperar o fôlego', () => {
    const d = new IdleDirector();
    const tired = { ...calm, breath: 0.9 };
    const first = run(d, 1, tired);
    expect(first).toHaveLength(1);
    expect(first[0][1]).toBe('handsOnKnees');
    expect(first[0][0]).toBeGreaterThanOrEqual(idleConfig.tiredAfter - DT);
    // Ainda cansada: não repete (vêm só os gestos comuns, no tempo deles)
    run(d, 1, { ...tired, still: false });
    expect(run(d, 3, tired)).toEqual([]);
    // Recuperou e cansou de novo: vale outra vez
    run(d, 0.1, { ...calm, breath: 0.1, still: false });
    expect(run(d, 1, tired).map(([, g]) => g)).toEqual(['handsOnKnees']);
  });
});

describe('para onde ela olha', () => {
  const feet = { x: 0, y: 0, z: 0 };
  const at = (x: number) => ({ x, y: 1.5, z: 0 });
  const none = { interact: null, threat: null, item: null, mogu: null, moguAttention: false };

  it('o alvo do botão primeiro, depois inimigo, item e o Mogu', () => {
    const all = { interact: at(1), threat: at(2), item: at(3), mogu: at(1.5), moguAttention: false };
    expect(chooseLook(feet, all)).toEqual({ at: at(1), attentive: true });
    expect(chooseLook(feet, { ...all, interact: null })?.at).toEqual(at(2));
    expect(chooseLook(feet, { ...all, interact: null, threat: null })?.at).toEqual(at(3));
    expect(chooseLook(feet, { ...none, mogu: at(1.5) })).toEqual({ at: at(1.5), attentive: false });
    expect(chooseLook(feet, none)).toBeNull();
  });

  it('cada um só de perto; o Mogu, de mais longe quando algo acabou de acontecer', () => {
    expect(chooseLook(feet, { ...none, threat: at(lookConfig.threat + 1) })).toBeNull();
    expect(chooseLook(feet, { ...none, item: at(lookConfig.item + 1) })).toBeNull();
    expect(chooseLook(feet, { ...none, mogu: at(10) })).toBeNull();
    expect(chooseLook(feet, { ...none, mogu: at(10), moguAttention: true })).toEqual({ at: at(10), attentive: true });
  });
});
