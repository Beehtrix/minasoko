import { resolveGraphics } from '../../core/quality';
import { QUALITY_MODES, REDUCE_MOTION, SETTINGS_RANGE, TEXT_SCALES, TEXT_SPEEDS, createDefaults, type GrassDensity, type QualityMode, type ReduceMotion, type Settings, type SettingsSection, type SettingsStore, type ShadowQuality, type TextSpeed } from '../../core/settings';
import { canBind, labelFor, rebind, visibleActions, type BindAction } from '../../data/bindings';
import { devToolsAllowed } from '../../core/dev-tools';
import { saveFileName } from '../menu-format';
import { FocusList, type NavCommand } from '../menu-nav';
import { actionLabels, text } from '../strings';
import { el, type MenuScreen } from './screen';

const t = text.settings;
/** As abas, na ordem da faixa. "Dados" só aparece quando o jogo entrega as ações dela. */
export const SETTINGS_TABS = ['graphics', 'camera', 'audio', 'access', 'bindings', 'data'] as const;
type Tab = (typeof SETTINGS_TABS)[number];

/** As opções de texto: guardadas em `audio` (saves antigos), mostradas na aba de acessibilidade. */
export const TEXT_OPTIONS = ['subtitles', 'hints', 'textSpeed', 'autoAdvance'] as const;
/** Os volumes: o que a aba Áudio mostra e o "Restaurar padrão" dela devolve. */
export const VOLUMES = ['master', 'music', 'sfx', 'ambience', 'voice'] as const;

/** O que a aba Dados pede ao jogo (main.ts liga ao save, core/save-game.ts). */
export interface SaveDataActions {
  /** O jogo salvo em JSON, ou '' se não há. */
  exportSave(): string;
  /** Grava o save lido de um arquivo; false se o arquivo não serve. */
  importSave(text: string): boolean;
  /** Apaga o save, as conquistas e as dicas vistas. */
  clearAll(): void;
}

export interface SettingsScreenOptions {
  data?: SaveDataActions;
  /** Com o jogo em andamento importar e apagar ficam travados (o próximo save gravaria por cima). */
  dataLocked?: () => boolean;
  /** O save mudou (importado ou apagado): o título refaz "Continuar"/"Jogar". */
  onDataChanged?: () => void;
}

/** Só os campos de `keys` de um objeto (o "Restaurar padrão" de uma aba que divide a seção com outra). */
export function pick<T extends object, K extends keyof T>(source: T, keys: readonly K[]): Pick<T, K> {
  const out = {} as Pick<T, K>;
  for (const k of keys) out[k] = source[k];
  return out;
}

/** Uma linha da tela: sabe se desenhar, reagir a ← → e Enter, e se atualizar quando o valor muda. */
interface Row {
  readonly el: HTMLElement;
  adjust?(direction: -1 | 1): void;
  confirm?(): void;
  sync(): void;
}

const percent = (v: number): string => `${Math.round(v * 100)}%`;
const times = (v: number): string => `${v.toFixed(2).replace('.', ',')}×`;
const degrees = (v: number): string => `${Math.round(v)}°`;

/**
 * Configurações em abas. O foco 0 é a faixa de abas (← → troca de aba); os demais são
 * as linhas da aba. Toda mudança vai direto para a loja, que salva e avisa o jogo.
 */
export class SettingsScreen implements MenuScreen {
  readonly title = t.title;
  readonly kanji = t.kanji;
  readonly hint = text.hints.settings;
  readonly el = el('div', 'settings');

  private readonly tabBar = el('div', 'settings-tabs');
  private readonly body = el('div', 'settings-body');
  private readonly tabButtons: HTMLButtonElement[] = [];
  private readonly focus = new FocusList(1);
  private readonly tabs: readonly Tab[];
  private tab: Tab = 'graphics';
  private rows: Row[] = [];
  /** Ação esperando uma tecla nova, ou null. */
  private capturing: BindAction | null = null;
  private notice = '';
  /** Aba Dados: o recado do que acabou de acontecer (exportado, importado, recusado). */
  private readonly dataStatus = el('p', 'settings-note settings-status');
  /** "Apagar todos os dados" já pedido uma vez: o próximo confirmar apaga. */
  private armed = false;
  private clearRow: Row | null = null;
  private readonly fileInput = el('input', 'settings-file');

