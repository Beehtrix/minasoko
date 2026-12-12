import { paintItemIcon } from '../inventory/item-art';
import { HOTBAR_SLOTS, type Catalog, type Inventory } from '../inventory/inventory';
import { itemDef } from '../data/items';
import './hotbar.css';

/**
 * A barra de atalhos, no centro de baixo da tela, como no Minecraft: 9 espaços com a tecla de cada
 * um, o item (por enquanto, um kanji a pincel) e quantos há. O escolhido ganha a moldura do selo
 * vermelho, e o nome do item aparece acima por um instante quando a escolha muda. Discreta quando
 * nada muda; acende ao trocar, guardar ou gastar.
 */
export const hotbarConfig = {
  /** Depois de uma mudança, quanto tempo (s) a barra fica acesa antes de voltar a discreta. */
  linger: 3,
  /** Quanto tempo (s) o nome do item fica na tela. */
  nameFor: 1.8,
  calm: 0.6,
  lit: 1,
};
const cfg = hotbarConfig;

export interface HotbarCell {
  /** O item do espaço (para o ícone desenhado), ou null. */
  id: string | null;
  /** O kanji, enquanto o item não tem ícone. */
  icon: string;
  /** Quantos há; vazio não mostra número, e um só também não. */
  count: string;
  name: string;
  selected: boolean;
}

/** O que cada espaço da barra mostra. */
export function hotbarView(inventory: Inventory, catalog: Catalog = itemDef): HotbarCell[] {
  return inventory.slots.slice(0, HOTBAR_SLOTS).map((stack, i) => {
    const def = stack ? catalog(stack.id) : undefined;
    return {
      id: def?.id ?? null,
      icon: def?.icon ?? '',
      count: stack && stack.count > 1 ? String(stack.count) : '',
      name: def?.name ?? '',
      selected: i === inventory.selected,
    };
  });
}

export class Hotbar {
  private readonly root = document.createElement('div');
  private readonly row = document.createElement('div');
  private readonly name = document.createElement('div');
  private readonly cells: { root: HTMLElement; key: HTMLElement; icon: HTMLElement; count: HTMLElement }[] = [];
  private dirty = true;
  private since = 99;
  private nameLeft = 0;
  /** Um aviso (item ganho) no lugar do nome, por quanto tempo ainda. */
  private noticeLeft = 0;
  private lastSelected = -1;
  private lastName = '';
  private keys = '';

  constructor(
    ui: HTMLElement,
    private readonly inventory: Inventory,
    private readonly catalog: Catalog = itemDef,
  ) {
    this.root.className = 'hotbar';
    this.row.className = 'hotbar-row';
    this.row.setAttribute('role', 'list');
    this.name.className = 'hotbar-name';
    this.name.setAttribute('aria-live', 'polite');
    for (let i = 0; i < HOTBAR_SLOTS; i++) {
      const root = document.createElement('div');
      root.className = 'hotbar-slot';
      root.setAttribute('role', 'listitem');
      const key = document.createElement('span');
      key.className = 'hotbar-key';
      const icon = document.createElement('span');
      icon.className = 'hotbar-icon';
      const count = document.createElement('span');
      count.className = 'hotbar-count';
      root.append(icon, count, key);
      this.row.append(root);
      this.cells.push({ root, key, icon, count });
    }
    this.root.append(this.name, this.row);
    ui.append(this.root);
    inventory.onChange(() => (this.dirty = true));
  }

  /** Todo quadro. `keys`: o nome da tecla de cada espaço (as do jogador, ou nada no controle). */
  update(dt: number, visible: boolean, keys: readonly string[]): void {
    this.root.classList.toggle('visible', visible);
    if (!visible) return;
    const keyText = keys.join('|');
    if (keyText !== this.keys) {
      this.keys = keyText;
      this.cells.forEach((c, i) => (c.key.textContent = keys[i] ?? ''));
    }
    if (this.dirty) {
      this.dirty = false;
      this.since = 0;
      this.paint();
    } else this.since += dt;
    this.nameLeft = Math.max(0, this.nameLeft - dt);
    this.noticeLeft = Math.max(0, this.noticeLeft - dt);
    this.name.classList.toggle('shown', this.noticeLeft > 0 || (this.nameLeft > 0 && this.lastName !== ''));
    this.root.style.opacity = String(this.since < cfg.linger ? cfg.lit : cfg.calm);
  }

  /** Mostra um aviso no lugar do nome do item (ex.: "+1 Onigiri"), e a barra acende. */
  notify(text: string): void {
    this.name.textContent = text;
    this.noticeLeft = cfg.nameFor + 0.6;
    this.nameLeft = 0;
    this.since = 0;
  }

  /** O item escolhido não pôde ser usado agora: a barra dá um tranco. */
  refuse(): void {
    const cell = this.cells[this.inventory.selected]?.root;
    if (!cell) return;
    cell.classList.remove('refused');
    void cell.offsetWidth;
    cell.classList.add('refused');
    this.since = 0;
  }

  setVisible(on: boolean): void {
    this.root.hidden = !on;
  }

  private paint(): void {
    const view = hotbarView(this.inventory, this.catalog);
    view.forEach((cell, i) => {
      const c = this.cells[i];
      paintItemIcon(c.icon, cell.id, cell.icon);
      c.count.textContent = cell.count;
      c.root.classList.toggle('selected', cell.selected);
      c.root.classList.toggle('filled', cell.icon !== '');
      c.root.setAttribute('aria-label', cell.name ? `${i + 1}: ${cell.name}${cell.count ? ` ×${cell.count}` : ''}` : `${i + 1}: vazio`);
      c.root.setAttribute('aria-current', String(cell.selected));
    });
    // Trocou de espaço (ou o item do espaço mudou): o nome aparece acima
    const chosen = view[this.inventory.selected];
    if (this.inventory.selected !== this.lastSelected || chosen.name !== this.lastName) {
      const moved = this.inventory.selected !== this.lastSelected;
      const first = this.lastSelected < 0;
      this.lastSelected = this.inventory.selected;
      this.lastName = chosen.name;
      // Um aviso na tela só sai se o jogador trocou de espaço
      if (this.noticeLeft > 0 && !moved) return;
      this.noticeLeft = 0;
      if (chosen.name && !first) this.nameLeft = cfg.nameFor;
      this.name.textContent = chosen.name;
    }
  }
}
