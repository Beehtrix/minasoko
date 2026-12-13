import { readFileSync } from 'node:fs';
import { healthConfig } from '../src/data/config';
import { GAME_ITEMS, registerItems } from '../src/data/items';
import { describe, expect, it } from 'vitest';
import {
  SAVE_VERSION,
  SaveStore,
  clearAllData,
  exportSave,
  giftsFromSave,
  giftsToSave,
  importSave,
  migrateSave,
  sanitizeSave,
  type GiftMemory,
  type SaveGame,
} from '../src/core/save-game';
import { KawausoMask } from '../src/player/kawauso-mask';
import { MAPS } from '../src/world/maps';
import { TempleMechanisms } from '../src/world/temple-mechanisms';

const known = (id: string): boolean => id in MAPS;
// O catálogo do jogo, como o main.ts registra antes de ler o save (o inventário é limpo por ele)
registerItems(GAME_ITEMS);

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

/** Um save com todos os campos, como o jogo grava hoje (v2). */
const FULL: SaveGame = {
  version: SAVE_VERSION,
  playTime: 5432,
  map: 'templo',
  x: -14.6,
  y: -1.2,
  z: 38.4,
  facing: 2.7,
  dish: 0.45,
  health: 9,
  maxHealth: 12,
  checkpoint: { map: 'templo', x: -12.1, y: -1.2, z: 30.6, facing: 3.1 },
  inventory: { slots: [{ id: 'kunai', count: 7 }, ...new Array(35).fill(null)], selected: 0, keys: ['temple-key', 'kawauso-mask'], mon: 148 },
  pickups: { 'minasoko/merenda': -1, 'minasoko/horta-1': 1_765_613_400_000, 'minasoko/corda#left': 1, 'minasoko/porão afundado/baú': -1 },
  savedAt: 1_765_612_800_000,
  pin: { map: 'minasoko', x: 262, z: -34 },
  objective: 'sapatos',
  quests: { met: ['sweep', 'hoe'], done: ['hoe'] },
  tide: { at: 412.7, clock: 3021.4 },
  waters: { 'templo/salao': -0.95, 'templo/patio': 0.6 },
  talk: ['tsubame:conheceu', 'ume:sinos'],
  gifts: { 'minasoko/3': 1_765_612_900_000, 'iwane/0': 1_765_613_000_000 },
  fills: { 'templo/balança': 0.25 },
  mask: { on: true, dropped: true },
};

/** O save v1 de verdade (como a fase 7 gravava no navegador): sem versão e sem os campos novos. */
const V1_TEXT = readFileSync(new URL('./fixtures/save-v1.json', import.meta.url), 'utf8');
const V1 = JSON.parse(V1_TEXT) as Record<string, unknown>;

describe('jogo salvo v2: ida e volta', () => {
  it('todos os campos voltam iguais, pelo navegador e pelo arquivo', () => {
    const store = new SaveStore(memoryStorage(), known);
    expect(store.write(FULL)).toBe(true);
    expect(store.load()).toEqual(FULL);
    const text = exportSave(store);
    expect(JSON.parse(text).version).toBe(SAVE_VERSION);
    expect(importSave(text, known)).toEqual(FULL);
  });

  it('cada campo sozinho também volta (nenhum depende de outro)', () => {
    const { version, map, x, y, z, facing, dish, savedAt, ...rest } = FULL;
    const base = { version, map, x, y, z, facing, dish, savedAt };
    for (const [key, value] of Object.entries(rest)) {
      const store = new SaveStore(memoryStorage(), known);
      store.write({ ...base, [key]: value });
      expect(store.load()?.[key as keyof SaveGame], key).toEqual(value);
    }
  });

  it('grava sempre com a versão de agora, mesmo se quem chama esquecer', () => {
    const storage = memoryStorage();
    const { version, ...noVersion } = SAVE;
    new SaveStore(storage, known).write(noVersion);
    expect(JSON.parse(storage.data.get('minasoko.save.v1')!).version).toBe(SAVE_VERSION);
  });

  it('presentes, balanças e máscara estragados somem sem levar o save junto', () => {
    const save = sanitizeSave(
      {
        ...SAVE,
        gifts: { 'minasoko/2': 1000, 'minasoko/x': 1000, semMapa: 1000, 'minasoko/4': -5, 'minasoko/5': Number.NaN, 'minasoko/6': '7' },
        fills: { 'templo/balança': 0.5, 'templo/outra': 0, 'templo/demais': 1e6, lixo: 0.3 },
        mask: { on: 'sim', dropped: true },
      },
      known,
    );
    expect(save?.map).toBe('minasoko');
    expect(save?.gifts).toEqual({ 'minasoko/2': 1000 });
    expect(save?.fills).toEqual({ 'templo/balança': 0.5 });
    expect(save?.mask).toEqual({ on: false, dropped: true });
    for (const bad of [{}, [], 'tudo', null]) {
      const other = sanitizeSave({ ...SAVE, gifts: bad, fills: bad, mask: bad }, known);
      expect(other).not.toHaveProperty('gifts');
      expect(other).not.toHaveProperty('fills');
      expect(other).not.toHaveProperty('mask');
    }
    expect(sanitizeSave({ ...SAVE, mask: { on: false, dropped: false } }, known)).not.toHaveProperty('mask');
  });

  it('o tempo jogado: negativo ou estragado some', () => {
    expect(sanitizeSave({ ...SAVE, playTime: 90 }, known)?.playTime).toBe(90);
    for (const bad of [-1, Number.NaN, '90', null]) expect(sanitizeSave({ ...SAVE, playTime: bad }, known)).not.toHaveProperty('playTime');
  });
});

