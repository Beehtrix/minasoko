import * as THREE from 'three';
import { strokes, type StrokeState } from '../player/health';
import type { Awareness } from '../enemies/enemy-ai';
import './enemy-marks.css';

/**
 * As marcas acima dos inimigos (docs/design/mechanics.md, Combate e Furtividade): a vida em traços
 * de pincel vermelhos (aparecem ao apanhar ou na trava, somem depois) e a marca da suspeita
 * (laranja enchendo, vermelha no alerta). Projetadas na tela, como o InteractPrompt. Mais um brilho
 * vermelho na cabeça durante o preparo de um ataque (o aviso).
 */
export const enemyMarksConfig = {
  /** Depois de apanhar, quanto tempo (s) a vida fica à mostra. */
  linger: 3,
  /** Quanto leva (s) para aparecer ou sumir de todo. */
  fade: 0.25,
  /** Mais longe que isto (m) da câmera, nada aparece. */
  range: 25,
  /** A marca fica isto (m) acima do topo da cabeça. */
  lift: 0.35,
  /** O brilho do aviso fica isto (m) abaixo do topo da cabeça (no rosto). */
  glintDrop: 0.2,
  /**
   * O tamanho com a distância (fase 8): antes as marcas tinham sempre os mesmos pixels, enormes
   * junto de um inimigo pequeno lá longe e miúdas numa tela grande. Agora valem ×1 a `scaleAt` m da
   * câmera e mudam com (scaleAt / distância)^`scaleFalloff` (bem menos que a perspectiva, que é ^1:
   * a 25 m a perspectiva daria ×0,3, ilegível), presas entre `scaleMin` (longe, ainda se lê o "!") e
   * `scaleMax` (perto, numa luta, sem tapar a cabeça dele). Com a câmera a ~6 m da Nagi, um inimigo
   * na frente dela fica a 7–9 m: ×1 a ×0,9.
   */
  scaleAt: 7,
  scaleFalloff: 0.4,
  scaleMin: 0.65,
  scaleMax: 1.2,
  /**
   * E com a altura da tela: o desenho do CSS vale para `screenRef` px de altura e cresce ou encolhe
   * com ela (entre `screenMin` e `screenMax`), para o "!" ocupar a mesma fração da tela em 720p e em
   * 4K. Antes eram sempre 27 px: ~4% da altura em 720p, mas 2,5% em 1080p e 1,9% em 1440p, miúdo ao
   * lado do inimigo. Agora o "!" fica com ~3,7% da altura a 7 m (40 px em 1080p) e ~2,4% a 25 m.
   */
  screenRef: 720,
  screenMin: 0.8,
  screenMax: 3,
};
const cfg = enemyMarksConfig;

/** O que as marcas leem de um inimigo (o `Enemy` serve; os testes usam imitações). */
export interface MarkedEnemy {
  /** Os pés, no mundo. */
  readonly position: { readonly x: number; readonly y: number; readonly z: number };
  readonly height: number;
  readonly alive: boolean;
  readonly combat: { readonly hp: number; readonly maxHp: number; readonly lastHit: number };
  readonly brain: { readonly awareness: Awareness; readonly suspicion: number };
  readonly attacks: { readonly telegraph: number };
}

/** A vida deve aparecer? Apanhou há pouco ou é o alvo da trava (e está de pé). */
export function healthWanted(alive: boolean, lastHit: number, locked: boolean): boolean {
  return alive && (locked || lastHit < cfg.linger);
}

/** Como fica a marca da suspeita: se aparece, se é o alerta (vermelha) e quanto está cheia (0 a 1). */
export function suspicionLook(awareness: Awareness, suspicion: number): { show: boolean; alert: boolean; fill: number } {
  if (awareness === 'alert') return { show: true, alert: true, fill: 1 };
  if (awareness === 'suspicious' || awareness === 'search') {
    return { show: true, alert: false, fill: THREE.MathUtils.clamp(suspicion, 0, 1) };
  }
  return { show: false, alert: false, fill: 0 };
}

/**
 * O tamanho das marcas (×1 = o desenho do CSS) para um inimigo a `distance` m da câmera, numa tela
 * de `screenHeight` px de altura.
 */
export function markScale(distance: number, screenHeight: number): number {
  const d = Math.max(0.01, distance);
  const far = THREE.MathUtils.clamp((cfg.scaleAt / d) ** cfg.scaleFalloff, cfg.scaleMin, cfg.scaleMax);
  const screen = THREE.MathUtils.clamp(screenHeight / cfg.screenRef, cfg.screenMin, cfg.screenMax);
  return far * screen;
}

// Cada pincelada um pouco torta, para parecer feita à mão (como as da Nagi)
const TILT = [-5, 3, -2, 4, -4, 1, -3, 5, 0, -5];