  constructor(
    private readonly store: SettingsStore,
    private readonly opts: SettingsScreenOptions = {},
  ) {
    this.tabs = SETTINGS_TABS.filter((tab) => tab !== 'data' || !!opts.data);
    this.tabs.forEach((tab) => {
      const button = el('button', 'settings-tab', t.tabs[tab]);
      button.type = 'button';
      button.addEventListener('click', () => {
        this.focus.set(0);
        this.selectTab(tab);
      });
      this.tabButtons.push(button);
      this.tabBar.append(button);
    });
    // O seletor de arquivo do "Importar": escondido, aberto pelo clique (ou Enter) na linha
    this.fileInput.type = 'file';
    this.fileInput.accept = '.json,application/json';
    this.fileInput.hidden = true;
    this.fileInput.tabIndex = -1;
    this.fileInput.addEventListener('change', () => void this.readImport());
    this.el.append(this.tabBar, this.body, this.fileInput);
    this.build();
    store.subscribe(() => this.rows.forEach((r) => r.sync()));
  }

  open(): void {
    this.capturing = null;
    this.notice = '';
    this.armed = false;
    this.dataStatus.textContent = '';
    this.focus.set(0);
    this.build();
  }

  close(): void {
    this.capturing = null;
    this.armed = false;
  }

  command(cmd: NavCommand): boolean {
    // Esperando a tecla nova: o controle não anda pela lista (a tecla iria para a linha errada) e
    // B desiste da troca, em vez de sair da tela
    if (this.capturing) {
      if (cmd === 'back') {
        this.capturing = null;
        this.notice = '';
        this.rows.forEach((r) => r.sync());
      }
      return true;
    }
    switch (cmd) {
      case 'up':
      case 'down':
        this.focus.move(cmd === 'up' ? -1 : 1);
        this.paint();
        return true;
      case 'prev':
      case 'next':
        this.stepTab(cmd === 'prev' ? -1 : 1);
        return true;
      case 'left':
      case 'right': {
        const direction = cmd === 'left' ? -1 : 1;
        if (this.focus.index === 0) this.stepTab(direction);
        else this.rows[this.focus.index - 1]?.adjust?.(direction);
        return true;
      }
      case 'confirm':
        this.rows[this.focus.index - 1]?.confirm?.();
        return true;
    }
    return false;
  }

  /** Durante a troca de tecla, a próxima tecla apertada é a resposta (Esc desiste). */
  rawKey(e: KeyboardEvent): boolean {
    const action = this.capturing;
    if (!action) return false;
    if (e.code === 'Escape') {
      this.capturing = null;
      this.notice = '';
    } else if (!canBind(e.code)) {
      this.notice = t.reservedKey;
    } else {
      this.capturing = null;
      this.notice = '';
      this.store.update('bindings', rebind(this.store.value.bindings, action, e.code));
    }
    this.rows.forEach((r) => r.sync());
    return true;
  }

  private stepTab(direction: number): void {
    const tabs = this.tabs;
    const i = (tabs.indexOf(this.tab) + direction + tabs.length) % tabs.length;
    // As abas têm linhas diferentes: o foco volta para a faixa de abas
    this.focus.set(0);
    this.selectTab(tabs[i]);
  }

  private selectTab(tab: Tab): void {
    if (tab === this.tab) return this.paint();
    this.tab = tab;
    this.capturing = null;
    this.notice = '';
    this.armed = false;
    this.dataStatus.textContent = '';
    this.build();
  }

  private build(): void {
    this.clearRow = null;
    this.rows = this.rowsFor(this.tab);
    this.body.replaceChildren(...this.rows.map((r) => r.el));
    if (this.tab === 'data') {
      if (this.opts.dataLocked?.()) this.body.prepend(el('p', 'settings-note', t.dataLocked));
      this.body.append(this.dataStatus);
    }
    const note = NOTES[this.tab];
    if (note) this.body.prepend(el('p', 'settings-note', note));
    this.focus.resize(this.rows.length + 1);
    this.rows.forEach((row, i) => row.el.addEventListener('pointermove', () => this.setFocus(i + 1)));
    this.rows.forEach((r) => r.sync());
    this.paint();
  }

