import * as THREE from 'three';
import { describe, expect, it, vi } from 'vitest';
import { maskConfig } from '../src/data/config';
import type { ItemDef } from '../src/data/items';
import { nagiAt } from '../src/enemies/enemy-ai';
import { maskFactor } from '../src/enemies/mask-sense';
import { Inventory } from '../src/inventory/inventory';
import { KawausoMask, type MaskWatch } from '../src/player/kawauso-mask';
import { NagiModel } from '../src/player/nagi-model';

const DT = 1 / 60;
/** Parada, sem ninguém olhando. */
const CALM: MaskWatch = { running: false, rolling: false, attacking: false, hurt: false, seenBy: Infinity };

/** Anda `seconds` com o mesmo `watch`; devolve os eventos que saíram. */
function run(mask: KawausoMask, seconds: number, watch: Partial<MaskWatch> = {}): string[] {
  const out: string[] = [];
  for (let i = 0; i < Math.round(seconds / DT); i++) {
    const e = mask.fixedUpdate(DT, { ...CALM, ...watch });
    if (e) out.push(e);
  }
  return out;
}

function masked(): KawausoMask {
  const mask = new KawausoMask();
  mask.toggle();
  mask.fixedUpdate(DT, CALM); // o 'on' guardado sai aqui
  return mask;
}

describe('máscara kawauso: pôr e tirar', () => {
  it('põe e tira à vontade; o evento sai no próximo passo (o inventário pausa o jogo)', () => {
    const mask = new KawausoMask();
    expect(mask.on).toBe(false);
    expect(mask.canToggle()).toBe(true);
    expect(mask.toggle()).toBe(true);
    expect(mask.on).toBe(true);
    expect(mask.fixedUpdate(DT, CALM)).toBe('on');
    expect(mask.fixedUpdate(DT, CALM)).toBeNull();
    expect(mask.toggle()).toBe(true);
    expect(mask.on).toBe(false);
    expect(mask.fixedUpdate(DT, CALM)).toBe('off');
    // Tirar não tem espera: dá para pôr de novo na hora
    expect(mask.canToggle()).toBe(true);
  });

  it('pôs e tirou antes de voltar ao jogo: só o último conta', () => {
    const mask = new KawausoMask();
    mask.toggle();
    mask.toggle();
    expect(mask.fixedUpdate(DT, CALM)).toBe('off');
  });

  it('depois de cair, só dá para pôr de novo passada a espera', () => {
    const mask = masked();
    expect(mask.fixedUpdate(DT, { ...CALM, running: true })).toBe('fell');
    expect(mask.on).toBe(false);
    expect(mask.canToggle()).toBe(false);
    expect(mask.toggle()).toBe(false);
    run(mask, maskConfig.cooldown - 0.5);
    expect(mask.canToggle()).toBe(false);
    expect(mask.cooldown).toBeGreaterThan(0);
    run(mask, 0.6);
    expect(mask.cooldown).toBe(0);
    expect(mask.toggle()).toBe(true);
    expect(mask.on).toBe(true);
  });

  it('com o jogo pausado (inventário aberto), a espera continua correndo', () => {
    const mask = masked();
    mask.fixedUpdate(DT, { ...CALM, running: true });
    expect(mask.canToggle()).toBe(false);
    for (let t = 0; t < maskConfig.cooldown + 0.1; t += 1 / 30) mask.tickWait(1 / 30);
    expect(mask.cooldown).toBe(0);
    expect(mask.toggle()).toBe(true);
  });

  it('sem a máscara no rosto, correr e apanhar não fazem nada', () => {
    const mask = new KawausoMask();
    expect(run(mask, 1, { running: true, hurt: true, seenBy: 1 })).toEqual([]);
    expect(mask.canToggle()).toBe(true);
  });

  it('reset: sem máscara, sem espera, e o primeiro kawauso volta a deixar uma', () => {
    const mask = masked();
    mask.fixedUpdate(DT, { ...CALM, hurt: true });
    expect(mask.dropsFrom('kawauso', false)).toBe(true);
    mask.reset();
    expect(mask.on).toBe(false);
    expect(mask.canToggle()).toBe(true);
    expect(mask.lastFall).toBeNull();
    expect(mask.dropsFrom('kawauso', false)).toBe(true);
  });
});

