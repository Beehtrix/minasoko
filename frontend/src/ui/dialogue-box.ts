import './dialogue-box.css';
import { DialogueDirector, autoWait, type DialogueStep } from '../dialogue/dialogue-director';
import type { DialogueFlags } from '../dialogue/flags';
import { portrait } from '../dialogue/portraits';
import { SPEAKERS, type SpeakerId } from '../dialogue/speakers';
import type { TalkVoice } from '../dialogue/talk-voice';
import type { Conversation, LineStep } from '../dialogue/types';

export interface DialogueBoxOptions {
  text: { label: string; next: string; hold: string; choose: string };
  /** Virar a fala e escolher (o MenuSounds serve). */
  sounds: { play(sound: 'move' | 'confirm'): void };
  voice: TalkVoice;
  /** Letras por segundo e avanço automático, das configurações (lidos a cada fala). */
  pace: () => { cps: number; auto: boolean };
  /** A tecla de interagir (`KeyboardEvent.code`): também continua a conversa. */
  interactCode: () => string;
  /** A tecla de pausa (`KeyboardEvent.code`). */
  pauseCode: () => string;
  /** O nome da tecla (ou botão) de continuar, para a dica. */
  nextKey: () => string;
  reducedMotion?: boolean;
  /** Uma fala entrou: o gesto e o som de quem fala acontecem no mundo. */
  onLine?: (line: LineStep) => void;
  /** Pausa pedida no meio da conversa (Start do controle ou a tecla de pausa). */
  onPause?: () => void;
}

/** Tempo mínimo entre dois avanços (ms): um clique duplo não engole uma fala. */
const ADVANCE_GAP = 200;
/** Segurando o botão de continuar por isto (s), as letras correm `HOLD_SPEED` vezes mais rápido. */
const HOLD_AFTER = 0.3;
const HOLD_SPEED = 4;
/** Inclinação do analógico que conta como um passo na escolha. */
const STICK_STEP = 0.6;

const ADVANCE_KEYS = new Set(['Enter', 'NumpadEnter', 'Space']);
const UP_KEYS = new Set(['ArrowUp', 'KeyW']);
const DOWN_KEYS = new Set(['ArrowDown', 'KeyS']);

/** Um lado da tela: o retrato (com a ação entre colchetes ao lado) de quem está ali. */
class PortraitSlot {
  readonly root = document.createElement('div');
  private readonly face = document.createElement('img');
  private readonly act = document.createElement('span');
  who: SpeakerId | null = null;

  constructor(private readonly side: 'left' | 'right') {
    this.root.className = `talk-portrait ${side}`;
    this.face.className = 'talk-face';
    this.face.alt = '';
    this.face.draggable = false;
    this.act.className = 'talk-act';
    this.root.append(this.face, this.act);
  }

  show(who: SpeakerId, mood: LineStep['mood']): void {
    this.who = who;
    const { src, flip } = portrait(who, mood, this.side);
    if (this.face.getAttribute('src') !== src) this.face.src = src;
    this.root.classList.toggle('flip', flip);
  }

  set speaking(on: boolean) {
    this.root.classList.toggle('speaking', on);
  }

  /** A ação ("acena"), ou null para tirar. */
  set action(act: string | null) {
    this.act.textContent = act ? `[${act}]` : '';
    this.act.classList.toggle('visible', !!act);
  }
}

/**
 * A caixa das conversas: os dois retratos nas laterais (quem fala aceso, quem escuta apagado),
 * a caixa de papel com o nome num selo e as letras entrando, e a escolha numa lista acima dela.
 * Enter, Espaço, a tecla de interagir, o clique e o A do controle continuam; segurar acelera as
 * letras. Na escolha: ↑ ↓ (ou W S, a roda, o direcional), os números escolhem direto.
 * `play()` resolve quando a conversa acabou e a caixa saiu da tela.
 */
