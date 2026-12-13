import { paintItemIcon } from '../../inventory/item-art';
import type { SettingsStore } from '../../core/settings';
import { labelFor } from '../../data/bindings';
import { itemDef } from '../../data/items';
import { BACKPACK_SLOTS, HOTBAR_SLOTS, TOTAL_SLOTS, type Catalog, type Inventory, type ItemStack } from '../../inventory/inventory';
import type { NavCommand } from '../menu-nav';
import type { AchievementTracker } from '../../progress/achievements';
import type { NagiStage } from '../nagi-stage';
import { text } from '../strings';
import { FeatsPanel } from './inventory/feats-panel';
import { QuestsPanel, type QuestSource } from './inventory/quests-panel';
import { el, type MenuScreen } from './screen';
import './inventory-screen.css';

const t = text.inventory;
/** Quanto (px) a lista de itens-chave rola a cada ↑ ↓. */
const KEYS_SCROLL = 80;
type Tab = 'bag' | 'keys' | 'quests' | 'feats';
const TABS: readonly Tab[] = ['bag', 'keys', 'quests', 'feats'];
const HINTS: Record<Tab, string> = {
  bag: text.hints.inventory,
  keys: text.hints.inventoryKeys,
  quests: text.hints.inventoryQuests,
  feats: text.hints.inventoryFeats,
};

/** O que a aba de itens-chave diz sobre usar (o botão e o rodapé). */
const KEY_USE_TEXT = {
  use: 'Usar',
  hint: '↑ ↓ escolher · Enter usar · Q E abas · Esc voltar',
};

/**
 * O uso de um item-chave pela aba de itens-chave (eles não ficam na barra): a máscara kawauso, pôr e
 * tirar. O main liga ao `useKey` (inventory/item-use.ts).
 */
export interface KeyItemUse {
  /** O item-chave tem uso (item-use.ts, `hasUse`)? Sem uso, ele não ganha o botão. */
  usable(id: string): boolean;
  /** O nome do botão agora ("Pôr", "Tirar"); sem ele (ou null), "Usar". */
  label?(id: string): string | null;
  /** Dá para usar agora? Sem ele, sempre; não dando, o botão fica apagado. */
  ready?(id: string): boolean;
  /** Usa (Enter, A ou o clique no botão). */
  use(id: string): void;
}

/** O que mais a tela mostra, além da mochila: cada parte é opcional (sem ela, a aba some). */
export interface InventoryExtras {
  /** A Nagi de corpo inteiro, à esquerda. */
  stage?: NagiStage | null;
  quests?: QuestSource | null;
  feats?: AchievementTracker | null;
  /** Usar os itens-chave que têm uso, pela aba deles; sem isto, a aba só lista. */
  keyUse?: KeyItemUse | null;
}

/**
 * O foco na lista de itens-chave e o Usar (a parte da tela sem DOM, para testar): ↑ ↓ andam dando a
 * volta, e usar só chama o `KeyItemUse` com um item-chave que ela tem e que tem uso.
 */
export class KeyItemsFocus {
  private at = 0;

  constructor(
    private readonly inventory: Inventory,
    private readonly keyUse: KeyItemUse | null,
  ) {}

  /** A posição em foco na lista (sempre dentro dela). */
  get index(): number {
    return Math.min(this.at, Math.max(0, this.inventory.keyItems.length - 1));
  }

  /** O item-chave em foco, ou null com a lista vazia. */
  get current(): string | null {
    return this.inventory.keyItems[this.index] ?? null;
  }

  /** Algum item-chave da lista tem uso (o rodapé fala do Enter)? */
  get anyUsable(): boolean {
    return this.inventory.keyItems.some((id) => this.usable(id));
  }

  focus(index: number): void {
    this.at = Math.max(0, Math.min(index, this.inventory.keyItems.length - 1));
  }

  /** Anda o foco (dando a volta); devolve se mudou. */
  move(step: number): boolean {
    const n = this.inventory.keyItems.length;
    if (n <= 1 || step === 0) return false;
    this.at = (((this.index + Math.sign(step)) % n) + n) % n;
    return true;
  }

  usable(id: string): boolean {
    return !!this.keyUse?.usable(id);
  }

