import { describe, expect, it } from 'vitest';
import type { ItemDef } from '../src/data/items';
import { HOTBAR_SLOTS, Inventory, TOTAL_SLOTS, sanitizeInventory } from '../src/inventory/inventory';
import { registerUse, useSelected, type PendingUse } from '../src/inventory/item-use';
import { Health } from '../src/player/health';

const DEFS: Record<string, ItemDef> = {
  stone: { id: 'stone', name: 'Pedra', kind: 'material', maxStack: 16, icon: '石', description: '' },
  rice: { id: 'rice', name: 'Bolinho', kind: 'consumable', maxStack: 8, icon: '飯', description: '' },
  charm: { id: 'charm', name: 'Amuleto', kind: 'tool', maxStack: 1, icon: '守', description: '' },
  key: { id: 'key', name: 'Chave', kind: 'key', maxStack: 1, icon: '鍵', description: '' },
};
const catalog = (id: string): ItemDef | undefined => DEFS[id];
const inv = (): Inventory => new Inventory(catalog);
const counts = (i: Inventory): (string | null)[] => i.slots.map((s) => (s ? `${s.id}:${s.count}` : null));

describe('inventário: guardar e gastar', () => {
  it('começa vazio, com o primeiro espaço da barra escolhido', () => {
    const i = inv();
    expect(i.slots).toHaveLength(TOTAL_SLOTS);
    expect(i.empty).toBe(true);
    expect(i.selected).toBe(0);
  });

  it('enche a barra primeiro, depois a mochila, em pilhas do tamanho máximo', () => {
    const i = inv();
    expect(i.add('stone', 40)).toBe(0);
    expect(counts(i).slice(0, 4)).toEqual(['stone:16', 'stone:16', 'stone:8', null]);
    expect(i.count('stone')).toBe(40);
  });

  it('completa as pilhas que já existem antes de ocupar espaço vazio', () => {
    const i = inv();
    i.add('stone', 10);
    i.add('rice', 1);
    i.add('stone', 10);
    expect(counts(i).slice(0, 3)).toEqual(['stone:16', 'rice:1', 'stone:4']);
  });

  it('sem espaço, devolve o que sobrou', () => {
    const i = inv();
    expect(i.add('charm', TOTAL_SLOTS + 3)).toBe(3);
    expect(i.add('stone', 5)).toBe(5);
  });

  it('item que não existe não entra', () => {
    const i = inv();
    expect(i.add('dragão', 2)).toBe(2);
    expect(i.empty).toBe(true);
  });

  it('item-chave vai para a aba à parte, um de cada, sem ocupar espaço', () => {
    const i = inv();
    expect(i.add('key')).toBe(0);
    expect(i.add('key')).toBe(1);
    expect(i.keyItems).toEqual(['key']);
    expect(i.slots.every((s) => !s)).toBe(true);
    expect(i.has('key')).toBe(true);
    expect(i.remove('key')).toBe(1);
    expect(i.has('key')).toBe(false);
  });

  it('tirar começa pela mochila, para a barra durar', () => {
    const i = inv();
    i.add('charm', HOTBAR_SLOTS); // barra cheia
    i.add('stone', 20); // mochila: 16 + 4
    i.slots[0] = { id: 'stone', count: 3 };
    expect(i.remove('stone', 6)).toBe(6);
    expect(i.slots[0]).toEqual({ id: 'stone', count: 3 });
    expect(i.count('stone')).toBe(17);
    expect(i.remove('stone', 99)).toBe(17);
  });

  it('a barra escolhe de 1 a 9 e a roda dá a volta nas pontas', () => {
    const i = inv();
    i.select(4);
    expect(i.selected).toBe(4);
    i.select(12);
    expect(i.selected).toBe(4);
    i.select(8);
    i.cycle(1);
    expect(i.selected).toBe(0);
    i.cycle(-3);
    expect(i.selected).toBe(8);
  });

  it('gasta do espaço escolhido e o esvazia no último', () => {
    const i = inv();
    i.add('rice', 2);
    expect(i.consumeSelected()).toBe(true);
    expect(i.consumeSelected()).toBe(true);
    expect(i.consumeSelected()).toBe(false);
    expect(i.selectedStack).toBeNull();
  });

  it('avisa quando muda', () => {
    const i = inv();
    let n = 0;
    i.onChange(() => n++);
    i.add('stone', 2);
    i.add('dragão', 1);
    i.select(3);
    expect(n).toBe(2);
  });
});