describe('migração do save', () => {
  it('sem versão vale como v1 e chega à atual; v1 declarada também', () => {
    expect(migrateSave({ map: 'minasoko' })).toEqual({ map: 'minasoko', version: SAVE_VERSION });
    expect(migrateSave({ map: 'minasoko', version: 1 })?.version).toBe(SAVE_VERSION);
    expect(migrateSave({ map: 'minasoko', version: 'dois' })?.version).toBe(SAVE_VERSION);
    expect(migrateSave({ map: 'minasoko', version: SAVE_VERSION })).toEqual({ map: 'minasoko', version: SAVE_VERSION });
  });

  it('não mexe no objeto de quem chamou', () => {
    const raw = { map: 'minasoko' };
    migrateSave(raw);
    expect(raw).toEqual({ map: 'minasoko' });
  });

  it('save de uma versão mais nova passa como está (o sanitize aproveita o que entende)', () => {
    expect(migrateSave({ map: 'minasoko', version: SAVE_VERSION + 3 })?.version).toBe(SAVE_VERSION + 3);
    const save = sanitizeSave(migrateSave({ ...SAVE, version: SAVE_VERSION + 3, campoDoFuturo: 1 }), known);
    expect(save).toEqual(SAVE);
  });

  it('lixo não vira save', () => {
    for (const bad of [null, 'save', 42, [SAVE]]) expect(migrateSave(bad)).toBeNull();
  });

  it('o save v1 de verdade (fixture) carrega como v2, com tudo o que tinha', () => {
    expect(V1).not.toHaveProperty('version');
    const storage = memoryStorage();
    storage.data.set('minasoko.save.v1', V1_TEXT);
    const store = new SaveStore(storage, known);
    const save = store.load();
    expect(save).not.toBeNull();
    expect(save!.version).toBe(SAVE_VERSION);
    // Os campos da v1 voltam como estavam
    for (const key of ['map', 'x', 'y', 'z', 'facing', 'dish', 'health', 'maxHealth', 'savedAt', 'objective', 'quests', 'pin', 'checkpoint', 'pickups', 'tide', 'waters', 'talk'])
      expect(save![key as keyof SaveGame], key).toEqual(V1[key]);
    expect(save!.inventory).toEqual(V1.inventory);
    // Os campos novos ficam de fora: presentes liberados, balanças vazias, máscara fora do rosto
    for (const key of ['playTime', 'gifts', 'fills', 'mask']) expect(save, key).not.toHaveProperty(key);
    // Salvo de novo, já sai como v2 e continua carregando igual
    store.write(save!);
    expect(JSON.parse(storage.data.get('minasoko.save.v1')!).version).toBe(SAVE_VERSION);
    expect(store.load()).toEqual(save);
  });

  it('o save v1 em arquivo também importa', () => {
    expect(importSave(V1_TEXT, known)).toEqual(new SaveStore({ getItem: () => V1_TEXT, setItem: () => {} }, known).load());
  });
});

describe('exportar, importar e apagar dados', () => {
  it('sem save, exportar dá vazio', () => {
    expect(exportSave(new SaveStore(memoryStorage(), known))).toBe('');
    expect(exportSave(new SaveStore(null, known))).toBe('');
  });

  it('importar recusa o que não é save: texto solto, JSON de outra coisa, mapa que não existe, arquivo enorme', () => {
    for (const bad of ['', '{isto não é json', '42', '[]', '{"nome":"Nagi"}', JSON.stringify({ ...SAVE, map: 'atlantida' })]) expect(importSave(bad, known)).toBeNull();
    expect(importSave(JSON.stringify({ ...SAVE, talk: ['x'.repeat(10)], junk: 'a'.repeat(1_000_001) }), known)).toBeNull();
  });

  it('importar aceita o arquivo com BOM (salvo pelo Bloco de Notas) e limpa o inventário pelo catálogo', () => {
    const catalog = (id: string) => (id === 'stone' ? { id, name: 'Pedra', kind: 'material' as const, maxStack: 16, icon: '石', description: '' } : undefined);
    const slots = new Array(36).fill(null);
    slots[0] = { id: 'stone', count: 5 };
    slots[1] = { id: 'dragão', count: 1 };
    const save = importSave('﻿' + JSON.stringify({ ...SAVE, inventory: { slots, selected: 0, keys: [] } }), known, catalog);
    expect(save?.inventory?.slots[0]).toEqual({ id: 'stone', count: 5 });
    expect(save?.inventory?.slots[1]).toBeNull();
  });

  it('apagar dados leva o save, as conquistas e as dicas; as configurações ficam', () => {
    const storage = memoryStorage();
    for (const key of ['minasoko.save.v1', 'minasoko.achievements.v1', 'minasoko.tips.v1', 'minasoko.settings.v1']) storage.setItem(key, '{}');
    clearAllData(storage);
    expect([...storage.data.keys()]).toEqual(['minasoko.settings.v1']);
    expect(() => clearAllData(null)).not.toThrow();
    const blocked = memoryStorage();
    blocked.removeItem = () => {
      throw new Error('SecurityError');
    };
    expect(() => clearAllData(blocked)).not.toThrow();
  });
});