  ready(id: string): boolean {
    return this.usable(id) && (this.keyUse!.ready?.(id) ?? true);
  }

  label(id: string): string {
    return this.keyUse?.label?.(id) ?? KEY_USE_TEXT.use;
  }

  /** Usa o item-chave (o em foco, sem `id`); devolve se chamou o uso. */
  use(id: string | null = this.current): boolean {
    if (!id || !this.inventory.keyItems.includes(id) || !this.usable(id)) return false;
    this.keyUse!.use(id);
    return true;
  }
}
const COLUMNS = HOTBAR_SLOTS;
/** Fileiras na tela: as 3 da mochila e, embaixo, a barra. */
const ROWS = TOTAL_SLOTS / COLUMNS;

/** Posição na tela (da esquerda para a direita, de cima para baixo) → espaço do inventário. */
export function slotAt(cell: number): number {
  return cell < BACKPACK_SLOTS ? HOTBAR_SLOTS + cell : cell - BACKPACK_SLOTS;
}

/** Espaço do inventário → posição na tela. */
export function cellOf(slot: number): number {
  return slot < HOTBAR_SLOTS ? BACKPACK_SLOTS + slot : slot - HOTBAR_SLOTS;
}

/** Anda o foco na grade de 9 × 4, dando a volta nas bordas. */
export function moveCell(cell: number, cmd: 'up' | 'down' | 'left' | 'right'): number {
  const row = Math.floor(cell / COLUMNS);
  const col = cell % COLUMNS;
  switch (cmd) {
    case 'left':
      return row * COLUMNS + ((col + COLUMNS - 1) % COLUMNS);
    case 'right':
      return row * COLUMNS + ((col + 1) % COLUMNS);
    case 'up':
      return ((row + ROWS - 1) % ROWS) * COLUMNS + col;
    case 'down':
      return ((row + 1) % ROWS) * COLUMNS + col;
  }
}

/**
 * O inventário, de borda a borda da janela (um biombo de papel): à esquerda, a Nagi de corpo
 * inteiro, que se mexe à toa e responde ao que se faz; à direita, as abas. Na Mochila, as 3
 * fileiras de 9 e, embaixo, a barra de atalhos, com o item em foco ao lado; depois, os itens-chave,
 * as missões e as conquistas.
 *
 * - Mouse: clique pega e solta (junta ou troca), botão direito pega metade ou solta um, Shift+clique
 *   manda entre mochila e barra, e um número com o mouse em cima troca com aquele espaço da barra.
 * - Teclado e controle: setas movem, Enter (A) pega e solta, Shift+Enter (Y) manda entre mochila e
 *   barra; no controle, LT faz o do botão direito (metade, ou soltar um).
 * - Largar (G, X no controle, ou o botão ao lado): um do que está na mão ou, sem nada na mão, do
 *   espaço em foco; com Ctrl (ou Shift), a pilha toda. O item cai à frente da Nagi.
 * - Fechando, o que estava na mão volta para o inventário.
 * - Itens-chave: ↑ ↓ escolhem e Enter (A) usa o que tem uso (a máscara kawauso: pôr e tirar); com o
 *   mouse, o botão ao lado dele.
 */
export class InventoryScreen implements MenuScreen {
  readonly title = t.title;
  readonly kanji = t.kanji;
  readonly layout = 'full' as const;
  readonly el = el('div', 'inv');

  private readonly tabsEl = el('div', 'inv-tabs');
  private readonly tabButtons: HTMLButtonElement[] = [];
  private readonly bag = el('div', 'inv-bag');
  private readonly keysEl = el('div', 'inv-keys');
  private readonly cells: { root: HTMLButtonElement; icon: HTMLElement; count: HTMLElement }[] = [];
  private readonly infoName = el('h3', 'inv-info-name');
  private readonly infoKind = el('p', 'inv-info-kind');
  private readonly infoText = el('p', 'inv-info-text');
  private readonly infoPending = el('p', 'inv-info-pending', t.pending);
  /** As moedas, ao lado das abas. */
  private readonly purse = el('span', 'inv-purse');
  private readonly dropButton = el('button', 'inv-drop', t.drop);
  private readonly hand = el('div', 'inv-hand');
  private readonly tabs: readonly Tab[];
  private readonly stage: NagiStage | null;
  private readonly questsPanel: QuestsPanel | null;
  private readonly featsPanel: FeatsPanel | null;
  private readonly keyFocus: KeyItemsFocus;
  private refresh: () => void = () => {};
  private tab: Tab = 'bag';
  private focus = cellOf(0);
  private mouse: { x: number; y: number } | null = null;