describe('inventário: a tela (mão, clique, Shift+clique, números)', () => {
  it('clique pega a pilha inteira e solta no vazio', () => {
    const i = inv();
    i.add('stone', 10);
    i.click(0);
    expect(i.cursor).toEqual({ id: 'stone', count: 10 });
    expect(i.slots[0]).toBeNull();
    i.click(20);
    expect(i.slots[20]).toEqual({ id: 'stone', count: 10 });
    expect(i.cursor).toBeNull();
  });

  it('no mesmo item junta até o máximo, e o resto fica na mão', () => {
    const i = inv();
    i.slots[0] = { id: 'stone', count: 12 };
    i.slots[1] = { id: 'stone', count: 10 };
    i.click(0);
    i.click(1);
    expect(i.slots[1]).toEqual({ id: 'stone', count: 16 });
    expect(i.cursor).toEqual({ id: 'stone', count: 6 });
  });

  it('em outro item troca o da mão pelo do espaço', () => {
    const i = inv();
    i.slots[0] = { id: 'stone', count: 3 };
    i.slots[1] = { id: 'rice', count: 2 };
    i.click(0);
    i.click(1);
    expect(i.slots[1]).toEqual({ id: 'stone', count: 3 });
    expect(i.cursor).toEqual({ id: 'rice', count: 2 });
  });

  it('clique direito pega metade (para cima) e solta um por vez', () => {
    const i = inv();
    i.slots[0] = { id: 'stone', count: 7 };
    i.rightClick(0);
    expect(i.cursor).toEqual({ id: 'stone', count: 4 });
    expect(i.slots[0]).toEqual({ id: 'stone', count: 3 });
    i.rightClick(5);
    i.rightClick(0);
    expect(i.slots[5]).toEqual({ id: 'stone', count: 1 });
    expect(i.slots[0]).toEqual({ id: 'stone', count: 4 });
    expect(i.cursor).toEqual({ id: 'stone', count: 2 });
  });

  it('Shift+clique leva da barra para a mochila e de volta, juntando primeiro', () => {
    const i = inv();
    i.slots[0] = { id: 'stone', count: 10 };
    i.slots[15] = { id: 'stone', count: 12 };
    i.quickMove(0);
    expect(i.slots[15]).toEqual({ id: 'stone', count: 16 });
    expect(i.slots[9]).toEqual({ id: 'stone', count: 6 });
    expect(i.slots[0]).toBeNull();
    i.quickMove(9);
    expect(i.slots[0]).toEqual({ id: 'stone', count: 6 });
  });

  it('Shift+clique sem lugar não mexe em nada', () => {
    const i = inv();
    for (let s = 0; s < HOTBAR_SLOTS; s++) i.slots[s] = { id: 'charm', count: 1 };
    i.slots[20] = { id: 'rice', count: 2 };
    i.quickMove(20);
    expect(i.slots[20]).toEqual({ id: 'rice', count: 2 });
  });

  it('tecla de número troca o espaço com aquele da barra', () => {
    const i = inv();
    i.slots[2] = { id: 'rice', count: 1 };
    i.slots[30] = { id: 'stone', count: 5 };
    i.swapWithHotbar(30, 2);
    expect(i.slots[2]).toEqual({ id: 'stone', count: 5 });
    expect(i.slots[30]).toEqual({ id: 'rice', count: 1 });
  });

  it('fechando a tela, a pilha na mão volta para o espaço de onde saiu', () => {
    const i = inv();
    i.slots[30] = { id: 'stone', count: 5 };
    i.click(30);
    expect(i.slots[30]).toBeNull();
    i.returnCursor();
    expect(i.slots[30]).toEqual({ id: 'stone', count: 5 });
    // Nada na barra: ela não foi parar no primeiro espaço livre
    expect(i.slots[0]).toBeNull();
  });

  it('o espaço de onde a pilha da mão saiu está ocupado por outra coisa: ela vai para onde couber', () => {
    const i = inv();
    i.slots[30] = { id: 'stone', count: 5 };
    i.slots[31] = { id: 'rice', count: 1 };
    i.click(30);
    i.click(31); // troca: o arroz (que era do 31) na mão, as pedras no 31
    i.returnCursor();
    expect(i.cursor).toBeNull();
    expect(i.slots[31]).toEqual({ id: 'stone', count: 5 });
    expect(i.count('rice')).toBe(1);
    expect(i.count('stone')).toBe(5);
  });

  it('fechando a tela, o que estava na mão volta para o inventário', () => {
    const i = inv();
    i.add('stone', 16);
    i.rightClick(0);
    i.returnCursor();
    expect(i.cursor).toBeNull();
    expect(i.count('stone')).toBe(16);
  });
});

