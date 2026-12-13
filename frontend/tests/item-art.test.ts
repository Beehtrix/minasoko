import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { GAME_ITEMS } from '../src/data/items';
import { MODEL_ONLY_ART, itemArt, itemIconUrl, itemModelUrl, itemsWithArt } from '../src/inventory/item-art';

const PUBLIC = resolve(__dirname, '../public');

describe('arte dos itens', () => {
  it('todo item do jogo tem modelo, ícone e medidas', () => {
    for (const def of GAME_ITEMS) {
      const art = itemArt(def.id);
      expect(art, def.id).toBeDefined();
      expect(existsSync(PUBLIC + itemModelUrl(def.id)), `${def.id}.glb`).toBe(true);
      expect(existsSync(PUBLIC + itemIconUrl(def.id)!), `${def.id}.png`).toBe(true);
    }
  });

  it('só há arte de itens que existem no catálogo (ou dos modelos avulsos, que não são itens)', () => {
    const known = new Set(GAME_ITEMS.map((d) => d.id));
    for (const id of itemsWithArt()) expect(known.has(id) || MODEL_ONLY_ART.includes(id), id).toBe(true);
  });

  it('os modelos avulsos têm modelo e medidas, mas ficam fora do catálogo', () => {
    const known = new Set(GAME_ITEMS.map((d) => d.id));
    for (const id of MODEL_ONLY_ART) {
      expect(known.has(id), id).toBe(false);
      expect(itemArt(id), id).toBeDefined();
      expect(existsSync(PUBLIC + itemModelUrl(id)), `${id}.glb`).toBe(true);
    }
  });

  it('os modelos são leves, de tamanho de item, e o ponto de pegar fica dentro deles', () => {
    for (const id of itemsWithArt()) {
      const art = itemArt(id)!;
      expect(art.triangles, id).toBeLessThanOrEqual(2500);
      expect(Math.max(...art.size), id).toBeLessThan(1);
      art.grip.forEach((g, k) => {
        expect(Math.abs(g - art.center[k]), `${id} grip[${k}]`).toBeLessThanOrEqual(art.size[k] / 2 + 0.01);
      });
    }
  });
});