/** As peças de um inimigo na tela, criadas na primeira vez que ele aparece. */
interface Slot {
  readonly mark: HTMLElement;
  readonly hp: HTMLElement;
  readonly alert: HTMLElement;
  readonly glint: HTMLElement;
  cells: HTMLElement[];
  shown: StrokeState[];
  /** A vida desenhada (pontos inteiros) e a máxima; -1 antes da primeira. */
  hpShown: number;
  maxShown: number;
  /** Alterna as duas animações iguais do traço perdido, para reiniciar sem forçar layout. */
  flip: boolean;
  /** Transparência de agora da vida e da suspeita (0 a 1), indo para o alvo em `fade` s. */
  hpAlpha: number;
  alertAlpha: number;
  /** O último valor escrito no DOM, para só escrever no que mudou. */
  cache: Record<string, string>;
  /** Visto neste quadro (os que sumiram da lista saem). */
  seen: number;
}

const projected = new THREE.Vector3();
const camPos = new THREE.Vector3();

export class EnemyMarks {
  private readonly layer = document.createElement('div');
  private readonly slots = new Map<MarkedEnemy, Slot>();
  private frame = 0;

  constructor(protected readonly root: HTMLElement) {
    this.layer.className = 'enemy-marks';
    // Por baixo do resto da interface (menus, avisos)
    root.prepend(this.layer);
  }

  /** Quantos inimigos têm peças na tela agora (para os testes). */
  get size(): number {
    return this.slots.size;
  }

  /** Todo quadro. `lockTarget`: o alvo da trava de mira (a vida dele fica à mostra). */
  update(dt: number, enemies: readonly MarkedEnemy[], camera: THREE.Camera, lockTarget: object | null): void {
    const frame = ++this.frame;
    camPos.setFromMatrixPosition(camera.matrixWorld);
    const step = cfg.fade > 0 ? dt / cfg.fade : 1;
    const screen = typeof window === 'undefined' ? cfg.screenRef : window.innerHeight;
    for (const e of enemies) {
      const p = e.position;
      const top = p.y + e.height;
      const distance = camPos.distanceTo(projected.set(p.x, top + cfg.lift, p.z));
      const near = distance <= cfg.range;
      const on = e.alive && near;
      const look = suspicionLook(e.brain.awareness, e.brain.suspicion);
      const wantHp = on && healthWanted(e.alive, e.combat.lastHit, lockTarget === e);
      const wantAlert = on && look.show;
      let slot = this.slots.get(e);
      // Nada para mostrar e nada ainda na tela: nem cria as peças
      if (!slot && !wantHp && !wantAlert) continue;
      slot ??= this.create(e);
      slot.seen = frame;
      slot.hpAlpha = approach(slot.hpAlpha, wantHp ? 1 : 0, step);
      slot.alertAlpha = approach(slot.alertAlpha, wantAlert ? 1 : 0, step);

      // A marca: projetada acima da cabeça; atrás da câmera ou fora da tela, some
      projected.set(p.x, top + cfg.lift, p.z).project(camera);
      const offscreen = projected.z > 1 || Math.abs(projected.x) > 1.1 || Math.abs(projected.y) > 1.1;
      const faded = slot.hpAlpha <= 0 && slot.alertAlpha <= 0;
      setHidden(slot, slot.mark, 'mark', offscreen || faded);
      const scale = markScale(distance, screen).toFixed(2);
      if (!offscreen && !faded) {
        place(slot, slot.mark, 'mark', projected);
        setVar(slot, slot.mark, '--em-scale', scale);
        setStyle(slot, slot.hp, 'opacity', slot.hpAlpha.toFixed(2));
        setStyle(slot, slot.alert, 'opacity', slot.alertAlpha.toFixed(2));
        this.paintHealth(slot, e.combat.hp, e.combat.maxHp);
        setData(slot, slot.alert, 'level', look.alert ? 'alert' : look.show ? 'suspicious' : 'none');
        setVar(slot, slot.alert, '--fill', look.fill.toFixed(2));
      }

      // O brilho do aviso de ataque, no rosto
      const telegraph = on ? THREE.MathUtils.clamp(e.attacks.telegraph, 0, 1) : 0;
      let glint = telegraph > 0;
      if (glint) {
        projected.set(p.x, top - cfg.glintDrop, p.z).project(camera);
        glint = projected.z <= 1 && Math.abs(projected.x) <= 1.1 && Math.abs(projected.y) <= 1.1;
        if (glint) {
          place(slot, slot.glint, 'glint', projected);
          setVar(slot, slot.glint, '--em-scale', scale);
          setStyle(slot, slot.glint, 'opacity', (0.35 + 0.65 * telegraph).toFixed(2));
        }
      }
      setHidden(slot, slot.glint, 'glint', !glint);
    }
    // Quem saiu da lista (outro mapa, removido) leva as peças junto
    for (const [e, slot] of this.slots) {
      if (slot.seen === frame) continue;
      slot.mark.remove();
      slot.glint.remove();
      this.slots.delete(e);
    }
  }

  /** Some com tudo (troca de mapa, menu). */
  clear(): void {
    for (const slot of this.slots.values()) {
      slot.mark.remove();
      slot.glint.remove();
    }
    this.slots.clear();
  }

  dispose(): void {
    this.clear();
    this.layer.remove();
  }