  private setFocus(index: number): void {
    if (index === this.focus.index || this.capturing) return;
    this.focus.set(index);
    this.paint(false);
  }

  private paint(scroll = true): void {
    // Saiu da linha de apagar sem confirmar: o pedido cai (confirmar só vale logo em seguida)
    if (this.armed && this.rows[this.focus.index - 1] !== this.clearRow) {
      this.armed = false;
      this.dataStatus.textContent = '';
      this.clearRow?.sync();
    }
    this.tabButtons.forEach((b, i) => {
      b.classList.toggle('selected', this.tabs[i] === this.tab);
      b.classList.toggle('focused', this.tabs[i] === this.tab && this.focus.index === 0);
    });
    this.rows.forEach((row, i) => {
      const focused = i + 1 === this.focus.index;
      row.el.classList.toggle('focused', focused);
      if (focused && scroll) row.el.scrollIntoView({ block: 'nearest' });
    });
    if (this.focus.index === 0 && scroll) this.body.scrollTop = 0;
  }

  private rowsFor(tab: Tab): Row[] {
    switch (tab) {
      case 'graphics':
        return [
          this.choice<QualityMode>(
            t.quality,
            QUALITY_MODES,
            // No automático, entre parênteses, o nível em que o jogo está agora
            (v) => (v === 'auto' ? `${t.qualityOptions.auto} (${t.qualityOptions[this.store.value.graphics.autoLevel ?? 'high']})` : t.qualityOptions[v]),
            (s) => s.graphics.quality,
            (v) => this.store.update('graphics', { quality: v }),
          ),
          // As quatro opções mostram o que está valendo; mexer em uma passa para a personalizada
          this.range('graphics', 'resolution', t.resolution, times, {
            read: () => resolveGraphics(this.store.value.graphics).resolution,
            write: (v) => this.customize({ resolution: v }),
          }),
          this.choice<ShadowQuality>(
            t.shadows,
            ['off', 'low', 'high'],
            (v) => t.shadowOptions[v],
            (s) => resolveGraphics(s.graphics).shadows,
            (v) => this.customize({ shadows: v }),
          ),
          this.choice<GrassDensity>(
            t.grass,
            ['off', 'low', 'high'],
            (v) => t.grassOptions[v],
            (s) => resolveGraphics(s.graphics).grass,
            (v) => this.customize({ grass: v }),
          ),
          this.range('graphics', 'viewDistance', t.viewDistance, percent, {
            read: () => resolveGraphics(this.store.value.graphics).viewDistance,
            write: (v) => this.customize({ viewDistance: v }),
          }),
          this.choice<boolean>(
            t.showFps,
            [false, true],
            (v) => (v ? t.yes : t.no),
            (s) => s.graphics.showFps,
            (v) => this.store.update('graphics', { showFps: v }),
          ),
          this.action(t.restore, () => this.store.reset('graphics')),
        ];
      case 'camera':
        return [
          this.range('camera', 'mouseSensitivity', t.mouseSensitivity, times),
          this.range('camera', 'stickSensitivity', t.stickSensitivity, times),
          this.choice<boolean>(
            t.invertY,
            [false, true],
            (v) => (v ? t.yes : t.no),
            (s) => s.camera.invertY,
            (v) => this.store.update('camera', { invertY: v }),
          ),
          this.range('camera', 'fov', t.fov, degrees),
          this.action(t.restore, () => this.store.reset('camera')),
        ];
      case 'audio': {
        // Só os volumes; as opções de texto foram para a aba de acessibilidade
        const restore = (): void => this.store.update('audio', pick(createDefaults().audio, VOLUMES));
        return [
          this.range('audio', 'master', t.master, percent),
          this.range('audio', 'music', t.music, percent),
          this.range('audio', 'sfx', t.sfx, percent),
          this.range('audio', 'ambience', t.ambience, percent),
          this.range('audio', 'voice', t.voice, percent),
          this.action(t.restore, restore),
        ];
      }
      case 'access': {
        const restore = (): void => {
          this.store.reset('access');
          this.store.update('audio', pick(createDefaults().audio, TEXT_OPTIONS));
        };
        return [
          this.choice<boolean>(
            t.subtitles,
            [false, true],
            (v) => (v ? t.yes : t.no),
            (s) => s.audio.subtitles,
            (v) => this.store.update('audio', { subtitles: v }),
          ),
          this.choice<boolean>(
            t.hints,
            [false, true],
            (v) => (v ? t.yes : t.no),
            (s) => s.audio.hints,
            (v) => this.store.update('audio', { hints: v }),
          ),
          this.choice<TextSpeed>(
            t.textSpeed,
            TEXT_SPEEDS,
            (v) => t.textSpeedOptions[v],
            (s) => s.audio.textSpeed,
            (v) => this.store.update('audio', { textSpeed: v }),
          ),
          this.choice<boolean>(
            t.autoAdvance,
            [false, true],
            (v) => (v ? t.yes : t.no),
            (s) => s.audio.autoAdvance,
            (v) => this.store.update('audio', { autoAdvance: v }),
          ),
          this.choice<number>(
            t.textScale,
            TEXT_SCALES,
            percent,
            (s) => s.access.textScale,
            (v) => this.store.update('access', { textScale: v }),
          ),
          this.range('access', 'shake', t.shake, percent),
          this.choice<ReduceMotion>(
            t.reduceMotion,
            REDUCE_MOTION,
            (v) => t.reduceMotionOptions[v],
            (s) => s.access.reduceMotion,
            (v) => this.store.update('access', { reduceMotion: v }),
          ),
          this.action(t.restore, restore),
        ];
      }
      case 'data':
        return this.dataRows();
      case 'bindings':
        return [...visibleActions(devToolsAllowed()).map((a) => this.binding(a)), this.action(t.restore, () => this.store.reset('bindings'))];
    }
  }

