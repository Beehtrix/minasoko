import { afterAll, beforeAll, describe, expect, it } from 'vitest';

/**
 * A barra do chefe some com o resto do HUD (pausa, mapa, bolsa, conversa…): o `update` da feature
 * não roda com o jogo parado, então o `enterMode` do main avisa as features por `setHudVisible`.
 * Sem DOM nos testes: um `document` mínimo, só com o que a BossBar usa.
 */
class FakeEl {
  hidden = false;
  className = '';
  textContent: string | null = null;
  readonly children: FakeEl[] = [];
  readonly attrs = new Map<string, string>();
  readonly style = { left: '', setProperty: (_k: string, _v: string) => {} };
  readonly classes = new Set<string>();
  readonly classList = {
    add: (c: string) => this.classes.add(c),
    remove: (c: string) => this.classes.delete(c),
    toggle: (c: string, on: boolean) => (on ? this.classes.add(c) : this.classes.delete(c)),
  };
  offsetWidth = 0;
  append(...els: FakeEl[]): void {
    this.children.push(...els);
  }
  setAttribute(k: string, v: string): void {
    this.attrs.set(k, v);
  }
  remove(): void {}
}

const realDocument = (globalThis as { document?: unknown }).document;
beforeAll(() => {
  (globalThis as { document?: unknown }).document = { createElement: () => new FakeEl() };
});
afterAll(() => {
  (globalThis as { document?: unknown }).document = realDocument;
});

describe('barra do chefe e o HUD', () => {
  it('setVisible esconde e devolve a barra sem perder o estado da luta', async () => {
    const { BossBar } = await import('../src/ui/boss-bar');
    const ui = new FakeEl();
    const bar = new BossBar(ui as unknown as HTMLElement);
    const root = ui.children[0];
    bar.update('Abade', 60, 100);
    expect(root.classes.has('visible')).toBe(true);
    bar.setVisible(false); // pausa no meio da luta
    expect(root.hidden).toBe(true);
    bar.setVisible(true); // volta a jogar
    expect(root.hidden).toBe(false);
    expect(root.classes.has('visible')).toBe(true);
  });

  it('a feature do Abade repassa à barra montada e lembra para a barra montada depois', async () => {
    const { AbbotFeature } = await import('../src/enemies/abbot-feature');
    const feature = new AbbotFeature();
    // Sem salão montado: só guarda
    feature.setHudVisible(false);
    expect((feature as unknown as { hudVisible: boolean }).hudVisible).toBe(false);
    // Com a barra montada: repassa
    const calls: boolean[] = [];
    (feature as unknown as { m: unknown }).m = { bar: { setVisible: (on: boolean) => calls.push(on) } };
    feature.setHudVisible(true);
    feature.setHudVisible(false);
    expect(calls).toEqual([true, false]);
  });
});
