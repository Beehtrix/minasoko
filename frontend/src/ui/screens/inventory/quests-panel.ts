import type { QuestEntry } from '../../../story/quest-log';
import type { NavCommand } from '../../menu-nav';
import { text } from '../../strings';
import { el } from '../screen';

const t = text.inventory.quests;

/** De onde a aba tira as missões (o diário e o rumo da história, no main). */
export interface QuestSource {
  story(): QuestEntry[];
  village(): QuestEntry[];
}

/** O selo de cada estado: cumprida, da vez, aberta, escondida. */
const MARK: Record<QuestEntry['state'], string> = { done: '済', current: '今', open: '頼', unknown: '？' };

/**
 * A aba Missões do inventário: à esquerda, o rumo da história e os pedidos da vila; à direita, a
 * missão em foco. Cima e baixo escolhem (o mouse também).
 */
export class QuestsPanel {
  readonly el = el('div', 'inv-quests');
  private readonly list = el('div', 'inv-quest-list');
  private readonly detailTitle = el('h3', 'inv-info-name');
  private readonly detailState = el('p', 'inv-info-kind');
  private readonly detailText = el('p', 'inv-info-text');
  private entries: QuestEntry[] = [];
  private rows: HTMLElement[] = [];
  private focus = 0;

  constructor(private readonly source: QuestSource) {
    const detail = el('div', 'inv-info inv-quest-detail');
    detail.append(this.detailTitle, this.detailState, this.detailText);
    this.el.append(this.list, detail);
  }

  /** Abre a aba: a da vez em foco. */
  open(): void {
    this.paint();
    const current = this.entries.findIndex((e) => e.state === 'current' || e.state === 'open');
    this.setFocus(Math.max(0, current));
  }

  command(cmd: NavCommand): boolean {
    if (cmd !== 'up' && cmd !== 'down') return false;
    if (this.entries.length === 0) return true;
    this.setFocus((this.focus + (cmd === 'down' ? 1 : -1) + this.entries.length) % this.entries.length);
    return true;
  }

  private paint(): void {
    const story = this.source.story();
    const village = this.source.village();
    this.entries = [...story, ...village];
    this.rows = [];
    const sections: [string, QuestEntry[]][] = [
      [t.story, story],
      [t.village, village],
    ];
    const nodes: HTMLElement[] = [];
    for (const [heading, list] of sections) {
      if (list.length === 0) continue;
      nodes.push(el('h4', 'inv-quest-heading', heading));
      for (const entry of list) {
        const index = this.rows.length;
        const row = el('button', `inv-quest inv-quest-${entry.state}`);
        row.type = 'button';
        const mark = el('span', 'inv-quest-mark', MARK[entry.state]);
        const words = el('span', 'inv-quest-words');
        words.append(el('span', 'inv-quest-title', entry.title));
        if (entry.detail) words.append(el('span', 'inv-quest-detail-line', entry.detail));
        row.append(mark, words);
        row.addEventListener('pointerenter', () => this.setFocus(index));
        row.addEventListener('click', () => this.setFocus(index));
        this.rows.push(row);
        nodes.push(row);
      }
    }
    if (nodes.length === 0) nodes.push(el('p', 'inv-keys-empty', t.empty));
    this.list.replaceChildren(...nodes);
    this.focus = Math.min(this.focus, Math.max(0, this.entries.length - 1));
    this.paintFocus();
  }

  private setFocus(i: number): void {
    this.focus = i;
    this.paintFocus();
  }

  private paintFocus(): void {
    this.rows.forEach((r, i) => r.classList.toggle('focused', i === this.focus));
    this.rows[this.focus]?.scrollIntoView({ block: 'nearest' });
    const entry = this.entries[this.focus];
    if (!entry) {
      this.detailTitle.textContent = this.detailState.textContent = this.detailText.textContent = '';
      return;
    }
    this.detailTitle.textContent = entry.title;
    this.detailState.textContent = t.states[entry.state];
    if (entry.state === 'unknown') this.detailText.textContent = t.unknownNote;
    else this.detailText.textContent = entry.detail ? `${entry.kind === 'story' ? t.storyNote : t.villageNote}: ${entry.detail}` : '';
  }
}
