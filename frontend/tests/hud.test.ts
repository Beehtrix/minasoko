import { describe, expect, it } from 'vitest';
import { moguConfig } from '../src/companion/mogu';
import { dishLook, dishMeterConfig } from '../src/ui/dish-meter';
import { INTERACTION_LABELS, chooseInteraction } from '../src/ui/interaction';

describe('botão de interagir', () => {
  const none = { mount: false, kindle: false, greet: false, bow: false };

  it('uma coisa só por vez: subir no Mogu, acender, cumprimentar, reverência', () => {
    expect(chooseInteraction(none)).toBeNull();
    expect(chooseInteraction({ ...none, bow: true, greet: true })).toBe('greet');
    expect(chooseInteraction({ ...none, bow: true, greet: true, kindle: true })).toBe('kindle');
    expect(chooseInteraction({ mount: true, kindle: true, greet: true, bow: true })).toBe('mount');
    expect(chooseInteraction({ ...none, bow: true })).toBe('bow');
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