describe('presentes dos aldeões no save', () => {
  const WAIT = 240;
  const NOW = 1_765_612_800_000;

  it('vira "até quando" (relógio de verdade); quem já cumpriu a espera fica de fora', () => {
    const memory: GiftMemory = new Map([['iwane', { ago: new Map([[0, 100], [1, 239]]), leftAt: 10_000 }]]);
    // Saiu de Iwane há 30 s (relógio do jogo); está na vila do Minasoko agora
    const out = giftsToSave(memory, { map: 'minasoko', ago: new Map([[3, 40], [4, 500]]) }, WAIT, NOW, 40_000);
    expect(out).toEqual({ 'minasoko/3': NOW + 200_000, 'iwane/0': NOW + 110_000 });
  });

  it('a vila do mapa atual vale mais que a memória antiga dele', () => {
    const memory: GiftMemory = new Map([['minasoko', { ago: new Map([[3, 10]]), leftAt: 0 }]]);
    expect(giftsToSave(memory, { map: 'minasoko', ago: new Map() }, WAIT, NOW, 0)).toEqual({});
  });

  it('de volta do save: o tempo com o jogo fechado conta, e o relógio adiantado não passa da espera cheia', () => {
    const memory = giftsFromSave({ 'minasoko/3': NOW + 200_000, 'minasoko/7': NOW - 1, 'iwane/0': NOW + 999_999_999, 'templo/balança': NOW + 5 }, WAIT, NOW + 60_000, 777);
    expect([...memory.keys()].sort()).toEqual(['iwane', 'minasoko']);
    expect(memory.get('minasoko')).toEqual({ ago: new Map([[3, 100]]), leftAt: 777 });
    expect(memory.get('iwane')!.ago.get(0)).toBe(0);
    expect(giftsFromSave(undefined, WAIT, NOW, 0).size).toBe(0);
  });

  it('ida e volta: o que falta esperar continua o mesmo', () => {
    const saved = giftsToSave(new Map(), { map: 'minasoko', ago: new Map([[2, 90]]) }, WAIT, NOW, 0);
    const back = giftsFromSave(saved, WAIT, NOW, 0);
    expect(back.get('minasoko')!.ago.get(2)).toBeCloseTo(90, 6);
  });
});

describe('máscara e balança no save', () => {
  it('a máscara volta no rosto, e o primeiro kawauso não deixa outra', () => {
    const mask = new KawausoMask();
    mask.toggle();
    expect(mask.dropsFrom('kawauso', false)).toBe(true);
    const state = mask.snapshot();
    expect(state).toEqual({ on: true, dropped: true });
    const back = new KawausoMask();
    back.restore(state, true);
    expect(back.on).toBe(true);
    expect(back.dropsFrom('kawauso', false)).toBe(false);
    // Voltou sem som de pôr
    expect(back.fixedUpdate(1 / 60, { running: false, rolling: false, attacking: false, hurt: false, seenBy: Infinity })).toBeNull();
  });

  it('sem a máscara na mochila (salvou antes de pegar a que caiu), o primeiro kawauso volta a deixar uma', () => {
    const back = new KawausoMask();
    back.restore({ on: true, dropped: true }, false);
    expect(back.on).toBe(false);
    expect(back.dropsFrom('kawauso', false)).toBe(true);
    const fresh = new KawausoMask();
    fresh.restore(undefined, true);
    expect(fresh.snapshot()).toEqual({ on: false, dropped: false });
  });

  it('o despejado nas balanças vai e volta; o que estava na memória some ao continuar', () => {
    const mech = new TempleMechanisms();
    mech.restoreFills({ 'templo/balança': 0.25, 'templo/vazia': 0 });
    expect(mech.fillsSnapshot()).toEqual({ 'templo/balança': 0.25 });
    mech.restoreFills(undefined);
    expect(mech.fillsSnapshot()).toEqual({});
  });
});