  private create(e: MarkedEnemy): Slot {
    const mark = el('div', 'enemy-mark');
    // A marca da suspeita: um "!" de pincel (o traço enche de baixo para cima, e o pingo)
    const alert = el('div', 'em-alert');
    const body = el('div', 'em-alert-body');
    const ghost = el('span', 'em-bar-wrap em-bar-ghost');
    ghost.append(el('span', 'em-bar'));
    const ink = el('span', 'em-bar-wrap em-bar-ink');
    ink.append(el('span', 'em-bar'));
    body.append(ghost, ink, el('span', 'em-dot'));
    alert.append(body);
    const hp = el('div', 'em-hp');
    mark.append(alert, hp);
    const glint = el('span', 'em-glint');
    this.layer.append(mark, glint);
    const slot: Slot = {
      mark,
      hp,
      alert,
      glint,
      cells: [],
      shown: [],
      hpShown: -1,
      maxShown: -1,
      flip: false,
      hpAlpha: 0,
      alertAlpha: 0,
      cache: {},
      seen: 0,
    };
    // Começam escondidos; o primeiro quadro decide
    mark.hidden = true;
    glint.hidden = true;
    slot.cache['mark:hidden'] = slot.cache['glint:hidden'] = '1';
    this.slots.set(e, slot);
    return slot;
  }

  /** Os traços da vida: um a cada 2 pontos, pela metade no ímpar; o que acabou de perder pisca. */
  private paintHealth(slot: Slot, hpRaw: number, max: number): void {
    // O funayūrei se refaz aos poucos (vida quebrada): conta o ponto começado
    const hp = Math.max(0, Math.min(max, Math.ceil(hpRaw - 1e-6)));
    if (max !== slot.maxShown) {
      slot.maxShown = max;
      slot.hpShown = -1;
      slot.shown = [];
      slot.hp.replaceChildren();
      slot.cells = strokes(max, max).map((_, i) => {
        const cell = el('span', 'em-stroke');
        cell.style.setProperty('--tilt', `${TILT[i % TILT.length]}deg`);
        cell.append(el('span', 'em-ghost'), el('span', 'em-ink'));
        slot.hp.append(cell);
        return cell;
      });
    }
    if (hp === slot.hpShown) return;
    const first = slot.hpShown < 0;
    slot.hpShown = hp;
    slot.flip = !slot.flip;
    const states = strokes(hp, max);
    states.forEach((state, i) => {
      const before = slot.shown[i];
      if (before === state) return;
      const cell = slot.cells[i];
      cell.dataset.state = state;
      cell.classList.remove('lost-a', 'lost-b');
      if (!first && before !== undefined && rank(state) < rank(before)) cell.classList.add(slot.flip ? 'lost-a' : 'lost-b');
    });
    slot.shown = states;
    slot.hp.setAttribute('aria-label', `Vida do inimigo: ${hp / 2} de ${max / 2} pinceladas`);
  }
}

function el(tag: string, className: string): HTMLElement {
  const node = document.createElement(tag);
  node.className = className;
  return node;
}

function approach(v: number, target: number, step: number): number {
  return v < target ? Math.min(target, v + step) : Math.max(target, v - step);
}

function rank(s: StrokeState): number {
  return s === 'full' ? 2 : s === 'half' ? 1 : 0;
}

// Escritas no DOM só quando o valor muda (o cache do slot guarda o último)
function setStyle(slot: Slot, node: HTMLElement, prop: 'opacity' | 'left' | 'top', value: string): void {
  const key = `${node.className}:${prop}`;
  if (slot.cache[key] === value) return;
  slot.cache[key] = value;
  node.style[prop] = value;
}

function setVar(slot: Slot, node: HTMLElement, name: string, value: string): void {
  const key = `${node.className}:${name}`;
  if (slot.cache[key] === value) return;
  slot.cache[key] = value;
  node.style.setProperty(name, value);
}

function setData(slot: Slot, node: HTMLElement, name: string, value: string): void {
  const key = `${node.className}:data-${name}`;
  if (slot.cache[key] === value) return;
  slot.cache[key] = value;
  node.dataset[name] = value;
}

function setHidden(slot: Slot, node: HTMLElement, key: string, hidden: boolean): void {
  const value = hidden ? '1' : '0';
  if (slot.cache[`${key}:hidden`] === value) return;
  slot.cache[`${key}:hidden`] = value;
  node.hidden = hidden;
}

/** Põe o elemento no ponto projetado (coordenadas normalizadas), em porcentagem da tela. */
function place(slot: Slot, node: HTMLElement, key: string, ndc: THREE.Vector3): void {
  const left = `${(((ndc.x + 1) / 2) * 100).toFixed(2)}%`;
  const top = `${(((1 - ndc.y) / 2) * 100).toFixed(2)}%`;
  if (slot.cache[`${key}:left`] !== left) {
    slot.cache[`${key}:left`] = left;
    node.style.left = left;
  }
  if (slot.cache[`${key}:top`] !== top) {
    slot.cache[`${key}:top`] = top;
    node.style.top = top;
  }
}