export class DialogueBox {
  private readonly root = document.createElement('div');
  private readonly slots = { left: new PortraitSlot('left'), right: new PortraitSlot('right') };
  private readonly box = document.createElement('div');
  private readonly name = document.createElement('div');
  private readonly seal = document.createElement('span');
  private readonly nameText = document.createElement('span');
  private readonly textEl = document.createElement('p');
  private readonly said = document.createElement('span');
  private readonly unsaid = document.createElement('span');
  private readonly next = document.createElement('span');
  private readonly hint = document.createElement('span');
  private readonly choicesEl = document.createElement('ol');
  private readonly reader = document.createElement('span');
  private director: DialogueDirector | null = null;
  private resolve: (() => void) | null = null;
  private closing = false;
  private shown = true;
  private lastAdvance = 0;
  private readonly heldKeys = new Set<string>();
  private mouseHeld = false;
  private held = 0;
  private padHeld = true;
  private padStep = 0;
  private renderedSaid = -1;

  constructor(
    ui: HTMLElement,
    private readonly opts: DialogueBoxOptions,
  ) {
    this.root.className = 'talk';
    this.root.setAttribute('role', 'dialog');
    this.root.setAttribute('aria-label', opts.text.label);
    this.root.hidden = true;

    this.seal.className = 'talk-seal';
    this.seal.setAttribute('aria-hidden', 'true');
    this.nameText.className = 'talk-name-text';
    this.name.className = 'talk-name';
    this.name.append(this.seal, this.nameText);
    this.said.className = 'talk-said';
    // O resto da fala ocupa o lugar desde já (invisível): as palavras não pulam de linha ao entrar
    this.unsaid.className = 'talk-unsaid';
    this.unsaid.setAttribute('aria-hidden', 'true');
    this.textEl.className = 'talk-text';
    this.textEl.setAttribute('aria-hidden', 'true');
    this.textEl.append(this.said, this.unsaid);
    this.next.className = 'talk-next';
    this.next.setAttribute('aria-hidden', 'true');
    this.hint.className = 'talk-hint';
    this.hint.setAttribute('aria-hidden', 'true');
    // Quem usa leitor de tela ouve a fala inteira de uma vez, não letra por letra
    this.reader.className = 'talk-reader';
    this.reader.setAttribute('aria-live', 'polite');
    this.box.className = 'talk-box';
    this.box.append(this.name, this.textEl, this.next, this.hint, this.reader);
    this.choicesEl.className = 'talk-choices';

    this.root.append(this.slots.left.root, this.slots.right.root, this.choicesEl, this.box);
    ui.append(this.root);

    window.addEventListener('keydown', this.onKeyDown);
    window.addEventListener('keyup', (e) => this.heldKeys.delete(e.code));
    window.addEventListener('blur', () => {
      this.heldKeys.clear();
      this.mouseHeld = false;
    });
    window.addEventListener('mousedown', this.onMouseDown);
    window.addEventListener('mouseup', () => (this.mouseHeld = false));
    window.addEventListener('wheel', this.onWheel, { passive: true });
  }

  /** Há uma conversa em andamento (mesmo com a caixa escondida pela pausa). */
  get active(): boolean {
    return this.resolve !== null;
  }

  /** Começa `conversation`. A promessa resolve quando ela terminou e a caixa saiu da tela. */
  play(conversation: Conversation, flags: DialogueFlags): Promise<void> {
    if (this.resolve) return Promise.resolve();
    this.director = new DialogueDirector(conversation, flags);
    this.closing = false;
    this.lastAdvance = performance.now();
    this.padHeld = true;
    this.heldKeys.clear();
    this.held = 0;
    const [left, right] = conversation.cast;
    this.slots.left.show(left, 'neutral');
    this.slots.right.show(right, 'neutral');
    this.slots.left.action = this.slots.right.action = null;
    this.root.hidden = false;
    this.root.classList.toggle('away', !this.shown);
    const promise = new Promise<void>((resolve) => (this.resolve = resolve));
    this.render(this.director.done ? 'end' : this.director.choices ? 'choice' : 'line');
    requestAnimationFrame(() => this.root.classList.add('showing'));
    return promise;
  }

  /** Encerra já, sem esperar o fim (o jogo saiu para o título). */
  stop(): void {
    if (!this.resolve) return;
    this.director = null;
    this.close(true);
  }

