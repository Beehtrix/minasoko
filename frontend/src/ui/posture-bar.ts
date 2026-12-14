import './posture-bar.css';

/**
 * A postura da Nagi (player/guard.ts) na tela: um traço fino de tinta logo abaixo das pinceladas de
 * vida, que cresce do meio para as pontas a cada golpe bloqueado. Só aparece com postura; perto de
 * quebrar fica vermelho, e com a guarda quebrada pisca até ela se recompor.
 */
export const postureBarConfig = {
  /** A partir deste nível (0 a 1) o traço fica vermelho: mais um golpe e a guarda quebra. */
  danger: 0.7,
  /** Abaixo disto o traço já conta como vazio (some). */
  empty: 0.005,
};
const cfg = postureBarConfig;

/** Como o traço deve aparecer, com a postura em `level` (0 a 1) e a guarda quebrada ou não. */
export function postureLook(level: number, broken: boolean): { visible: boolean; danger: boolean; broken: boolean; fill: number } {
  const fill = broken ? 1 : Math.min(1, Math.max(0, level));
  return { visible: broken || fill > cfg.empty, danger: !broken && fill >= cfg.danger, broken, fill };
}

export class PostureBar {
  private readonly root = document.createElement('div');
  private readonly ink = document.createElement('span');
  private shown = -1;

  constructor(ui: HTMLElement) {
    this.root.className = 'posture';
    this.root.setAttribute('role', 'img');
    const ghost = document.createElement('span');
    ghost.className = 'posture-ghost';
    this.ink.className = 'posture-ink';
    this.root.append(ghost, this.ink);
    ui.append(this.root);
  }

  /** Todo quadro. `level` de 0 a 1 (`guard.postureLevel`); null esconde (fora do jogo). */
  update(level: number | null, broken = false): void {
    const look = level === null ? null : postureLook(level, broken);
    this.root.classList.toggle('visible', !!look?.visible);
    if (!look) return;
    this.root.classList.toggle('danger', look.danger);
    this.root.classList.toggle('broken', look.broken);
    // O CSS só muda quando o traço muda de verdade (meio por cento)
    const fill = Math.round(look.fill * 200) / 200;
    if (fill === this.shown) return;
    this.shown = fill;
    this.root.style.setProperty('--fill', String(fill));
    this.root.setAttribute('aria-label', broken ? 'Guarda quebrada' : `Postura: ${Math.round(fill * 100)}%`);
  }

  setVisible(on: boolean): void {
    this.root.hidden = !on;
  }
}
