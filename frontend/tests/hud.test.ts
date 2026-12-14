import { describe, expect, it } from 'vitest';
import { moguConfig } from '../src/companion/mogu';
import { dishLook, dishMeterConfig } from '../src/ui/dish-meter';
import { hotbarView } from '../src/ui/hotbar';
import { Inventory } from '../src/inventory/inventory';
import type { ItemDef } from '../src/data/items';
import { INTERACTION_LABELS, chooseInteraction, interactionReach } from '../src/ui/interaction';
import { bearing, pinTarget } from '../src/ui/waypoint';
import { compassHeading, headingName } from '../src/ui/compass';
import { gateSiteOf } from '../src/world/gates';
import { MAPS } from '../src/world/maps';

describe('botão de interagir', () => {
  const none = { mount: null, kindle: null, ring: null, open: null, use: null, talk: null, give: null, greet: null, bow: null };

  it('uma coisa só por vez: a mais perto; no empate, subir no Mogu, acender, dar, cumprimentar', () => {
    expect(chooseInteraction(none)).toBeNull();
    expect(chooseInteraction({ ...none, bow: 1, greet: 1 })).toBe('greet');
    expect(chooseInteraction({ ...none, bow: 1, greet: 1, kindle: 1 })).toBe('kindle');
    expect(chooseInteraction({ mount: 1, kindle: 1, ring: 1, open: 1, use: 1, talk: 1, give: 1, greet: 1, bow: 1 })).toBe('mount');
    // Quem tem conversa (a Tsubame) conversa: nem cumprimento nem dar item
    expect(chooseInteraction({ ...none, talk: 1, give: 1, greet: 1, bow: 1 })).toBe('talk');
    expect(chooseInteraction({ ...none, talk: 1.5, kindle: 1 })).toBe('kindle');
    // O sino da maré: depois de acender, antes do aldeão
    expect(chooseInteraction({ ...none, ring: 1, greet: 1, bow: 1 })).toBe('ring');
    expect(chooseInteraction({ ...none, ring: 1, kindle: 1 })).toBe('kindle');
    // O baú do porão: antes do aldeão (que nem entra lá)
    expect(chooseInteraction({ ...none, open: 1, greet: 1 })).toBe('open');
    // Com um item que o aldeão aceita, dar passa na frente de cumprimentar
    expect(chooseInteraction({ ...none, give: 1, greet: 1, bow: 1 })).toBe('give');
    expect(chooseInteraction({ ...none, bow: 1 })).toBe('bow');
  });

  it('o mais perto ganha: o aldeão colado nela vence a lanterna mais longe e o Mogu nadando', () => {
    expect(chooseInteraction({ ...none, kindle: 1.9, greet: 0.5 })).toBe('greet');
    expect(chooseInteraction({ ...none, mount: 2.1, greet: 0.8, bow: 0.3 })).toBe('greet');
    expect(chooseInteraction({ ...none, mount: 0.9, greet: 1.8 })).toBe('mount');
    // A reverência nunca esconde outra coisa, mesmo com o Mogu mais perto
    expect(chooseInteraction({ ...none, greet: 2.4, bow: 0.4 })).toBe('greet');
  });

  it('o que está atrás dela conta como mais longe', () => {
    const at = { x: 0, z: 0 };
    // Virada para +z (facing 0)
    expect(interactionReach(at, 0, { x: 0, z: 1 })).toBeCloseTo(1);
    expect(interactionReach(at, 0, { x: 0, z: -1 })).toBeCloseTo(2.5);
    expect(interactionReach(at, 0, { x: 1, z: 0 })).toBeCloseTo(1);
  });

  it('cada uma tem o que escrever no aviso', () => {
    for (const label of Object.values(INTERACTION_LABELS)) expect(label.length).toBeGreaterThan(3);
  });
});

describe('prato do Mogu na tela', () => {
  it('o risco fica onde o jato deixa de dar', () => {
    expect(dishMeterConfig.low).toBe(moguConfig.jetCost);
  });

  it('discreto cheio e parado; aceso quando muda; baixo, aceso e pulsando', () => {
    expect(dishLook(1, 99)).toEqual({ opacity: dishMeterConfig.calm, low: false });
    expect(dishLook(0.7, 99).opacity).toBe(dishMeterConfig.calm); // secando devagar não acende
    expect(dishLook(0.7, 0.5).opacity).toBe(dishMeterConfig.lit);
    expect(dishLook(0.2, 99)).toEqual({ opacity: dishMeterConfig.lit, low: true });
  });
});