describe('máscara kawauso: quando cai', () => {
  it.each([
    ['correndo', { running: true }, 'run'],
    ['rolando', { rolling: true }, 'roll'],
    ['atacando', { attacking: true }, 'attack'],
    ['apanhando', { hurt: true }, 'hurt'],
  ] as const)('cai %s, na hora', (_name, watch, reason) => {
    const mask = masked();
    expect(mask.fixedUpdate(DT, { ...CALM, ...watch })).toBe('fell');
    expect(mask.lastFall).toBe(reason);
    expect(mask.on).toBe(false);
  });

  it('parada ou andando de mansinho, fica no rosto', () => {
    const mask = masked();
    expect(run(mask, 20)).toEqual([]);
    expect(mask.on).toBe(true);
  });

  it('encarada de perto por um kawauso, cai depois do tempo somado', () => {
    const mask = masked();
    const near = maskConfig.stareRange - 0.5;
    expect(run(mask, maskConfig.stareTime - 0.2, { seenBy: near })).toEqual([]);
    expect(mask.on).toBe(true);
    expect(run(mask, 0.3, { seenBy: near })).toEqual(['fell']);
    expect(mask.lastFall).toBe('stare');
  });

  it('visto de longe (além do alcance do olhar), não conta', () => {
    const mask = masked();
    expect(run(mask, maskConfig.stareTime * 3, { seenBy: maskConfig.stareRange + 0.5 })).toEqual([]);
    expect(mask.stare).toBe(0);
  });

  it('o tempo encarada soma entre olhares e é esquecido devagar', () => {
    const mask = masked();
    const near = 1;
    run(mask, 2, { seenBy: near });
    expect(mask.stare).toBeCloseTo(2, 1);
    run(mask, 1); // longe dos olhos: esquece um pouco
    expect(mask.stare).toBeCloseTo(2 - maskConfig.stareForget, 1);
    // Mais um olhar curto já basta
    const left = maskConfig.stareTime - mask.stare;
    expect(run(mask, left - 0.1, { seenBy: near })).toEqual([]);
    expect(run(mask, 0.2, { seenBy: near })).toEqual(['fell']);
  });

  it('pôr de novo começa sem olhar nenhum somado', () => {
    const mask = masked();
    run(mask, 2, { seenBy: 1 });
    mask.toggle();
    mask.toggle();
    expect(mask.stare).toBe(0);
  });
});

describe('máscara kawauso: quem se engana (maskFactor)', () => {
  const nagi = nagiAt({ x: 0, y: 0, z: 0 }, { masked: true });
  const bare = nagiAt({ x: 0, y: 0, z: 0 });

  it('o kawauso, de longe, nem a vê; de perto, vê pouco', () => {
    expect(maskFactor('kawauso', nagi, maskConfig.farRange + 0.1)).toBe(0);
    expect(maskFactor('kawauso', nagi, 20)).toBe(0);
    expect(maskFactor('kawauso', nagi, maskConfig.farRange - 0.1)).toBe(0.25);
    expect(maskFactor('kawauso', nagi, 1)).toBe(maskConfig.nearSight);
  });

  it('sem a máscara, o kawauso a vê normalmente', () => {
    expect(maskFactor('kawauso', bare, 20)).toBe(1);
    expect(maskFactor('kawauso', bare, 1)).toBe(1);
  });

  it.each(['kurozumi-soldier', 'funayurei', 'nure-onna'] as const)('%s não é enganado', (kind) => {
    expect(maskFactor(kind, nagi, 20)).toBe(1);
    expect(maskFactor(kind, nagi, 1)).toBe(1);
  });
});

describe('máscara kawauso: de onde vem (dropsFrom)', () => {
  it('só o primeiro kawauso derrubado deixa uma, e só se ela não tem', () => {
    const mask = new KawausoMask();
    expect(mask.dropsFrom('kurozumi-soldier', false)).toBe(false);
    expect(mask.dropsFrom('kawauso', true)).toBe(false); // já tem: nada, e não gasta a vez
    expect(mask.dropsFrom('kawauso', false)).toBe(true);
    expect(mask.dropsFrom('kawauso', false)).toBe(false);
    expect(mask.dropsFrom('kawauso', true)).toBe(false);
  });
});

