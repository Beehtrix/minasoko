import * as THREE from 'three';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Awareness } from '../src/enemies/enemy-ai';
import { EnemyMarks, enemyMarksConfig, healthWanted, markScale, suspicionLook, type MarkedEnemy } from '../src/ui/enemy-marks';

// O Vitest roda sem DOM aqui: um DOM de mentira, só com o que as marcas usam
class FakeElement {
  className = '';
  hidden = false;
  parentNode: FakeElement | null = null;
  children: FakeElement[] = [];
  dataset: Record<string, string> = {};
  attrs: Record<string, string> = {};
  readonly vars: Record<string, string> = {};
  readonly style = {
    left: '',
    top: '',
    opacity: '',
    setProperty: (name: string, value: string) => void (this.vars[name] = value),
    getPropertyValue: (name: string) => this.vars[name] ?? '',
  };
  readonly classList = {
    add: (...names: string[]) => names.forEach((n) => this.classList.contains(n) || (this.className = `${this.className} ${n}`.trim())),
    remove: (...names: string[]) => (this.className = this.className.split(/\s+/).filter((c) => c && !names.includes(c)).join(' ')),
    contains: (name: string) => this.className.split(/\s+/).includes(name),
  };
  constructor(readonly tagName: string) {}
  append(...nodes: FakeElement[]): void {
    for (const n of nodes) {
      n.remove();
      n.parentNode = this;
      this.children.push(n);
    }
  }
  prepend(...nodes: FakeElement[]): void {
    for (const n of nodes.reverse()) {
      n.remove();
      n.parentNode = this;
      this.children.unshift(n);
    }
  }
  remove(): void {
    if (!this.parentNode) return;
    this.parentNode.children = this.parentNode.children.filter((c) => c !== this);
    this.parentNode = null;
  }
  replaceChildren(...nodes: FakeElement[]): void {
    for (const c of [...this.children]) c.remove();
    this.append(...nodes);
  }
  setAttribute(name: string, value: string): void {
    this.attrs[name] = value;
  }
}

function all(root: FakeElement, cls: string): FakeElement[] {
  const out: FakeElement[] = [];
  const walk = (n: FakeElement) => {
    if (n.classList.contains(cls)) out.push(n);
    n.children.forEach(walk);
  };
  walk(root);
  return out;
}
const one = (root: FakeElement, cls: string) => all(root, cls)[0];

type FakeEnemy = {
  position: THREE.Vector3;
  height: number;
  alive: boolean;
  combat: { hp: number; maxHp: number; lastHit: number; state: string };
  brain: { awareness: Awareness; suspicion: number };
  attacks: { telegraph: number };
};

function enemy(x = 0, z = 0): FakeEnemy {
  return {
    position: new THREE.Vector3(x, 0, z),
    height: 1.7,
    alive: true,
    combat: { hp: 6, maxHp: 6, lastHit: Infinity, state: 'ok' },
    brain: { awareness: 'patrol', suspicion: 0 },
    attacks: { telegraph: 0 },
  };
}