describe('inventário no save', () => {
  it('vai e volta igual', () => {
    const i = inv();
    i.add('stone', 20);
    i.add('key');
    i.select(3);
    const back = inv();
    back.load(sanitizeInventory(JSON.parse(JSON.stringify(i.serialize())), catalog));
    expect(back.serialize()).toEqual(i.serialize());
  });

  it('item que não existe some, pilha grande demais fica no máximo, lixo vira vazio', () => {
    const data = sanitizeInventory(
      {
        slots: [{ id: 'stone', count: 99 }, { id: 'dragão', count: 1 }, 'x', { id: 'rice', count: -2 }, { id: 'rice', count: 2.7 }, { id: 'key', count: 1 }],
        selected: 42,
        keys: ['key', 'key', 'stone', 7],
      },
      catalog,
    )!;
    expect(data.slots.slice(0, 6)).toEqual([{ id: 'stone', count: 16 }, null, null, null, { id: 'rice', count: 2 }, null]);
    expect(data.slots).toHaveLength(TOTAL_SLOTS);
    expect(data.selected).toBe(0);
    expect(data.keys).toEqual(['key']);
    expect(sanitizeInventory('mochila', catalog)).toBeNull();
    expect(sanitizeInventory({ slots: 3 }, catalog)).toBeNull();
  });
});

describe('usar itens', () => {
  registerUse('rice', { gesture: 'eat', can: ({ health }) => health.current < health.max, apply: ({ health }) => health.heal(2) });

  it('consumível usado cura e gasta um; com a vida cheia, não gasta', () => {
    const inventory = inv();
    const health = new Health(10, 5);
    inventory.add('rice', 2);
    expect(useSelected({ health, inventory })).toBe('used');
    expect(health.current).toBe(7);
    expect(inventory.count('rice')).toBe(1);
    health.fill();
    expect(useSelected({ health, inventory })).toBe('refused');
    expect(inventory.count('rice')).toBe(1);
  });

  it('o efeito espera o gesto: recusa na hora, cura e gasto só na deixa', () => {
    const inventory = inv();
    const health = new Health(10, 5);
    inventory.add('rice', 2);
    const waiting: PendingUse[] = [];
    expect(useSelected({ health, inventory }, (u) => waiting.push(u))).toBe('used');
    expect(waiting.map((u) => [u.item, u.gesture])).toEqual([['rice', 'eat']]);
    expect(health.current).toBe(5);
    expect(inventory.count('rice')).toBe(2);
    expect(waiting[0].run()).toBe(true);
    expect(health.current).toBe(7);
    expect(inventory.count('rice')).toBe(1);
    // A vida encheu enquanto ela levava à boca: não come, não gasta
    expect(useSelected({ health, inventory }, (u) => waiting.push(u))).toBe('used');
    health.fill();
    expect(waiting[1].run()).toBe(false);
    expect(inventory.count('rice')).toBe(1);
    // Largou o último no meio do gesto: nada acontece
    health.restore(4);
    useSelected({ health, inventory }, (u) => waiting.push(u));
    inventory.remove('rice', 1);
    expect(waiting[2].run()).toBe(false);
    expect(health.current).toBe(4);
    // Com a vida cheia, recusa já no botão
    inventory.add('rice', 1);
    health.fill();
    expect(useSelected({ health, inventory }, (u) => waiting.push(u))).toBe('refused');
    expect(waiting).toHaveLength(3);
  });

  it('sem nada na mão, ou item sem uso, nada acontece', () => {
    const inventory = inv();
    const health = new Health(10);
    expect(useSelected({ health, inventory })).toBe('empty');
    inventory.add('stone', 1);
    expect(useSelected({ health, inventory })).toBe('inert');
    expect(inventory.count('stone')).toBe(1);
  });
});