describe('faixa de rumo', () => {
  it('com a câmera atrás olhando para o norte, o leste fica à direita e o oeste à esquerda', () => {
    // yaw 0: a câmera fica ao sul (+z) da Nagi e olha para o norte (-z)
    expect(bearing(0, 0, 0, 0, -10)).toBeCloseTo(0, 9);
    expect(bearing(0, 0, 0, 10, 0)).toBeCloseTo(Math.PI / 2, 9);
    expect(bearing(0, 0, 0, -10, 0)).toBeCloseTo(-Math.PI / 2, 9);
    expect(Math.abs(bearing(0, 0, 0, 0, 10))).toBeCloseTo(Math.PI, 9);
    // Girando a câmera para olhar o leste, o leste vem para a frente
    expect(bearing(-Math.PI / 2, 5, 5, 15, 5)).toBeCloseTo(0, 9);
  });

  it('aponta para o marcador neste mapa, ou para o portão que leva ao mapa dele', () => {
    const name = (id: string): string | undefined => MAPS[id]?.name;
    const minasoko = MAPS.minasoko;
    expect(pinTarget(minasoko, null, name)).toBeNull();
    expect(pinTarget(minasoko, { map: 'minasoko', x: 3, z: -4 }, name)).toEqual({ x: 3, z: -4, via: null });
    const north = gateSiteOf(minasoko, minasoko.gates[0]);
    expect(pinTarget(minasoko, { map: 'iwane', x: 0, z: 0 }, name)).toEqual({ x: north.x, z: north.z, via: 'Iwane' });
    // Homura não tem portão direto a partir de Minasoko: o caminho passa por Iwane
    expect(pinTarget(minasoko, { map: 'homura', x: 0, z: 0 }, name)).toEqual({ x: north.x, z: north.z, via: 'Iwane' });
    expect(pinTarget(minasoko, { map: 'nenhum', x: 0, z: 0 }, name)).toBeNull();
  });
});

describe('bússola', () => {
  it('o rumo segue a câmera: norte com yaw 0, leste olhando para +x', () => {
    expect(compassHeading(0)).toBeCloseTo(0, 9);
    expect(compassHeading(-Math.PI / 2)).toBeCloseTo(Math.PI / 2, 9);
    expect(compassHeading(Math.PI / 2)).toBeCloseTo((3 * Math.PI) / 2, 9);
    // Mesmo rumo para onde a faixa põe o leste à frente
    expect(bearing(-Math.PI / 2, 0, 0, 10, 0)).toBeCloseTo(0, 9);
  });

  it('dá nome aos 8 pontos da rosa', () => {
    expect(headingName(compassHeading(0))).toBe('北');
    expect(headingName(compassHeading(-Math.PI / 4))).toBe('北東');
    expect(headingName(compassHeading(Math.PI))).toBe('南');
    expect(headingName(compassHeading(Math.PI / 2))).toBe('西');
    // Quase uma volta inteira ainda é norte
    expect(headingName(Math.PI * 2 - 0.1)).toBe('北');
  });
});

describe('barra de atalhos', () => {
  const stone: ItemDef = { id: 'stone', name: 'Pedra', kind: 'material', maxStack: 16, icon: '石', description: '' };
  const charm: ItemDef = { id: 'charm', name: 'Amuleto', kind: 'tool', maxStack: 1, icon: '守', description: '' };
  const catalog = (id: string): ItemDef | undefined => ({ stone, charm })[id];

  it('9 espaços: ícone, número só com mais de um, e o escolhido marcado', () => {
    const inv = new Inventory(catalog);
    inv.add('stone', 5);
    inv.add('charm', 1);
    inv.select(1);
    const view = hotbarView(inv, catalog);
    expect(view).toHaveLength(9);
    expect(view[0]).toEqual({ id: 'stone', icon: '石', count: '5', name: 'Pedra', selected: false });
    expect(view[1]).toEqual({ id: 'charm', icon: '守', count: '', name: 'Amuleto', selected: true });
    expect(view[2]).toEqual({ id: null, icon: '', count: '', name: '', selected: false });
  });
});