  constructor(
    private readonly inventory: Inventory,
    private readonly settings: SettingsStore,
    /** Põe no chão, à frente da Nagi; false se não dá (fora do mundo aberto). Sem isto, não se larga. */
    private readonly drop: ((stack: ItemStack) => boolean) | null = null,
    extras: InventoryExtras = {},
    private readonly catalog: Catalog = itemDef,
  ) {
    this.stage = extras.stage ?? null;
    this.questsPanel = extras.quests ? new QuestsPanel(extras.quests) : null;
    this.featsPanel = extras.feats ? new FeatsPanel(extras.feats) : null;
    this.keyFocus = new KeyItemsFocus(inventory, extras.keyUse ?? null);
    this.tabs = TABS.filter((tab) => (tab === 'quests' ? !!this.questsPanel : tab === 'feats' ? !!this.featsPanel : true));
    this.tabs.forEach((tab) => {
      const b = el('button', 'inv-tab', t.tabs[tab]);
      b.type = 'button';
      b.addEventListener('click', () => this.selectTab(tab));
      this.tabButtons.push(b);
      this.tabsEl.append(b);
    });
    this.purse.title = t.mon;

    const grid = el('div', 'inv-grid');
    for (let cell = 0; cell < TOTAL_SLOTS; cell++) {
      const root = el('button', 'inv-slot');
      root.type = 'button';
      if (cell >= BACKPACK_SLOTS) root.classList.add('inv-hotbar');
      const icon = el('span', 'inv-icon');
      const count = el('span', 'inv-count');
      root.append(icon, count);
      if (cell >= BACKPACK_SLOTS) root.append(el('span', 'inv-key'));
      root.addEventListener('pointerenter', () => this.setFocus(cell));
      root.addEventListener('click', (e) => {
        this.setFocus(cell);
        if (e.shiftKey) this.inventory.quickMove(slotAt(cell));
        else this.take(() => this.inventory.click(slotAt(cell)));
      });
      root.addEventListener('contextmenu', (e) => {
        e.preventDefault();
        this.setFocus(cell);
        this.take(() => this.inventory.rightClick(slotAt(cell)));
      });
      grid.append(root);
      this.cells.push({ root, icon, count });
    }
    const info = el('div', 'inv-info');
    this.dropButton.type = 'button';
    this.dropButton.addEventListener('click', (e) => this.dropHere(e.ctrlKey || e.shiftKey));
    info.append(this.infoName, this.infoKind, this.infoText, this.infoPending, this.dropButton);
    this.bag.append(grid, info);

    this.hand.setAttribute('aria-hidden', 'true');
    // À esquerda a Nagi (com as moedas aos pés dela); à direita, as abas e o conteúdo
    const figure = el('div', 'inv-figure');
    if (this.stage) figure.append(this.stage.el);
    figure.append(this.purse);
    const main = el('div', 'inv-main');
    main.append(this.tabsEl, this.bag, this.keysEl);
    if (this.questsPanel) main.append(this.questsPanel.el);
    if (this.featsPanel) main.append(this.featsPanel.el);
    this.el.classList.toggle('with-stage', !!this.stage);
    this.el.append(figure, main, this.hand);
    this.el.addEventListener('pointermove', (e) => {
      const box = this.el.getBoundingClientRect();
      this.mouse = { x: e.clientX - box.left, y: e.clientY - box.top };
      this.placeHand();
    });
    this.el.addEventListener('pointerleave', () => {
      this.mouse = null;
      this.placeHand();
    });
    inventory.onChange(() => {
      if (this.el.isConnected) this.paint();
    });
  }