describe('marcas acima dos inimigos', () => {
  let ui: FakeElement;
  let marks: EnemyMarks;
  const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.1, 200);
  camera.position.set(0, 1.6, 6);
  camera.lookAt(0, 1.4, 0);
  camera.updateMatrixWorld();

  /** Roda `n` quadros de 0,05 s (o bastante para terminar o esmaecer). */
  const run = (list: FakeEnemy[], lock: object | null = null, n = 8) => {
    for (let i = 0; i < n; i++) marks.update(0.05, list as MarkedEnemy[], camera, lock);
  };

  beforeEach(() => {
    vi.stubGlobal('document', { createElement: (tag: string) => new FakeElement(tag) });
    ui = new FakeElement('div');
    marks = new EnemyMarks(ui as unknown as HTMLElement);
  });
  afterEach(() => vi.unstubAllGlobals());

  it('quem nunca apanhou, na ronda, nem cria peças', () => {
    run([enemy()]);
    expect(marks.size).toBe(0);
    expect(all(ui, 'enemy-mark')).toHaveLength(0);
  });

  it('a vida aparece ao apanhar e some depois de ~3 s', () => {
    const e = enemy();
    e.combat.lastHit = 0;
    run([e]);
    const mark = one(ui, 'enemy-mark');
    expect(mark.hidden).toBe(false);
    expect(one(ui, 'em-hp').style.opacity).toBe('1.00');
    // Acima da cabeça: no meio da tela na horizontal, na metade de cima
    expect(parseFloat(mark.style.left)).toBeCloseTo(50, 0);
    expect(parseFloat(mark.style.top)).toBeLessThan(50);
    e.combat.lastHit = enemyMarksConfig.linger + 0.1;
    run([e]);
    expect(one(ui, 'em-hp').style.opacity).toBe('0.00');
    expect(mark.hidden).toBe(true);
    expect(healthWanted(true, 2.9, false)).toBe(true);
    expect(healthWanted(true, 3.1, false)).toBe(false);
    expect(healthWanted(true, Infinity, true)).toBe(true);
    expect(healthWanted(false, 0, true)).toBe(false);
  });

  it('esmaece em ~0,25 s, não num estalo', () => {
    const e = enemy();
    e.combat.lastHit = 0;
    run([e], null, 1);
    const alpha = parseFloat(one(ui, 'em-hp').style.opacity);
    expect(alpha).toBeGreaterThan(0);
    expect(alpha).toBeLessThan(1);
  });

  it('o alvo da trava mostra a vida mesmo sem apanhar', () => {
    const e = enemy();
    run([e], e);
    expect(one(ui, 'enemy-mark').hidden).toBe(false);
    expect(one(ui, 'em-hp').style.opacity).toBe('1.00');
    run([e], null);
    expect(one(ui, 'em-hp').style.opacity).toBe('0.00');
  });

  it('um traço a cada 2 pontos, metade no ímpar, vazio no perdido; o perdido pisca', () => {
    const e = enemy();
    e.combat.maxHp = 7;
    e.combat.hp = 7;
    run([e], e);
    let cells = all(ui, 'em-stroke');
    expect(cells).toHaveLength(4);
    expect(cells.map((c) => c.dataset.state)).toEqual(['full', 'full', 'full', 'half']);
    expect(cells.some((c) => c.classList.contains('lost-a') || c.classList.contains('lost-b'))).toBe(false);
    e.combat.hp = 3;
    e.combat.lastHit = 0;
    run([e], e, 1);
    cells = all(ui, 'em-stroke');
    expect(cells.map((c) => c.dataset.state)).toEqual(['full', 'half', 'empty', 'empty']);
    const lost = cells.map((c) => c.classList.contains('lost-a') || c.classList.contains('lost-b'));
    expect(lost).toEqual([false, true, true, true]);
    // Vida quebrada (o funayūrei se refazendo) conta o ponto começado
    e.combat.hp = 4.3;
    run([e], e, 1);
    expect(all(ui, 'em-stroke').map((c) => c.dataset.state)).toEqual(['full', 'full', 'half', 'empty']);
  });

  it('caído, afundado, longe, atrás da câmera ou fora da tela: some', () => {
    const down = enemy();
    down.combat.lastHit = 0;
    run([down]);
    expect(one(ui, 'enemy-mark').hidden).toBe(false);
    down.alive = false;
    down.combat.state = 'down';
    run([down]);
    expect(one(ui, 'enemy-mark').hidden).toBe(true);

    for (const [x, z] of [
      [0, -30], // além dos 25 m
      [0, 12], // atrás da câmera
      [12, 0], // fora da tela, de lado
    ]) {
      marks.clear();
      const e = enemy(x, z);
      e.combat.lastHit = 0;
      run([e], e);
      const mark = one(ui, 'enemy-mark');
      expect(mark?.hidden ?? true, `${x},${z}`).toBe(true);
    }
  });

  it('a suspeita: caqui enchendo na desconfiança e na busca, vermelha cheia no alerta, some na ronda', () => {
    expect(suspicionLook('patrol', 0.4).show).toBe(false);
    expect(suspicionLook('return', 0).show).toBe(false);
    expect(suspicionLook('suspicious', 0.6)).toEqual({ show: true, alert: false, fill: 0.6 });
    expect(suspicionLook('search', 0.3)).toEqual({ show: true, alert: false, fill: 0.3 });
    expect(suspicionLook('alert', 0.2)).toEqual({ show: true, alert: true, fill: 1 });

    const e = enemy();
    e.brain.awareness = 'suspicious';
    e.brain.suspicion = 0.6;
    run([e]);
    const alert = one(ui, 'em-alert');
    expect(one(ui, 'enemy-mark').hidden).toBe(false);
    expect(alert.style.opacity).toBe('1.00');
    expect(alert.dataset.level).toBe('suspicious');
    expect(alert.vars['--fill']).toBe('0.60');
    // A vida não aparece só por desconfiar
    expect(one(ui, 'em-hp').style.opacity).toBe('0.00');

    e.brain.awareness = 'alert';
    e.brain.suspicion = 1;
    run([e]);
    expect(alert.dataset.level).toBe('alert');
    expect(alert.vars['--fill']).toBe('1.00');

    e.brain.awareness = 'search';
    e.brain.suspicion = 0.25;
    run([e]);
    expect(alert.dataset.level).toBe('suspicious');
    expect(alert.vars['--fill']).toBe('0.25');

    e.brain.awareness = 'return';
    e.brain.suspicion = 0;
    run([e]);
    expect(alert.style.opacity).toBe('0.00');
    expect(one(ui, 'enemy-mark').hidden).toBe(true);
  });

  it('o brilho do aviso aparece no preparo do ataque', () => {
    const e = enemy();
    e.brain.awareness = 'alert';
    run([e]);
    const glint = one(ui, 'em-glint');
    expect(glint.hidden).toBe(true);
    e.attacks.telegraph = 0.8;
    run([e], null, 1);
    expect(glint.hidden).toBe(false);
    expect(parseFloat(glint.style.opacity)).toBeGreaterThan(0.5);
    // No rosto: um pouco abaixo da marca
    expect(parseFloat(glint.style.top)).toBeGreaterThan(parseFloat(one(ui, 'enemy-mark').style.top));
    e.attacks.telegraph = 0;
    run([e], null, 1);
    expect(glint.hidden).toBe(true);
  });

  it('o tamanho: ×1 na distância de referência, menor longe e maior perto, mas bem menos que a perspectiva, e preso nos limites', () => {
    const cfg = enemyMarksConfig;
    const ref = cfg.screenRef;
    expect(markScale(cfg.scaleAt, ref)).toBeCloseTo(1);
    // Longe: menor, mas legível (a perspectiva daria scaleAt / 25 ≈ 0,3)
    const far = markScale(cfg.range, ref);
    expect(far).toBeLessThan(0.8);
    expect(far).toBeGreaterThanOrEqual(cfg.scaleMin - 1e-9);
    expect(far).toBeGreaterThan((cfg.scaleAt / cfg.range) * 1.8);
    // Perto: maior, sem passar do teto
    expect(markScale(4, ref)).toBeGreaterThan(1);
    expect(markScale(0.5, ref)).toBeCloseTo(cfg.scaleMax);
    // Diminui sempre com a distância
    for (let d = 1; d < cfg.range; d += 1) expect(markScale(d + 1, ref)).toBeLessThanOrEqual(markScale(d, ref));
    // E acompanha a altura da tela, com limites
    expect(markScale(cfg.scaleAt, ref * 1.5)).toBeCloseTo(1.5);
    expect(markScale(cfg.scaleAt, 300)).toBeCloseTo(cfg.screenMin);
    expect(markScale(cfg.scaleAt, 5000)).toBeCloseTo(cfg.screenMax);
  });

  it('a marca e o brilho levam o tamanho da distância (mais perto, maior)', () => {
    const near = enemy(0, 2);
    const far = enemy(0, -14);
    near.brain.awareness = far.brain.awareness = 'alert';
    near.attacks.telegraph = 0.8;
    run([near, far]);
    const [a, b] = all(ui, 'enemy-mark');
    const sa = parseFloat(a.vars['--em-scale']);
    const sb = parseFloat(b.vars['--em-scale']);
    expect(sa).toBeGreaterThan(sb);
    expect(sb).toBeGreaterThanOrEqual(enemyMarksConfig.scaleMin * enemyMarksConfig.screenMin - 0.01);
    expect(one(ui, 'em-glint').vars['--em-scale']).toBe(a.vars['--em-scale']);
  });

  it('reaproveita as peças; clear() e dispose() tiram tudo; quem sai da lista leva as suas', () => {
    const a = enemy(-1, 0);
    const b = enemy(1, 0);
    a.combat.lastHit = b.combat.lastHit = 0;
    run([a, b]);
    expect(marks.size).toBe(2);
    const first = one(ui, 'enemy-mark');
    run([a, b]);
    expect(one(ui, 'enemy-mark')).toBe(first);
    expect(all(ui, 'enemy-mark')).toHaveLength(2);
    run([a]);
    expect(marks.size).toBe(1);
    expect(all(ui, 'enemy-mark')).toHaveLength(1);
    marks.clear();
    expect(marks.size).toBe(0);
    expect(all(ui, 'enemy-mark')).toHaveLength(0);
    expect(all(ui, 'em-glint')).toHaveLength(0);
    expect(all(ui, 'enemy-marks')).toHaveLength(1);
    marks.dispose();
    expect(ui.children).toHaveLength(0);
  });
});
