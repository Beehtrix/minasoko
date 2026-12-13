// Fonte de pincel (OFL), servida pelo próprio jogo: letras latinas com acento e os kanji
import '@fontsource/yuji-syuku/latin-400.css';
import '@fontsource/yuji-syuku/japanese-400.css';
import './game-menu.css';
import type { SettingsStore } from '../core/settings';
import { keyCommand, PadNavigator, ScreenStack, type NavCommand } from './menu-nav';
import type { GenerativeMusic } from '../core/generative-music';
import type { MenuSound, MenuSounds } from './menu-sounds';
import { HelpScreen } from './screens/help-screen';
import { InventoryScreen, type InventoryExtras } from './screens/inventory-screen';
import type { Inventory, ItemStack } from '../inventory/inventory';
import { ListScreen } from './screens/list-screen';
import { MapScreen, type MapProvider } from './screens/map-screen';
import { el, type MenuScreen } from './screens/screen';
import { CreditsScreen } from './screens/credits-screen';
import { SettingsScreen, type SaveDataActions } from './screens/settings-screen';
import { formatPlayTime } from './menu-format';
import { text } from './strings';

export type MenuMode = 'title' | 'paused';

/** O que o menu pede ao jogo. */
export interface MenuHost {
  /** Sair do título e começar um jogo novo (apaga o salvo, se houver). */
  play(): void;
  /** Há um jogo salvo para continuar. */
  hasSave(): boolean;
  /** Sair do título e continuar o jogo salvo. */
  continueGame(): void;
  /** Sair da pausa. */
  resume(): void;
  /** Da pausa de volta ao título. */
  toTitle(): void;
  /** O cabeçalho da pausa: tempo jogado (s) e o objetivo atual (null: nenhum agora). */
  status?: () => { playTime: number; objective: string | null };
  /** A aba Dados das configurações: exportar, importar e apagar o save. Sem isto, a aba não aparece. */
  data?: SaveDataActions;
  /** Reduzir movimento valendo agora (os créditos não rolam sozinhos). */
  reducedMotion?: () => boolean;
}

/**
 * O menu do jogo: um rolo de pergaminho (emakimono) que se desenrola sobre a cena.
 * Serve de menu de pausa e das telas de dentro (mapa, configurações, ajuda), que são
 * empilhadas e o "voltar" desempilha. Na tela de início o rolo fica guardado: o nome do
 * jogo e as opções vão soltos à esquerda, direto sobre a cena (o CSS troca o desenho).
 */
export class GameMenu {
  private readonly root = el('div', 'menu');
  private readonly heading = el('h2', 'menu-title');
  private readonly backButton = el('button', 'menu-back', '‹ Voltar');
  private readonly body = el('div', 'menu-body');
  private readonly hint = el('footer', 'menu-hint');
  private readonly sideKanji = el('div', 'side-kanji');
  /** O cabeçalho da pausa: tempo jogado e objetivo, refeitos a cada vez que ela abre. */
  private readonly pauseStatus = el('div', 'pause-status');

  private titleRoot: ListScreen;
  private readonly pauseRoot: ListScreen;
  private readonly stack: ScreenStack<MenuScreen>;
  private readonly pad = new PadNavigator();
  private mode: MenuMode = 'title';
  private open = false;
  private shownAt = 0;
  private touring = false;
  private busy = false;