  /** Exportar sempre; importar e apagar só fora do jogo em andamento. */
  private dataRows(): Row[] {
    const data = this.opts.data;
    if (!data) return [];
    const rows = [this.action(t.exportSave, () => this.exportFile(data))];
    if (this.opts.dataLocked?.()) return rows;
    rows.push(this.action(t.importSave, () => this.fileInput.click()));
    const clear = this.action(
      () => (this.armed ? t.clearConfirm : t.clearData),
      () => {
        if (!this.armed) {
          this.armed = true;
          this.dataStatus.textContent = t.clearAsk;
        } else {
          this.armed = false;
          data.clearAll();
          this.dataStatus.textContent = t.cleared;
          this.opts.onDataChanged?.();
        }
        clear.sync();
      },
    );
    clear.el.classList.add('settings-row-danger');
    this.clearRow = clear;
    rows.push(clear);
    return rows;
  }

  /** Baixa o save como arquivo .json (um link de download criado e clicado na hora). */
  private exportFile(data: SaveDataActions): void {
    const json = data.exportSave();
    if (!json) {
      this.dataStatus.textContent = t.nothingToExport;
      return;
    }
    const url = URL.createObjectURL(new Blob([json], { type: 'application/json' }));
    const link = el('a');
    link.href = url;
    link.download = saveFileName(new Date());
    link.click();
    // O navegador já pegou o arquivo; o endereço temporário pode sair
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    this.dataStatus.textContent = t.exported;
  }

  private async readImport(): Promise<void> {
    const file = this.fileInput.files?.[0];
    // Limpo já: escolher o mesmo arquivo de novo dispara outro "change"
    this.fileInput.value = '';
    if (!file || !this.opts.data) return;
    let ok = false;
    try {
      ok = this.opts.data.importSave(await file.text());
    } catch {
      ok = false;
    }
    this.dataStatus.textContent = ok ? t.imported : t.importFailed;
    if (ok) this.opts.onDataChanged?.();
  }

  /** Ajuste à mão de uma opção gráfica: parte do que estava valendo e passa para a personalizada. */
  private customize(patch: Partial<Settings['graphics']>): void {
    const g = this.store.value.graphics;
    if (g.quality === 'custom') return this.store.update('graphics', patch);
    const { resolution, shadows, grass, viewDistance } = resolveGraphics(g);
    this.store.update('graphics', { resolution, shadows, grass, viewDistance, ...patch, quality: 'custom' });
  }