describe('tela do inventário: a grade', () => {
  it('na tela a mochila vem em cima (3 fileiras) e a barra embaixo', async () => {
    const { slotAt, cellOf } = await import('../src/ui/screens/inventory-screen');
    expect(slotAt(0)).toBe(HOTBAR_SLOTS); // canto de cima à esquerda: o primeiro da mochila
    expect(slotAt(26)).toBe(TOTAL_SLOTS - 1);
    expect(slotAt(27)).toBe(0); // fileira de baixo: a barra
    expect(slotAt(35)).toBe(8);
    for (let cell = 0; cell < TOTAL_SLOTS; cell++) expect(cellOf(slotAt(cell))).toBe(cell);
  });

  it('as setas andam na grade de 9 × 4 e dão a volta nas bordas', async () => {
    const { moveCell } = await import('../src/ui/screens/inventory-screen');
    expect(moveCell(0, 'left')).toBe(8);
    expect(moveCell(8, 'right')).toBe(0);
    expect(moveCell(0, 'up')).toBe(27);
    expect(moveCell(27, 'down')).toBe(0);
    expect(moveCell(10, 'down')).toBe(19);
  });
});

describe('itens do jogo', () => {
  it('onigiri e pepino estão no catálogo, com pilhas de 16 e 8', async () => {
    const { GAME_ITEMS } = await import('../src/data/items');
    const byId = Object.fromEntries(GAME_ITEMS.map((d) => [d.id, d]));
    expect(byId.onigiri).toMatchObject({ kind: 'consumable', maxStack: 16 });
    expect(byId.cucumber).toMatchObject({ kind: 'consumable', maxStack: 8 });
  });

  it('onigiri cura 1 pincelada e gasta um; com a vida cheia não se gasta', async () => {
    const { GAME_ITEMS, registerItems, itemDef } = await import('../src/data/items');
    const { registerGameUses } = await import('../src/inventory/item-use');
    registerItems(GAME_ITEMS);
    registerGameUses();
    const inventory = new Inventory(itemDef);
    inventory.add('onigiri', 2);
    const health = new Health(10, 6);
    expect(useSelected({ health, inventory })).toBe('used');
    expect(health.current).toBe(8);
    expect(inventory.count('onigiri')).toBe(1);
    health.fill();
    expect(useSelected({ health, inventory })).toBe('refused');
    expect(inventory.count('onigiri')).toBe(1);
  });

  it('pepino só serve com o Mogu perto: enche parte do prato e ele comemora', async () => {
    const { GAME_ITEMS, registerItems, itemDef } = await import('../src/data/items');
    const { itemUseConfig, registerGameUses } = await import('../src/inventory/item-use');
    registerItems(GAME_ITEMS);
    registerGameUses();
    const inventory = new Inventory(itemDef);
    inventory.add('cucumber', 3);
    const health = new Health(10);
    expect(useSelected({ health, inventory, mogu: null })).toBe('refused');
    expect(inventory.count('cucumber')).toBe(3);
    let cheers = 0;
    const mogu = { dish: 0.2, cheer: () => cheers++ };
    expect(useSelected({ health, inventory, mogu })).toBe('used');
    expect(mogu.dish).toBeCloseTo(0.2 + itemUseConfig.cucumberDish);
    useSelected({ health, inventory, mogu });
    useSelected({ health, inventory, mogu });
    expect(mogu.dish).toBe(1); // nunca passa de cheio
    expect(cheers).toBe(3);
    expect(inventory.count('cucumber')).toBe(0);
  });
});