describe('máscara kawauso: no rosto da Nagi', () => {
  it('fica no osso do olhar, à frente do rosto, e só aparece com setMask(true)', () => {
    const nagi = NagiModel.createReference();
    expect(nagi.faceMask.parent).toBe(nagi.headLook);
    expect(nagi.faceMask.visible).toBe(false);
    nagi.setMask(true);
    expect(nagi.faceMask.visible).toBe(true);
    nagi.setMask(false);
    expect(nagi.faceMask.visible).toBe(false);
    // Na pose de descanso: na altura dos olhos (y ~1,46 a 1,50) e à frente do rosto (z > 0,08)
    nagi.object.updateMatrixWorld(true);
    const at = nagi.faceMask.getWorldPosition(new THREE.Vector3());
    expect(at.y).toBeGreaterThan(1.44);
    expect(at.y).toBeLessThan(1.5);
    expect(at.z).toBeGreaterThan(0.08);
    // O rosto da máscara (+y do item) aponta para a frente da Nagi (+z)
    const face = new THREE.Vector3(0, 1, 0).applyQuaternion(nagi.faceMask.getWorldQuaternion(new THREE.Quaternion()));
    expect(face.z).toBeCloseTo(1, 5);
  });
});

describe('máscara kawauso: Usar na aba de itens-chave', () => {
  const DEFS: Record<string, ItemDef> = {
    'kawauso-mask': { id: 'kawauso-mask', name: 'Máscara', kind: 'key', maxStack: 1, icon: '面', description: '' },
    key: { id: 'key', name: 'Chave', kind: 'key', maxStack: 1, icon: '鍵', description: '' },
  };
  const inventory = (): Inventory => new Inventory((id) => DEFS[id]);

  it('Usar chama o uso do item-chave em foco, só se ele tiver uso', async () => {
    const { KeyItemsFocus } = await import('../src/ui/screens/inventory-screen');
    const inv = inventory();
    const use = vi.fn();
    const focus = new KeyItemsFocus(inv, { usable: (id) => id === 'kawauso-mask', use, label: () => 'Pôr' });
    expect(focus.current).toBeNull();
    expect(focus.use()).toBe(false);
    inv.add('key');
    inv.add('kawauso-mask');
    expect(focus.anyUsable).toBe(true);
    expect(focus.current).toBe('key');
    expect(focus.use()).toBe(false); // a chave não tem uso
    expect(use).not.toHaveBeenCalled();
    expect(focus.move(1)).toBe(true);
    expect(focus.current).toBe('kawauso-mask');
    expect(focus.label('kawauso-mask')).toBe('Pôr');
    expect(focus.use()).toBe(true);
    expect(use).toHaveBeenCalledWith('kawauso-mask');
    // ↓ no fim dá a volta
    focus.move(1);
    expect(focus.current).toBe('key');
    // O botão do mouse usa pelo id; item que ela não tem, não
    expect(focus.use('kawauso-mask')).toBe(true);
    expect(focus.use('nada')).toBe(false);
    expect(use).toHaveBeenCalledTimes(2);
  });

  it('a máscara ligada de verdade: Usar põe e tira, e na espera o botão fica apagado', async () => {
    const { KeyItemsFocus } = await import('../src/ui/screens/inventory-screen');
    const inv = inventory();
    inv.add('kawauso-mask');
    const mask = new KawausoMask();
    const focus = new KeyItemsFocus(inv, {
      usable: (id) => id === 'kawauso-mask',
      label: () => (mask.on ? 'Tirar' : 'Pôr'),
      ready: () => mask.canToggle(),
      use: () => void mask.toggle(),
    });
    expect(focus.label('kawauso-mask')).toBe('Pôr');
    focus.use();
    expect(mask.on).toBe(true);
    expect(focus.label('kawauso-mask')).toBe('Tirar');
    mask.fixedUpdate(DT, { ...CALM, running: true });
    expect(focus.ready('kawauso-mask')).toBe(false);
  });

  it('sem uso de itens-chave (sem o main ligar), a aba só lista', async () => {
    const { KeyItemsFocus } = await import('../src/ui/screens/inventory-screen');
    const inv = inventory();
    inv.add('kawauso-mask');
    const focus = new KeyItemsFocus(inv, null);
    expect(focus.anyUsable).toBe(false);
    expect(focus.use()).toBe(false);
  });
});
