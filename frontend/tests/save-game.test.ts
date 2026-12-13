import { healthConfig } from '../src/data/config';
import { describe, expect, it } from 'vitest';
import { SAVE_VERSION, SaveStore, sanitizeSave, type SaveGame } from '../src/core/save-game';
import { MAPS } from '../src/world/maps';

const known = (id: string): boolean => id in MAPS;

const SAVE: SaveGame = { version: SAVE_VERSION, map: 'minasoko', x: 12.5, y: 3.2, z: -40, facing: 1.2, dish: 0.6, savedAt: 1_765_000_000_000 };

/** Um localStorage de mentira. */
function memoryStorage(): Storage & { data: Map<string, string> } {
  const data = new Map<string, string>();
  return {
    data,
    get length() {
      return data.size;
    },
    clear: () => data.clear(),
    key: (i: number) => [...data.keys()][i] ?? null,
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
    removeItem: (k: string) => void data.delete(k),
  };
}

describe('jogo salvo', () => {
  it('grava e lê de volta o mesmo jogo', () => {
    const store = new SaveStore(memoryStorage(), known);
    expect(store.load()).toBeNull();
    expect(store.exists).toBe(false);
    store.write(SAVE);
    expect(store.exists).toBe(true);
    expect(store.load()).toEqual(SAVE);
  });

  it('avisa quando o navegador não deixa gravar', () => {
    expect(new SaveStore(memoryStorage(), known).write(SAVE)).toBe(true);
    expect(new SaveStore(null, known).write(SAVE)).toBe(false);
    const full = memoryStorage();
    full.setItem = () => {
      throw new Error('QuotaExceededError');
    };
    expect(new SaveStore(full, known).write(SAVE)).toBe(false);
  });

  it('um mapa com nome de propriedade de objeto não passa por mapa conhecido', () => {
    const store = new SaveStore(memoryStorage(), (id) => Object.hasOwn(MAPS, id));
    store.write({ ...SAVE, map: 'constructor' });
    expect(store.load()).toBeNull();
  });

  it('novo jogo apaga o salvo', () => {
    const store = new SaveStore(memoryStorage(), known);
    store.write(SAVE);
    store.clear();
    expect(store.load()).toBeNull();
  });

  it('todos os mapas do jogo podem ser salvos', () => {
    for (const id of Object.keys(MAPS)) expect(sanitizeSave({ ...SAVE, map: id }, known)?.map).toBe(id);
  });

  it('recusa o que não dá para usar: mapa que não existe, posição faltando ou absurda, lixo', () => {
    expect(sanitizeSave({ ...SAVE, map: 'atlantida' }, known)).toBeNull();
    expect(sanitizeSave({ ...SAVE, x: undefined }, known)).toBeNull();
    expect(sanitizeSave({ ...SAVE, y: Number.NaN }, known)).toBeNull();
    expect(sanitizeSave({ ...SAVE, z: 1e9 }, known)).toBeNull();
    expect(sanitizeSave('minasoko', known)).toBeNull();
    expect(sanitizeSave(null, known)).toBeNull();
  });

  it('o que é opcional volta ao padrão, e o prato fica entre vazio e cheio', () => {
    const { facing, dish, savedAt, ...bare } = SAVE;
    expect(sanitizeSave(bare, known)).toEqual({ ...bare, facing: 0, dish: 1, savedAt: 0 });
    expect(sanitizeSave({ ...SAVE, dish: 3 }, known)?.dish).toBe(1);
    expect(sanitizeSave({ ...SAVE, dish: -1 }, known)?.dish).toBe(0);
  });

  it('guarda o marcador do mapa; um marcador estragado some sem levar o save junto', () => {
    const pin = { map: 'iwane', x: -20, z: 64 };
    const store = new SaveStore(memoryStorage(), known);
    store.write({ ...SAVE, pin });
    expect(store.load()?.pin).toEqual(pin);
    expect(sanitizeSave(SAVE, known)).not.toHaveProperty('pin'); // save antigo, sem marcador
    for (const bad of [{ ...pin, map: 'atlantida' }, { ...pin, x: Number.NaN }, { ...pin, z: 1e9 }, 'aqui', null]) {
      const save = sanitizeSave({ ...SAVE, pin: bad }, known);
      expect(save?.map).toBe('minasoko');
      expect(save).not.toHaveProperty('pin');
    }
  });

  it('guarda em que objetivo da história se está', () => {
    const store = new SaveStore(memoryStorage(), known);
    store.write({ ...SAVE, objective: 'santuario' });
    expect(store.load()?.objective).toBe('santuario');
    expect(sanitizeSave({ ...SAVE, objective: 42 }, known)).not.toHaveProperty('objective');
  });

  it('guarda a vida da Nagi; save antigo, zerado ou estragado volta com a vida cheia', () => {
    const store = new SaveStore(memoryStorage(), known);
    store.write({ ...SAVE, health: 7 });
    expect(store.load()?.health).toBe(7);
    expect(sanitizeSave(SAVE, known)).not.toHaveProperty('health');
    for (const bad of [0, -4, Number.NaN, '7', null]) expect(sanitizeSave({ ...SAVE, health: bad }, known)).not.toHaveProperty('health');
    expect(sanitizeSave({ ...SAVE, health: 6.6 }, known)?.health).toBe(7);
    expect(sanitizeSave({ ...SAVE, health: 1e6 }, known)?.health).toBe(100);
  });

  it('guarda a lanterna aonde ela volta; uma estragada some sem levar o save junto', () => {
    const checkpoint = { map: 'iwane', x: 4, y: 1.2, z: -8, facing: 0.3 };
    const store = new SaveStore(memoryStorage(), known);
    store.write({ ...SAVE, checkpoint });
    expect(store.load()?.checkpoint).toEqual(checkpoint);
    expect(sanitizeSave(SAVE, known)).not.toHaveProperty('checkpoint');
    const save = sanitizeSave({ ...SAVE, checkpoint: { ...checkpoint, map: 'atlantida' } }, known);
    expect(save?.map).toBe('minasoko');
    expect(save).not.toHaveProperty('checkpoint');
  });

  it('guarda o inventário; save antigo começa sem nada, e item desconhecido some', () => {
    const catalog = (id: string) => (id === 'stone' ? { id, name: 'Pedra', kind: 'material' as const, maxStack: 16, icon: '石', description: '' } : undefined);
    const slots = new Array(36).fill(null);
    slots[0] = { id: 'stone', count: 5 };
    slots[1] = { id: 'dragão', count: 1 };
    const save = sanitizeSave({ ...SAVE, inventory: { slots, selected: 0, keys: [] } }, known, catalog);
    expect(save?.inventory?.slots[0]).toEqual({ id: 'stone', count: 5 });
    expect(save?.inventory?.slots[1]).toBeNull();
    expect(sanitizeSave(SAVE, known)).not.toHaveProperty('inventory');
    expect(sanitizeSave({ ...SAVE, inventory: 'mochila' }, known)).not.toHaveProperty('inventory');
  });

  it('guarda o máximo de vida dos selos de tinta, entre o do começo e o teto', () => {
    expect(sanitizeSave({ ...SAVE, maxHealth: 14 }, known)?.maxHealth).toBe(14);
    expect(sanitizeSave({ ...SAVE, maxHealth: 999 }, known)?.maxHealth).toBe(healthConfig.maxCap);
    expect(sanitizeSave({ ...SAVE, maxHealth: 4 }, known)).not.toHaveProperty('maxHealth');
    expect(sanitizeSave(SAVE, known)).not.toHaveProperty('maxHealth');
  });

  it('dado estragado no navegador não derruba o jogo', () => {
    const storage = memoryStorage();
    storage.data.set('minasoko.save.v1', '{isto não é json');
    expect(new SaveStore(storage, known).load()).toBeNull();
  });

  it('sem armazenamento (navegação privada) segue sem salvar', () => {
    const store = new SaveStore(null, known);
    store.write(SAVE);
    expect(store.load()).toBeNull();
    const full = memoryStorage();
    full.setItem = () => {
      throw new Error('QuotaExceededError');
    };
    expect(() => new SaveStore(full, known).write(SAVE)).not.toThrow();
  });
});
