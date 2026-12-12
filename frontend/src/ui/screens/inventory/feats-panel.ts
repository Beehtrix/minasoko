import type { AchievementTracker, FeatView } from '../../../progress/achievements';
import type { NavCommand } from '../../menu-nav';
import { text } from '../../strings';
import { el } from '../screen';

const t = text.inventory.feats;
/** Selos por fileira na grade. */
const COLUMNS = 4;
const HIDDEN = '???';

/**
 * A aba Conquistas do inventário: uma grade de selos (vermelho, desbloqueada; apagado, ainda não;
 * "?", escondida) e, ao lado, a em foco com o andamento. As setas andam na grade.
 */
export class FeatsPanel {
  readonly el = el('div', 'inv-feats');
  private readonly count = el('p', 'inv-feats-count');
  private readonly grid = el('div', 'inv-feats-grid');
  private readonly name = el('h3', 'inv-info-name');
  private readonly state = el('p', 'inv-info-kind');
  private readonly description = el('p', 'inv-info-text');
  private readonly bar = el('div', 'inv-feat-bar');
  private readonly barFill = el('span', 'inv-feat-bar-fill');
  private readonly barText = el('span', 'inv-feat-bar-text');
  private views: FeatView[] = [];
  private cells: HTMLElement[] = [];
  private focus = 0;

  constructor(private readonly feats: AchievementTracker) {
    this.bar.append(this.barFill, this.barText);
    const side = el('div', 'inv-info inv-feat-detail');
    side.append(this.name, this.state, this.description, this.bar);
    const left = el('div', 'inv-feats-left');
    left.append(this.count, this.grid);
    this.el.append(left, side);
  }

  open(): void {
    this.paint();
  }

  command(cmd: NavCommand): boolean {
    const n = this.views.length;
    if (n === 0) return false;
    const row = Math.floor(this.focus / COLUMNS);
    const col = this.focus % COLUMNS;
    const rows = Math.ceil(n / COLUMNS);
    let next = this.focus;
    switch (cmd) {
      case 'left':
        next = this.focus === 0 ? n - 1 : this.focus - 1;
        break;
      case 'right':
        next = (this.focus + 1) % n;
        break;
      case 'up':
        next = ((row + rows - 1) % rows) * COLUMNS + col;
        break;
      case 'down':
        next = ((row + 1) % rows) * COLUMNS + col;
        break;
      default:
        return false;
    }
    this.setFocus(Math.min(next, n - 1));
    return true;
  }

  private paint(): void {
    this.views = this.feats.views();
    this.count.textContent = `${this.feats.unlockedCount}/${this.feats.total} ${t.count}`;
    this.cells = this.views.map((v, i) => {
      const secret = v.def.hidden && !v.unlocked;
      const cell = el('button', `inv-feat${v.unlocked ? ' unlocked' : ''}${secret ? ' secret' : ''}`);
      cell.type = 'button';
      cell.append(el('span', 'inv-feat-seal', secret ? '？' : v.def.kanji), el('span', 'inv-feat-name', secret ? HIDDEN : v.def.name));
      cell.addEventListener('pointerenter', () => this.setFocus(i));
      cell.addEventListener('click', () => this.setFocus(i));
      return cell;
    });
    this.grid.replaceChildren(...this.cells);
    this.focus = Math.min(this.focus, Math.max(0, this.views.length - 1));
    this.paintFocus();
  }

  private setFocus(i: number): void {
    this.focus = i;
    this.paintFocus();
  }

  private paintFocus(): void {
    this.cells.forEach((c, i) => c.classList.toggle('focused', i === this.focus));
    const v = this.views[this.focus];
    if (!v) return;
    const secret = v.def.hidden && !v.unlocked;
    this.name.textContent = secret ? HIDDEN : v.def.name;
    this.state.textContent = v.unlocked ? t.unlocked : t.locked;
    this.description.textContent = secret ? t.hiddenNote : v.def.description;
    // A barra só faz sentido com meta maior que 1 (3/5 lanternas); escondida, nada se revela
    this.bar.hidden = secret || v.goal <= 1;
    this.barFill.style.width = `${(100 * v.progress) / v.goal}%`;
    this.barText.textContent = `${t.progress}: ${v.progress}/${v.goal}`;
  }
}