  constructor(
    parent: HTMLElement,
    private readonly host: MenuHost,
    private readonly settings: SettingsStore,
    map: MapProvider,
    private readonly sounds: MenuSounds | null = null,
    private readonly music: GenerativeMusic | null = null,
    inventory: Inventory | null = null,
    /** Larga um item no chão, à frente da Nagi (a tela do inventário usa). */
    drop: ((stack: ItemStack) => boolean) | null = null,
    /** O que mais a tela do inventário mostra: a Nagi ao lado, as missões e as conquistas. */
    extras: InventoryExtras = {},
  ) {
    const settingsScreen = new SettingsScreen(settings, {
      data: host.data,
      // Com o jogo em andamento, o próximo save gravaria por cima do importado (ou do apagado)
      dataLocked: () => this.mode === 'paused',
      onDataChanged: () => this.refreshTitle(),
    });
    const creditsScreen = new CreditsScreen(() => host.reducedMotion?.() ?? false);
    const helpScreen = new HelpScreen(settings);
    const mapScreen = new MapScreen(map, (s) => this.sounds?.play(s));
    const inventoryScreen = inventory ? new InventoryScreen(inventory, settings, drop, extras) : null;
    inventoryScreen?.attach(() => {
      if (this.open && this.stack.top === inventoryScreen) this.render(false);
    });
    const c = text.confirmTitle;
    const confirm = new ListScreen(
      c.title,
      c.kanji,
      [
        { ...c.no, run: () => this.back() },
        { ...c.yes, run: () => this.host.toTitle() },
      ],
      c.message,
    );

    const n = text.confirmNewGame;
    const confirmNew = new ListScreen(
      n.title,
      n.kanji,
      [
        { ...n.no, run: () => this.back() },
        { ...n.yes, run: () => this.host.play() },
      ],
      n.message,
    );
    // A lista do título muda com o jogo salvo: montada de novo a cada vez que o título abre
    this.buildTitle = () =>
      new ListScreen(
        text.gameTitle,
        text.gameKanji,
        [
          ...(this.host.hasSave()
            ? [
                { ...text.title.continue, run: () => this.host.continueGame() },
                {
                  ...text.title.newGame,
                  run: () => {
                    confirmNew.setFocus(0);
                    this.push(confirmNew);
                  },
                },
              ]
            : [{ ...text.title.play, run: () => this.host.play() }]),
          { ...text.title.settings, run: () => this.push(settingsScreen) },
          { ...text.title.help, run: () => this.push(helpScreen) },
          { ...text.title.credits, run: () => this.push(creditsScreen) },
        ],
        '',
        text.hints.root,
      );
    this.titleRoot = this.buildTitle();
    this.pauseRoot = new ListScreen(text.pause.title, text.pause.kanji, [
      { ...text.pause.resume, run: () => this.host.resume() },
      { ...text.pause.map, run: () => this.push(mapScreen) },
      ...(inventoryScreen ? [{ ...text.pause.inventory, run: () => this.push(inventoryScreen) }] : []),
      { ...text.pause.settings, run: () => this.push(settingsScreen) },
      { ...text.pause.help, run: () => this.push(helpScreen) },
      {
        ...text.pause.toTitle,
        run: () => {
          confirm.setFocus(0);
          this.push(confirm);
        },
      },
    ]);
    if (host.status) this.pauseRoot.el.prepend(this.pauseStatus);
    this.mapScreen = mapScreen;
    this.inventoryScreen = inventoryScreen;
    this.stack = new ScreenStack<MenuScreen>(this.titleRoot);

    this.build(parent);
    // Texto maior: o CSS abre mais o rolo (a variável --text-scale vem do main, na raiz)
    const large = (): void => void (this.root.dataset.largeText = String(settings.value.access.textScale > 1));
    large();
    settings.subscribe(large);
    window.addEventListener('keydown', (e) => this.onKey(e));
  }

  private readonly mapScreen: MapScreen;
  private readonly inventoryScreen: InventoryScreen | null;
  private readonly buildTitle: () => ListScreen;

  get visible(): boolean {
    return this.open;
  }

  /** O menu está na tela raiz (a lista de opções), e não numa tela de dentro. */
  get atRoot(): boolean {
    return this.stack.depth === 1;
  }

  /**
   * A câmera da tela de início saiu passeando: as opções somem e o nome do jogo encolhe para o
   * canto. Enquanto isso o menu não obedece a tecla nenhuma: o primeiro gesto só traz ele de volta.
   */
  setTouring(on: boolean): void {
    if (on === this.touring) return;
    this.touring = on;
    this.root.dataset.tour = String(on);
  }

  /**
   * O jogo está trocando de tela por trás (o véu escurecendo para continuar ou voltar ao título):
   * o menu fica como está, mas não obedece a tecla, controle nem clique até acabar.
   */
  setBusy(on: boolean): void {
    this.busy = on;
    this.root.inert = on;
  }