describe('itens novos', () => {
  const setup = async () => {
    const { GAME_ITEMS, registerItems, itemDef } = await import('../src/data/items');
    const items = await import('../src/inventory/item-use');
    registerItems(GAME_ITEMS);
    items.registerGameUses();
    return { GAME_ITEMS, itemDef, ...items };
  };

  it('os 23 da lista estão no catálogo, com ids únicos; item-chave tem pilha 1', async () => {
    const { GAME_ITEMS } = await setup();
    expect(GAME_ITEMS).toHaveLength(23);
    expect(new Set(GAME_ITEMS.map((d) => d.id)).size).toBe(23);
    for (const d of GAME_ITEMS) {
      expect(d.icon.length, d.id).toBe(1);
      expect(d.description.length, d.id).toBeGreaterThan(10);
      if (d.kind === 'key') expect(d.maxStack).toBe(1);
    }
  });

  it('peixe assado cura 2 pinceladas; água da fonte termal, a vida toda', async () => {
    const { itemDef, useSelected } = await setup();
    const inventory = new Inventory(itemDef);
    inventory.add('grilled-fish', 1);
    const health = new Health(10, 3);
    expect(useSelected({ health, inventory })).toBe('used');
    expect(health.current).toBe(7);
    expect(inventory.has('grilled-fish')).toBe(false);
    inventory.add('hot-spring-water', 1);
    expect(useSelected({ health, inventory })).toBe('used');
    expect(health.current).toBe(10);
  });

  it('chá de ervas cura aos poucos, um por vez; morrer acaba com ele', async () => {
    const { itemDef, itemUseConfig, useSelected } = await setup();
    const inventory = new Inventory(itemDef);
    inventory.add('herb-tea', 2);
    const health = new Health(10, 4);
    expect(useSelected({ health, inventory })).toBe('used');
    expect(health.current).toBe(4); // nada na hora
    expect(useSelected({ health, inventory })).toBe('refused'); // um chá por vez
    for (let t = 0; t < itemUseConfig.teaSeconds + 0.1; t += 0.1) health.update(0.1);
    expect(health.current).toBe(4 + itemUseConfig.teaHeal);
    expect(health.soothing).toBe(false);
    expect(useSelected({ health, inventory })).toBe('used');
    health.update(itemUseConfig.teaSeconds / itemUseConfig.teaHeal + 0.01);
    expect(health.current).toBe(9);
    health.kill('debug');
    health.update(5);
    expect(health.current).toBe(0);
    expect(health.soothing).toBe(false);
  });

  it('a cabaça enche o prato do Mogu e fica vazia, no mesmo espaço; cheio, ela guarda a água', async () => {
    const { itemDef, useSelected } = await setup();
    const inventory = new Inventory(itemDef);
    inventory.add('gourd', 1);
    const health = new Health(10);
    expect(useSelected({ health, inventory, mogu: null })).toBe('refused');
    const mogu = { dish: 1, cheer: () => {} };
    expect(useSelected({ health, inventory, mogu })).toBe('refused');
    mogu.dish = 0.1;
    expect(useSelected({ health, inventory, mogu })).toBe('used');
    expect(mogu.dish).toBe(1);
    expect(inventory.slots[0]).toEqual({ id: 'gourd-empty', count: 1 });
    expect(useSelected({ health, inventory, mogu })).toBe('inert'); // vazia: enche na água
    expect(inventory.replace('gourd-empty', 'gourd')).toBe(true);
    expect(inventory.slots[0]).toEqual({ id: 'gourd', count: 1 });
  });

  it('a lanterna de papel acende e apaga; na água funda ou montada não acende', async () => {
    const { itemDef, useSelected } = await setup();
    const inventory = new Inventory(itemDef);
    inventory.add('paper-lantern', 1);
    const health = new Health(10);
    const lantern = { lit: false, canLight: true };
    expect(useSelected({ health, inventory, lantern })).toBe('used');
    expect(lantern.lit).toBe(true);
    expect(inventory.has('paper-lantern')).toBe(true); // ferramenta: não se gasta
    useSelected({ health, inventory, lantern });
    expect(lantern.lit).toBe(false);
    lantern.canLight = false;
    expect(useSelected({ health, inventory, lantern })).toBe('refused');
  });

  it('selo de tinta e moedas valem na hora e não entram na mochila', async () => {
    const { itemDef, takeInstant } = await setup();
    const inventory = new Inventory(itemDef);
    const health = new Health(10, 7);
    expect(inventory.add('ink-seal', 1)).toBe(1);
    expect(takeInstant({ health, inventory }, 'ink-seal', 1)).toBe(0);
    expect(health.max).toBe(12);
    expect(health.current).toBe(9); // a pincelada nova vem cheia
    expect(takeInstant({ health, inventory }, 'mon', 3)).toBe(0);
    expect(inventory.mon).toBe(3);
    expect(inventory.empty).toBe(true);
    expect(takeInstant({ health, inventory }, 'onigiri', 1)).toBeNull();
    const back = new Inventory(itemDef);
    back.load(sanitizeInventory(JSON.parse(JSON.stringify(inventory.serialize())), itemDef));
    expect(back.mon).toBe(3);
  });

  it('os que dependem de fases futuras ficam sem uso e marcados', async () => {
    const { GAME_ITEMS, hasUse } = await setup();
    for (const d of GAME_ITEMS.filter((x) => x.pending)) expect(hasUse(d.id), d.id).toBe(false);
    for (const id of ['grilled-fish', 'herb-tea', 'hot-spring-water', 'gourd', 'paper-lantern']) expect(hasUse(id), id).toBe(true);
  });
});