  /** O rodapé muda com a aba; o da mochila, com as teclas que o jogador escolheu. */
  get hint(): string {
    const b = this.settings.value.bindings;
    if (this.tab === 'keys' && this.keyFocus.anyUsable) return KEY_USE_TEXT.hint;
    return HINTS[this.tab].replace('{hotbar}', this.hotbarKeys()).replace('{drop}', labelFor(b.dropItem));
  }

  attach(refresh: () => void): void {
    this.refresh = refresh;
  }

  open(): void {
    this.tab = 'bag';
    this.focus = cellOf(this.inventory.selected);
    this.keyFocus.focus(0);
    this.mouse = null;
    this.paint();
    this.stage?.start();
  }

  close(): void {
    this.inventory.returnCursor();
    this.stage?.stop();
  }

  update(dt: number): void {
    this.stage?.update(dt);
    // Os botões dos itens-chave mudam com o tempo (a espera da máscara conta com a tela aberta)
    this.keysEl.querySelectorAll<HTMLButtonElement>('.inv-key-use').forEach((button) => {
      const id = button.dataset.item;
      if (!id) return;
      const label = this.keyFocus.label(id);
      if (button.textContent !== label) button.textContent = label;
      button.disabled = !this.keyFocus.ready(id);
    });
  }

  command(cmd: NavCommand): boolean {
    switch (cmd) {
      case 'prev':
      case 'next': {
        const i = this.tabs.indexOf(this.tab) + (cmd === 'next' ? 1 : -1);
        this.selectTab(this.tabs[(i + this.tabs.length) % this.tabs.length]);
        return true;
      }
      case 'up':
      case 'down':
      case 'left':
      case 'right':
        if (this.tab === 'quests') return this.questsPanel?.command(cmd) ?? false;
        if (this.tab === 'feats') return this.featsPanel?.command(cmd) ?? false;
        // Itens-chave: o foco anda na lista (e ela rola até ele); com um item só, a lista rola pelo
        // teclado e pelo controle, não só pela roda do mouse
        if (this.tab === 'keys') {
          if (cmd === 'left' || cmd === 'right') return false;
          if (this.keyFocus.move(cmd === 'down' ? 1 : -1)) {
            this.paintKeys();
            this.keysEl.querySelector('.inv-key-item.focused')?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
          } else this.keysEl.scrollBy({ top: cmd === 'down' ? KEYS_SCROLL : -KEYS_SCROLL, behavior: 'smooth' });
          return true;
        }
        if (this.tab !== 'bag') return false;
        this.mouse = null;
        this.setFocus(moveCell(this.focus, cmd));
        return true;
      case 'confirm':
        if (this.tab === 'keys') return this.useKey(this.keyFocus.current);
        if (this.tab !== 'bag') return false;
        this.take(() => this.inventory.click(slotAt(this.focus)));
        return true;
      case 'drop':
        if (this.tab !== 'bag' || !this.drop) return false;
        this.dropHere(false);
        return true;
      case 'quick':
        if (this.tab !== 'bag') return false;
        this.inventory.quickMove(slotAt(this.focus));
        return true;
      case 'split':
        if (this.tab !== 'bag') return false;
        this.take(() => this.inventory.rightClick(slotAt(this.focus)));
        return true;
    }
    return false;
  }

  /** Números trocam com a barra; Shift+Enter manda entre mochila e barra; Ctrl+largar, a pilha. */
  rawKey(e: KeyboardEvent): boolean {
    if (this.tab !== 'bag' || e.metaKey || e.altKey) return false;
    const b = this.settings.value.bindings;
    if (e.code === b.dropItem) {
      this.dropHere(e.ctrlKey || e.shiftKey);
      return true;
    }
    if (e.ctrlKey) return false;
    if ((e.code === 'Enter' || e.code === 'NumpadEnter') && e.shiftKey) {
      this.inventory.quickMove(slotAt(this.focus));
      return true;
    }
    const hotbar = [b.hotbar1, b.hotbar2, b.hotbar3, b.hotbar4, b.hotbar5, b.hotbar6, b.hotbar7, b.hotbar8, b.hotbar9].indexOf(e.code);
    if (hotbar < 0) return false;
    this.inventory.swapWithHotbar(slotAt(this.focus), hotbar);
    return true;
  }