  /** `at` abre a pausa já numa tela (a tecla do mapa, a do inventário). */
  show(mode: MenuMode, at?: 'map' | 'inventory'): void {
    this.mode = mode;
    this.open = true;
    this.shownAt = performance.now();
    if (mode === 'title') this.titleRoot = this.buildTitle();
    const root = mode === 'title' ? this.titleRoot : this.pauseRoot;
    root.setFocus(0);
    if (mode === 'paused') this.paintStatus();
    this.stack.reset(root);
    if (at === 'map') this.stack.push(this.mapScreen);
    if (at === 'inventory' && this.inventoryScreen) this.stack.push(this.inventoryScreen);
    this.pad.reset(currentPad());
    this.root.dataset.mode = mode;
    this.setTouring(false);
    this.root.classList.add('open');
    this.sounds?.play('open');
    this.music?.start();
    this.render();
  }

  hide(): void {
    if (!this.open) return;
    this.open = false;
    this.stack.top.close?.();
    this.root.classList.remove('open');
    this.sounds?.play('close');
    this.music?.stop();
  }

  /** Todo frame, com o menu aberto: lê o controle e agenda as próximas notas da música. */
  update(frameDt: number): void {
    if (!this.open) return;
    this.music?.update();
    this.stack.top.update?.(frameDt);
    for (const cmd of this.pad.poll(currentPad(), frameDt)) {
      // Um comando pode fechar o menu; o resto da fila morre com ele
      if (this.open && !this.touring && !this.busy) this.command(cmd);
    }
  }

  /** Tempo jogado e objetivo no alto da pausa. */
  private paintStatus(): void {
    const status = this.host.status?.();
    if (!status) return;
    const p = text.pause;
    const line = (label: string, value: string): HTMLElement => {
      const row = el('p', 'pause-status-line');
      row.append(el('span', 'pause-status-label', label), el('span', 'pause-status-value', value));
      return row;
    };
    this.pauseStatus.replaceChildren(line(p.playTime, formatPlayTime(status.playTime)), line(p.objective, status.objective ?? p.noObjective));
  }

  /**
   * O save mudou pela aba Dados (importado ou apagado): a lista do título troca entre "Jogar" e
   * "Continuar/Novo jogo" já, sem esperar o título abrir de novo. As telas de cima ficam onde estão.
   */
  private refreshTitle(): void {
    if (this.mode !== 'title') return;
    this.titleRoot = this.buildTitle();
    this.titleRoot.setFocus(0);
    this.stack.replaceRoot(this.titleRoot);
  }

  private command(cmd: NavCommand): void {
    if (cmd === 'close') {
      if (this.mode === 'paused') this.host.resume();
      return;
    }
    if (this.stack.top.command(cmd)) {
      this.sounds?.play(COMMAND_SOUND[cmd]);
      return;
    }
    if (cmd === 'back') this.back();
  }

  private push(screen: MenuScreen): void {
    this.stack.top.close?.();
    this.stack.push(screen);
    this.render();
  }

  private back(): void {
    const leaving = this.stack.top;
    if (this.stack.pop()) {
      this.sounds?.play('back');
      leaving.close?.();
      this.render();
    } else if (this.mode === 'paused') {
      this.host.resume();
    }
  }