describe('largar da mochila', () => {
  it('larga um, ou a pilha toda; sem chão, nada sai', () => {
    const i = inv();
    i.add('stone', 5);
    const ground: { id: string; count: number }[] = [];
    const sink = (s: { id: string; count: number }) => (ground.push(s), true);
    expect(i.dropFromSlot(0, false, sink)).toEqual({ id: 'stone', count: 1 });
    expect(i.count('stone')).toBe(4);
    expect(i.dropFromSlot(0, true, sink)).toEqual({ id: 'stone', count: 4 });
    expect(i.slots[0]).toBeNull();
    expect(ground).toEqual([{ id: 'stone', count: 1 }, { id: 'stone', count: 4 }]);
    i.add('rice', 2);
    expect(i.dropFromSlot(0, true, () => false)).toBeNull();
    expect(i.count('rice')).toBe(2);
    expect(i.dropFromSlot(5, false, sink)).toBeNull(); // espaço vazio
  });

  it('na tela, larga o que está na mão', () => {
    const i = inv();
    i.add('stone', 6);
    i.click(0);
    expect(i.dropCursor(false, () => true)).toEqual({ id: 'stone', count: 1 });
    expect(i.cursor).toEqual({ id: 'stone', count: 5 });
    expect(i.dropCursor(true, () => true)).toEqual({ id: 'stone', count: 5 });
    expect(i.cursor).toBeNull();
    expect(i.count('stone')).toBe(0);
  });
});