  /** A caixa some durante a pausa e volta com a conversa onde estava. */
  setVisible(on: boolean): void {
    this.shown = on;
    this.root.classList.toggle('away', !on);
    if (!on) {
      this.heldKeys.clear();
      this.mouseHeld = false;
    } else {
      // O botão que fechou o menu não vale como "continuar"
      this.padHeld = true;
      this.lastAdvance = performance.now();
    }
  }

  /** Todo quadro: as letras, a voz, o avanço automático e o controle. */
  update(dt: number): void {
    const d = this.director;
    if (!d || !this.resolve || this.closing || !this.shown) return;
    this.pollPad();
    const holding = this.heldKeys.size > 0 || this.mouseHeld || this.padHeld;
    this.held = holding ? this.held + dt : 0;
    const pace = this.opts.pace();
    const typed = d.type(dt, pace.cps * (this.held > HOLD_AFTER ? HOLD_SPEED : 1));
    if (typed > 0 && d.line) this.opts.voice.typed(SPEAKERS[d.line.who].voice, d.said, typed);
    this.renderText();
    if (pace.auto && d.line && d.complete && !d.choices && d.rest > autoWait(d.line)) this.step(d.advance());
  }

  private advance(): void {
    const d = this.director;
    if (!d || this.closing || !this.shown) return;
    const now = performance.now();
    if (now - this.lastAdvance < ADVANCE_GAP) return;
    this.lastAdvance = now;
    if (d.choices) return void this.step(d.choose());
    this.step(d.advance());
  }

  private choose(index: number): void {
    const d = this.director;
    if (!d?.choices || this.closing || !this.shown || index >= d.choices.length) return;
    this.lastAdvance = performance.now();
    this.step(d.choose(index));
  }

  private move(delta: number): void {
    const d = this.director;
    if (!d?.choices || this.closing || !this.shown) return;
    d.move(delta);
    this.opts.sounds.play('move');
    this.renderChoices();
  }

  private step(step: DialogueStep): void {
    if (step === 'none') return;
    if (step === 'reveal') return this.renderText();
    if (step !== 'end') this.opts.sounds.play(step === 'choice' ? 'move' : 'confirm');
    this.render(step);
  }

  private render(step: DialogueStep): void {
    const d = this.director;
    if (!d || step === 'end') return this.close(false);
    const line = d.line;
    if (step === 'line' && line) {
      const speaker = SPEAKERS[line.who];
      const side = this.slots.left.who === line.who ? 'left' : 'right';
      const slot = this.slots[side];
      const other = this.slots[side === 'left' ? 'right' : 'left'];
      slot.show(line.who, line.mood);
      slot.speaking = true;
      other.speaking = false;
      // A ação vai ao lado do retrato quando há palavras; sem elas, a ação é a própria fala
      slot.action = line.text && line.act ? line.act : null;
      other.action = null;
      this.box.dataset.side = side;
      this.seal.textContent = speaker.kanji;
      this.nameText.textContent = speaker.name;
      this.textEl.classList.toggle('acting', !line.text);
      this.reader.textContent = `${speaker.name}: ${d.text}`;
      this.opts.voice.reset();
      this.renderedSaid = -1;
      this.opts.onLine?.(line);
    }
    this.renderText();
    this.renderChoices();
  }

  private renderText(): void {
    const d = this.director;
    if (!d) return;
    if (this.renderedSaid !== d.shown) {
      this.renderedSaid = d.shown;
      const said = d.said;
      this.said.textContent = said;
      this.unsaid.textContent = d.text.slice(said.length);
    }
    const waiting = d.complete && !d.choices;
    this.next.classList.toggle('visible', waiting);
    const key = this.opts.nextKey();
    this.hint.textContent = d.choices ? this.opts.text.choose.replace('{key}', key) : `${this.opts.text.next.replace('{key}', key)} · ${this.opts.text.hold}`;
  }