  /** As teclas da barra, da primeira à última ("1–9"). */
  private hotbarKeys(between = '–'): string {
    const b = this.settings.value.bindings;
    return `${labelFor(b.hotbar1)}${between}${labelFor(b.hotbar9)}`;
  }

  /** Larga do que está na mão ou, sem nada na mão, do espaço em foco: um, ou tudo com `all`. */
  private dropHere(all: boolean): void {
    const drop = this.drop;
    if (!drop || this.tab !== 'bag') return;
    // A Nagi do palco larga junto (com o item na mão)
    const sink = (stack: ItemStack): boolean => {
      const ok = drop(stack);
      if (ok) this.stage?.react({ kind: 'drop', item: stack.id });
      return ok;
    };
    if (this.inventory.cursor) this.inventory.dropCursor(all, sink);
    else this.inventory.dropFromSlot(slotAt(this.focus), all, sink);
  }

  /** Usa um item-chave (Enter, A ou o botão) e redesenha a lista: o botão muda (Pôr ↔ Tirar). */
  private useKey(id: string | null): boolean {
    if (!id || !this.keyFocus.usable(id)) return false;
    this.keyFocus.use(id);
    this.paintKeys();
    this.refresh();
    return true;
  }

  /** Pega ou solta (`act`); se a mão estava vazia e agora leva algo, a Nagi do palco recebe o item. */
  private take(act: () => void): void {
    const before = this.inventory.cursor;
    act();
    const after = this.inventory.cursor;
    if (!before && after) this.stage?.react({ kind: 'take', item: after.id });
  }

  private selectTab(tab: Tab): void {
    if (tab === this.tab) return;
    this.tab = tab;
    if (tab === 'quests') {
      this.questsPanel?.open();
      this.stage?.react({ kind: 'quests' });
    }
    if (tab === 'feats') {
      this.featsPanel?.open();
      this.stage?.react({ kind: 'feats' });
    }
    this.paint();
    this.refresh();
  }

  private setFocus(cell: number): void {
    if (cell === this.focus) return;
    this.focus = cell;
    this.paintFocus();
  }

  private paint(): void {
    this.tabButtons.forEach((b, i) => {
      b.classList.toggle('active', this.tabs[i] === this.tab);
      b.setAttribute('aria-selected', String(this.tabs[i] === this.tab));
    });
    this.bag.hidden = this.tab !== 'bag';
    this.keysEl.hidden = this.tab !== 'keys';
    if (this.questsPanel) this.questsPanel.el.hidden = this.tab !== 'quests';
    if (this.featsPanel) this.featsPanel.el.hidden = this.tab !== 'feats';
    if (this.tab === 'keys') this.paintKeys();
    this.purse.textContent = `文 ${this.inventory.mon}`;
    this.purse.setAttribute('aria-label', `${this.inventory.mon} ${t.mon}`);
    const b = this.settings.value.bindings;
    const keys = [b.hotbar1, b.hotbar2, b.hotbar3, b.hotbar4, b.hotbar5, b.hotbar6, b.hotbar7, b.hotbar8, b.hotbar9];
    this.cells.forEach((c, cell) => {
      const slot = slotAt(cell);
      const stack = this.inventory.slots[slot];
      const def = stack ? this.catalog(stack.id) : undefined;
      paintItemIcon(c.icon, def?.id ?? null, def?.icon ?? '');
      c.count.textContent = stack && stack.count > 1 ? String(stack.count) : '';
      c.root.classList.toggle('filled', !!def);
      c.root.classList.toggle('selected', slot === this.inventory.selected);
      c.root.setAttribute('aria-label', def ? `${def.name}${stack!.count > 1 ? ` ×${stack!.count}` : ''}` : t.emptySlot);
      const key = c.root.querySelector('.inv-key');
      if (key) key.textContent = labelFor(keys[slot]);
    });
    this.paintFocus();
  }

