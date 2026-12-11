import { describe, expect, it } from 'vitest';
import { TIPS, Tips, tipConfig, type TipContext, type TipId } from '../src/ui/tips';
import { BIND_ACTIONS } from '../src/data/bindings';

/** Um localStorage de mentira. */
function storage(): { getItem: (k: string) => string | null; setItem: (k: string, v: string) => void; data: Map<string, string> } {
  const data = new Map<string, string>();
  return { data, getItem: (k) => data.get(k) ?? null, setItem: (k, v) => void data.set(k, v) };
}

const quiet: TipContext = { walked: 0, played: 0, villagerNear: false, moguFar: false, lanternAhead: false, darkLanternNear: false, canMount: false };

/** Roda `seconds` com o contexto `c` e devolve as dicas que entraram, na ordem. */
function run(tips: Tips, seconds: number, c: Partial<TipContext> = {}): TipId[] {
  const shown: TipId[] = [];
  for (let t = 0; t < seconds; t += 0.1) {
    const id = tips.update(0.1, { ...quiet, ...c });
    if (id) shown.push(id);
  }
  return shown;
}

describe('dicas dos primeiros minutos', () => {
  it('cada dica usa teclas que existem nos comandos', () => {
    for (const tip of Object.values(TIPS)) for (const key of tip.keys) expect(BIND_ACTIONS).toContain(key);
  });

  it('uma por vez, com respiro entre elas, e cada uma uma vez só', () => {
    const tips = new Tips(storage());
    // Começo: andar; depois de andar um pouco, correr
    expect(run(tips, 2, { played: 2 })).toEqual(['move']);
    expect(tips.showing).toBe('move');
    expect(run(tips, tipConfig.show + tipConfig.gap + 1, { played: 12, walked: 20 })).toEqual(['run']);
    // Nada se repete
    expect(run(tips, 30, { played: 20, walked: 20 })).toEqual([]);
  });

  it('o que está à volta passa na frente: subir no Mogu antes de cumprimentar, cumprimentar antes do mapa', () => {
    const tips = new Tips(storage());
    expect(run(tips, 1, { canMount: true, villagerNear: true, played: 100 })).toEqual(['mount']);
  });

  it('quem já fez o que a dica ensina não a vê; e o que já apareceu fica lembrado no navegador', () => {
    const store = storage();
    const tips = new Tips(store);
    tips.done('move');
    expect(run(tips, 1, { played: 5 })).toEqual([]);
    run(tips, 1, { villagerNear: true });
    const again = new Tips(store);
    expect(again.has('move')).toBe(true);
    expect(again.has('greet')).toBe(true);
    expect(run(again, 1, { villagerNear: true })).toEqual([]);
  });

  it('dado estragado no navegador não derruba as dicas', () => {
    const store = storage();
    store.data.set('minasoko.tips.v1', '{nada disso');
    expect(run(new Tips(store), 1, { played: 5 })).toEqual(['move']);
  });
});