  private renderChoices(): void {
    const d = this.director;
    const choices = d?.choices ?? null;
    this.root.classList.toggle('choosing', !!choices);
    if (!choices) {
      if (this.choicesEl.childElementCount) this.choicesEl.replaceChildren();
      return;
    }
    if (this.choicesEl.childElementCount !== choices.length) {
      this.choicesEl.replaceChildren(
        ...choices.map((c, i) => {
          const li = document.createElement('li');
          const button = document.createElement('button');
          button.type = 'button';
          button.className = 'talk-choice';
          button.tabIndex = -1;
          const n = document.createElement('span');
          n.className = 'talk-choice-n';
          n.textContent = String(i + 1);
          const words = document.createElement('span');
          words.textContent = c.text;
          button.append(n, words);
          button.addEventListener('click', () => this.choose(i));
          button.addEventListener('mouseenter', () => {
            if (!this.director?.choices || this.director.selected === i) return;
            this.director.selected = i;
            this.opts.sounds.play('move');
            this.renderChoices();
          });
          li.append(button);
          return li;
        }),
      );
    }
    [...this.choicesEl.querySelectorAll('.talk-choice')].forEach((b, i) => {
      b.classList.toggle('selected', i === d!.selected);
      b.setAttribute('aria-current', i === d!.selected ? 'true' : 'false');
    });
  }

  private close(now: boolean): void {
    this.closing = true;
    this.root.classList.remove('showing', 'choosing');
    const resolve = this.resolve;
    const done = (): void => {
      this.root.hidden = true;
      this.choicesEl.replaceChildren();
      this.slots.left.root.classList.remove('speaking');
      this.slots.right.root.classList.remove('speaking');
      this.director = null;
      this.resolve = null;
      resolve?.();
    };
    if (now) done();
    else setTimeout(done, this.opts.reducedMotion ? 120 : 320);
  }

  private get listening(): boolean {
    return !!this.director && !!this.resolve && !this.closing && this.shown;
  }

  private readonly onKeyDown = (e: KeyboardEvent): void => {
    if (!this.listening) return;
    if (e.code === this.opts.pauseCode() && !e.repeat) {
      e.preventDefault();
      return this.opts.onPause?.();
    }
    const advances = ADVANCE_KEYS.has(e.code) || e.code === this.opts.interactCode();
    if (advances) {
      e.preventDefault();
      this.heldKeys.add(e.code);
      if (!e.repeat) this.advance();
      return;
    }
    if (e.repeat && !this.director?.choices) return;
    if (UP_KEYS.has(e.code)) this.move(-1);
    else if (DOWN_KEYS.has(e.code)) this.move(1);
    else if (/^Digit[1-9]$/.test(e.code) || /^Numpad[1-9]$/.test(e.code)) this.choose(Number(e.code.slice(-1)) - 1);
    else return;
    e.preventDefault();
  };

  private readonly onMouseDown = (e: MouseEvent): void => {
    if (!this.listening || e.button !== 0) return;
    // O clique numa opção é dela (o click do botão)
    if (e.target instanceof Node && this.choicesEl.contains(e.target)) return;
    this.mouseHeld = true;
    this.advance();
  };

  private readonly onWheel = (e: WheelEvent): void => {
    if (!this.listening || !this.director?.choices || e.deltaY === 0) return;
    this.move(Math.sign(e.deltaY));
  };

  /** Controle: A continua e escolhe; o direcional ou o analógico mudam a opção; Start pausa. */
  private pollPad(): void {
    const pad = navigator.getGamepads?.().find((p) => p && p.connected);
    if (!pad) {
      this.padHeld = false;
      return;
    }
    const next = !!pad.buttons[0]?.pressed;
    const start = !!pad.buttons[9]?.pressed;
    if (!this.padHeld) {
      if (start) return void this.opts.onPause?.();
      if (next) this.advance();
    }
    this.padHeld = next || start;
    const y = pad.axes[1] ?? 0;
    const dir = pad.buttons[12]?.pressed || y < -STICK_STEP ? -1 : pad.buttons[13]?.pressed || y > STICK_STEP ? 1 : 0;
    if (dir !== this.padStep && dir !== 0) this.move(dir);
    this.padStep = dir;
  }
}