  private paintFocus(): void {
    this.cells.forEach((c, cell) => c.root.classList.toggle('focused', cell === this.focus));
    // O item em foco (ou, com algo na mão, o da mão) aparece ao lado
    const stack = this.inventory.cursor ?? this.inventory.slots[slotAt(this.focus)];
    const def = stack ? this.catalog(stack.id) : undefined;
    if (def) {
      this.infoName.textContent = def.name;
      this.infoKind.textContent = `${t.kinds[def.kind]}${stack!.count > 1 ? ` · ${stack!.count}` : ''}${this.inventory.cursor ? ` · ${t.inHand}` : ''}`;
      this.infoText.textContent = def.description;
      this.infoPending.hidden = !def.pending;
    } else {
      this.infoPending.hidden = true;
      this.infoName.textContent = this.inventory.slots.every((s) => !s) ? t.emptyBag : '';
      this.infoKind.textContent = '';
      this.infoText.textContent = this.inventory.slots.every((s) => !s) ? t.emptyBagNote.replace('{hotbar}', this.hotbarKeys(' a ')) : '';
    }
    // O botão de largar só aparece com algo para largar
    const droppable = !!this.drop && !!def;
    this.dropButton.hidden = !droppable;
    if (droppable) {
      const key = labelFor(this.settings.value.bindings.dropItem);
      this.dropButton.textContent = `${t.drop} (${key})`;
      this.dropButton.title = (stack?.count ?? 0) > 1 ? `Ctrl+${key}: ${t.dropAll.toLowerCase()}` : '';
    }
    this.placeHand();
  }

  /** A pilha na mão acompanha o mouse; no teclado e no controle, fica sobre o espaço em foco. */
  private placeHand(): void {
    const stack = this.inventory.cursor;
    const def = stack ? this.catalog(stack.id) : undefined;
    this.hand.hidden = !def || this.tab !== 'bag';
    if (!def) return;
    paintItemIcon(this.hand, def.id, def.icon);
    this.hand.dataset.count = stack!.count > 1 ? String(stack!.count) : '';
    let at = this.mouse;
    if (!at) {
      const cell = this.cells[this.focus].root.getBoundingClientRect();
      const box = this.el.getBoundingClientRect();
      at = { x: cell.left - box.left + cell.width * 0.7, y: cell.top - box.top + cell.height * 0.3 };
    }
    this.hand.style.transform = `translate(${at.x}px, ${at.y}px)`;
  }

  private paintKeys(): void {
    const items = this.inventory.keyItems.map((id) => this.catalog(id)).filter((d) => !!d);
    if (items.length === 0) {
      this.keysEl.replaceChildren(el('p', 'inv-keys-empty', t.noKeys));
      return;
    }
    const list = el('ul', 'inv-keys-list');
    // O foco só aparece quando há o que usar (sem isso, a lista é só para ler)
    const focused = this.keyFocus.anyUsable ? this.keyFocus.current : null;
    items.forEach((def, i) => {
      const li = el('li', 'inv-key-item');
      const text = el('div', 'inv-key-text');
      text.append(el('strong', '', def.name), el('span', '', def.description));
      if (def.pending) text.append(el('span', 'inv-info-pending', t.pending));
      const icon = el('span', 'inv-icon');
      paintItemIcon(icon, def.id, def.icon);
      li.append(icon, text);
      const index = this.inventory.keyItems.indexOf(def.id);
      if (focused) {
        li.classList.toggle('focused', def.id === focused);
        // O foco acompanha o mouse
        li.addEventListener('pointerenter', () => {
          if (this.keyFocus.index === index) return;
          this.keyFocus.focus(index);
          this.keysEl.querySelectorAll('.inv-key-item').forEach((node, k) => node.classList.toggle('focused', k === i));
        });
      }
      // Item-chave com uso: o botão (Pôr, Tirar...)
      if (this.keyFocus.usable(def.id)) {
        li.classList.add('usable');
        const button = el('button', 'inv-key-use', this.keyFocus.label(def.id));
        button.type = 'button';
        button.dataset.item = def.id;
        button.disabled = !this.keyFocus.ready(def.id);
        button.addEventListener('click', () => {
          this.keyFocus.focus(index);
          this.useKey(def.id);
        });
        li.append(button);
      }
      list.append(li);
    });
    this.keysEl.replaceChildren(list);
  }
}