  private frame(label: string, control: HTMLElement, value?: HTMLElement): HTMLDivElement {
    const row = el('div', 'settings-row');
    row.append(el('span', 'settings-label', label), control);
    if (value) row.append(value);
    return row;
  }

  private range<S extends 'graphics' | 'camera' | 'audio' | 'access'>(
    section: S,
    key: keyof (typeof SETTINGS_RANGE)[S] & keyof Settings[S] & string,
    label: string,
    format: (v: number) => string,
    /** Para a opção que não é lida e gravada direto na loja. */
    via?: { read(): number; write(v: number): void },
  ): Row {
    const [min, max, step] = SETTINGS_RANGE[section][key] as unknown as readonly [number, number, number];
    const read = via?.read ?? ((): number => this.store.value[section][key] as number);
    const write = via?.write ?? ((v: number): void => this.store.update(section as SettingsSection, { [key]: v }));
    const input = el('input', 'settings-range');
    input.type = 'range';
    input.min = String(min);
    input.max = String(max);
    input.step = String(step);
    input.tabIndex = -1;
    input.setAttribute('aria-label', label);
    input.addEventListener('input', () => write(Number(input.value)));
    const value = el('span', 'settings-value');
    return {
      el: this.frame(label, input, value),
      // Passos de teclado maiores que o do mouse: 20 toques atravessam a barra
      adjust: (d) => write(Number((Math.round((read() + d * Math.max(step, (max - min) / 20)) / step) * step).toFixed(4))),
      sync: () => {
        const v = read();
        input.value = String(v);
        input.style.setProperty('--fill', `${((v - min) / (max - min)) * 100}%`);
        value.textContent = format(v);
      },
    };
  }

  private choice<T>(
    label: string,
    options: readonly T[],
    name: (v: T) => string,
    read: (s: Settings) => T,
    write: (v: T) => void,
  ): Row {
    const button = el('button', 'settings-choice');
    button.type = 'button';
    button.tabIndex = -1;
    const step = (d: number): void => {
      const i = options.indexOf(read(this.store.value));
      write(options[(i + d + options.length) % options.length]);
    };
    button.addEventListener('click', () => step(1));
    return {
      el: this.frame(label, button),
      adjust: step,
      confirm: () => step(1),
      sync: () => (button.textContent = `‹ ${name(read(this.store.value))} ›`),
    };
  }

  private binding(action: BindAction): Row {
    const key = el('button', 'settings-key');
    key.type = 'button';
    key.tabIndex = -1;
    const start = (): void => {
      this.capturing = action;
      this.notice = '';
      this.rows.forEach((r) => r.sync());
    };
    key.addEventListener('click', (e) => {
      // O clique não deve chegar como "tecla" a ninguém; só começa a captura
      e.stopPropagation();
      this.setFocus(this.rows.findIndex((r) => r.el === row) + 1);
      start();
    });
    const row = this.frame(actionLabels[action], key);
    return {
      el: row,
      confirm: start,
      sync: () => {
        const waiting = this.capturing === action;
        key.textContent = waiting ? this.notice || t.pressKey : labelFor(this.store.value.bindings[action]);
        key.classList.toggle('waiting', waiting);
      },
    };
  }

  /** Um botão numa linha só; `label` como função muda com o estado (o apagar que pede confirmação). */
  private action(label: string | (() => string), run: () => void): Row {
    const name = typeof label === 'function' ? label : (): string => label;
    const button = el('button', 'settings-action', name());
    button.type = 'button';
    button.tabIndex = -1;
    const row = el('div', 'settings-row settings-row-action');
    button.addEventListener('click', () => {
      // O clique também põe o foco na linha (senão o pedido de confirmação cairia no paint)
      this.setFocus(this.rows.findIndex((r) => r.el === row) + 1);
      run();
    });
    row.append(button);
    return { el: row, confirm: run, sync: () => (button.textContent = name()) };
  }
}

/** A nota no alto de cada aba (vazia: nenhuma). */
const NOTES: Record<Tab, string> = {
  graphics: t.graphicsNote,
  camera: '',
  audio: '',
  access: t.accessNote,
  bindings: t.bindingsNote,
  data: t.dataNote,
};
