import type { DialogueFlags } from './flags';
import type { Choice, Conversation, LineStep, Step } from './types';

/** O que mudou: a fala terminou de aparecer, entrou outra, chegou uma escolha, acabou; ou nada. */
export type DialogueStep = 'reveal' | 'line' | 'choice' | 'end' | 'none';

/** Pausa a mais (em letras) depois de cada pontuação: a vírgula respira, o ponto para. */
const PAUSE: Record<string, number> = { ',': 4, ';': 5, ':': 5, '—': 4, '.': 9, '!': 9, '?': 9, '…': 12 };
/** Voltas máximas de saltos sem chegar numa fala ou escolha: mais que isso é um laço no roteiro. */
const MAX_HOPS = 1000;

/** O texto que a caixa mostra de uma fala: as palavras, ou só a ação entre colchetes (o Mogu). */
export function lineText(line: LineStep): string {
  return line.text ?? (line.act ? `[${line.act}]` : '');
}

/** Quanto tempo (s) uma fala completa fica na tela antes do avanço automático. */
export function autoWait(line: LineStep): number {
  return 1.1 + 0.035 * lineText(line).length;
}

/**
 * Onde a conversa está: a fala na tela, quantas letras dela já saíram e a escolha, se houver.
 * Só a lógica, sem tela (como o StoryDirector): quem desenha consulta e chama `type`, `advance`,
 * `move` e `choose`. Rótulos, saltos e marcas (`DialogueFlags`) resolvem sozinhos.
 */
export class DialogueDirector {
  private readonly labels = new Map<string, number>();
  private pc = 0;
  private current: LineStep | null = null;
  private options: readonly Choice[] | null = null;
  private chars: string[] = [];
  /** Custo (em letras) para cada letra aparecer: 1, mais a pausa da pontuação anterior. */
  private costs: number[] = [];
  private count = 0;
  private clock = 0;
  private finished = false;
  /** Há quanto tempo (s) a fala está completa. */
  rest = 0;
  /** A opção destacada da escolha. */
  selected = 0;

  constructor(
    readonly conversation: Conversation,
    private readonly flags: DialogueFlags,
  ) {
    conversation.steps.forEach((step, i) => {
      if ('label' in step) this.labels.set(step.label, i);
    });
    this.run(0);
  }

  /** A fala na tela (fica durante a escolha: é a pergunta). */
  get line(): LineStep | null {
    return this.current;
  }

  /** As opções da escolha, ou null se não há escolha agora. */
  get choices(): readonly Choice[] | null {
    return this.options;
  }

  /** O texto inteiro da fala e quantas letras dele já apareceram. */
  get text(): string {
    return this.chars.join('');
  }

  get shown(): number {
    return this.count;
  }

  /** As letras que já apareceram. */
  get said(): string {
    return this.chars.slice(0, this.count).join('');
  }

  get complete(): boolean {
    return this.count >= this.chars.length;
  }

  get done(): boolean {
    return this.finished;
  }

  /**
   * Escreve a fala: `cps` letras por segundo (Infinity: tudo de uma vez). Devolve quantas letras
   * novas apareceram neste passo (para a voz do texto).
   */
  type(dt: number, cps: number): number {
    if (!this.current || this.finished) return 0;
    if (this.complete) {
      this.rest += dt;
      return 0;
    }
    if (!Number.isFinite(cps)) return this.reveal();
    this.clock += dt * cps;
    let n = 0;
    while (this.count < this.chars.length && this.clock >= this.costs[this.count]) {
      this.clock -= this.costs[this.count];
      this.count++;
      n++;
    }
    return n;
  }

  /**
   * O botão de continuar: com a fala ainda saindo, ela aparece inteira; completa, vem a próxima.
   * Numa escolha não faz nada (quem decide é `choose`).
   */
  advance(): DialogueStep {
    if (this.finished) return 'end';
    if (this.options) return 'none';
    if (!this.complete) {
      this.reveal();
      return 'reveal';
    }
    return this.run(this.pc + 1);
  }

  /** Muda a opção destacada (dá a volta nas pontas). */
  move(delta: number): void {
    if (!this.options?.length) return;
    const n = this.options.length;
    this.selected = (((this.selected + delta) % n) + n) % n;
  }

  /** Escolhe a opção `index` (sem ela, a destacada): marca, salta e segue. */
  choose(index = this.selected): DialogueStep {
    const options = this.options;
    if (!options || index < 0 || index >= options.length) return 'none';
    const pick = options[index];
    if (pick.set) this.flags.add(pick.set);
    this.options = null;
    return this.run(pick.goto ? this.target(pick.goto) : this.pc + 1);
  }

  private reveal(): number {
    const n = this.chars.length - this.count;
    this.count = this.chars.length;
    return n;
  }

  private target(label: string): number {
    const at = this.labels.get(label);
    if (at === undefined) throw new Error(`Conversa "${this.conversation.id}": rótulo "${label}" não existe`);
    return at;
  }

  /** Anda pelo roteiro a partir de `from` até parar numa fala, numa escolha ou no fim. */
  private run(from: number): DialogueStep {
    const steps = this.conversation.steps;
    let i = from;
    for (let hops = 0; hops < MAX_HOPS; hops++) {
      const step: Step | undefined = steps[i];
      if (!step || 'end' in step) return this.finish();
      this.pc = i;
      if ('who' in step) {
        this.show(step);
        return 'line';
      }
      if ('choose' in step) {
        const options = step.choose.filter((c) => !c.if || this.flags.test(c.if));
        if (!options.length) {
          i++;
          continue;
        }
        this.options = options;
        this.selected = 0;
        // A pergunta fica inteira na tela enquanto ela escolhe
        this.reveal();
        return 'choice';
      }
      if ('set' in step) {
        this.flags.add(step.set);
        i++;
      } else if ('if' in step) {
        i = this.flags.test(step.if) ? this.target(step.goto) : i + 1;
      } else if ('goto' in step) {
        i = this.target(step.goto);
      } else {
        i++; // rótulo
      }
    }
    throw new Error(`Conversa "${this.conversation.id}": laço sem fala`);
  }

  private show(line: LineStep): void {
    this.current = line;
    this.chars = Array.from(lineText(line));
    this.costs = this.chars.map((_, i) => {
      if (i === 0) return 1;
      const prev = this.chars[i - 1];
      // Só pausa a pontuação que fecha a palavra ("3.5" e "..." no meio seguem corridos)
      const closes = this.chars[i] === ' ';
      return 1 + (closes ? (PAUSE[prev] ?? 0) : 0);
    });
    this.count = 0;
    this.clock = 1; // a primeira letra sai já no primeiro passo
    this.rest = 0;
  }

  private finish(): DialogueStep {
    this.finished = true;
    this.current = null;
    this.options = null;
    return 'end';
  }
}