  private onKey(e: KeyboardEvent): void {
    // A tecla que abriu o menu (ex.: Esc sem o mouse preso) não pode também fechá-lo
    if (!this.open || this.touring || this.busy || e.timeStamp <= this.shownAt) return;
    // Tecla segurada: só as direções repetem (andar pela lista); o resto vale uma vez por aperto,
    // senão segurar Esc abre e fecha o menu sem parar e segurar G larga a mochila inteira
    if (e.repeat && !isDirection(keyCommand(e.code, this.closeKeys()))) {
      e.preventDefault();
      return;
    }
    if (this.stack.top.rawKey?.(e)) {
      // Troca de tecla: aceita ou desiste soa como confirmar; tecla reservada, como recusa
      this.sounds?.play(this.root.querySelector('.settings-key.waiting') ? 'deny' : 'confirm');
      e.preventDefault();
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    // Tab anda pelas opções como as setas (o foco do navegador mostraria uma segunda seleção)
    if (e.code === 'Tab') {
      e.preventDefault();
      this.command(e.shiftKey ? 'up' : 'down');
      return;
    }
    const cmd = keyCommand(e.code, this.closeKeys());
    if (!cmd) return;
    e.preventDefault();
    this.command(cmd);
  }

  /** As teclas que fecham o menu: as de pausa, mapa e inventário escolhidas pelo jogador. */
  private closeKeys(): string[] {
    const { pause, map, inventory } = this.settings.value.bindings;
    return [pause, map, inventory];
  }

  /** Monta a moldura da tela de cima; `reopen` false só atualiza título e rodapé (a tela já está aberta). */
  private render(reopen = true): void {
    const screen = this.stack.top;
    const atRoot = this.stack.depth === 1;
    this.root.dataset.root = String(atRoot);
    this.root.dataset.layout = screen.layout ?? 'scroll';
    this.heading.textContent = screen.title;
    this.sideKanji.textContent = screen.kanji;
    this.backButton.hidden = atRoot;
    if (reopen) {
      this.body.replaceChildren(screen.el);
      screen.open?.();
    }
    // Depois de abrir: o rodapé pode depender do estado em que a tela abriu (a aba do inventário)
    this.hint.textContent = screen.hint;
  }

  private build(parent: HTMLElement): void {
    const paper = el('div', 'scroll-paper');
    const header = el('header', 'menu-header');
    this.backButton.type = 'button';
    this.backButton.addEventListener('click', () => this.back());
    // O selo com o nome em kanji acompanha o título grande da tela de início
    header.append(this.heading, el('span', 'seal seal-big menu-title-seal', text.gameKanji), this.backButton);
    const content = el('div', 'scroll-content');
    content.append(header, this.body, this.hint);
    const side = el('aside', 'scroll-side');
    side.append(this.sideKanji, el('div', 'seal seal-big', text.gameKanji));
    paper.append(content, side);

    const scroll = el('div', 'scroll');
    scroll.setAttribute('role', 'dialog');
    scroll.setAttribute('aria-modal', 'true');
    scroll.append(el('div', 'scroll-rod scroll-rod-left'), paper, el('div', 'scroll-rod scroll-rod-right'));
    this.root.append(el('div', 'menu-veil'), scroll);
    // Um botão clicado não deve guardar o foco do navegador: Enter e Espaço são do menu
    this.root.addEventListener('pointerup', () => (document.activeElement as HTMLElement | null)?.blur?.());
    // Sons do mouse: passar por cima de outra opção, clicar num botão, arrastar uma barra
    let hovered: Element | null = null;
    this.root.addEventListener('pointerover', (e) => {
      const target = (e.target as Element).closest('.menu-item, .settings-row, .settings-tab, .menu-back');
      if (target && target !== hovered) this.sounds?.play('move');
      hovered = target;
    });
    this.root.addEventListener('click', (e) => {
      // Se o clique fechou o menu, o som de fechar já basta
      if (this.open && (e.target as Element).closest('button:not(.menu-back)')) this.sounds?.play('confirm');
    });
    this.root.addEventListener('input', () => this.sounds?.play('adjust'));
    parent.append(this.root);
  }
}

const COMMAND_SOUND: Record<NavCommand, MenuSound> = {
  up: 'move',
  down: 'move',
  left: 'adjust',
  right: 'adjust',
  prev: 'move',
  next: 'move',
  confirm: 'confirm',
  back: 'back',
  close: 'close',
  drop: 'confirm',
  quick: 'confirm',
  split: 'confirm',
};

function isDirection(cmd: NavCommand | null): boolean {
  return cmd === 'up' || cmd === 'down' || cmd === 'left' || cmd === 'right';
}

function currentPad(): Gamepad | null {
  return navigator.getGamepads?.().find((p) => p && p.connected) ?? null;
}
