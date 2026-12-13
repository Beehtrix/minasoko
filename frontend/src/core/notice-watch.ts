import type { Awareness } from '../enemies/enemy-ai';
import type { NoticeKind } from './game-sounds';

/** O que o vigia lê de um inimigo (o `Enemy` serve; os testes usam imitações). */
export interface WatchedEnemy {
  readonly kind: { readonly id: NoticeKind };
  readonly alive: boolean;
  readonly position: { readonly x: number; readonly z: number };
  readonly brain: { readonly awareness: Awareness };
}

/** Um inimigo que acabou de notar: quem, e se é a suspeita ("?") ou o alerta ("!"). */
export interface Notice {
  enemy: WatchedEnemy;
  level: 'suspect' | 'alert';
}

/** Os números do vigia. */
export const noticeWatchConfig = {
  /** Um mesmo inimigo não repete o som antes disto (s): a suspeita que vai e volta não vira matraca. */
  repeat: 2.5,
  /** Um alerta logo depois de outro alerta dele espera isto (s). */
  repeatAlert: 1,
  /** Só conta para a música de luta quem está em alerta até esta distância da Nagi (m). */
  combatRange: 45,
  /** A música de luta segura isto (s) depois do último alerta antes de começar a sair. */
  hold: 3,
};
const cfg = noticeWatchConfig;

/**
 * Qual som a mudança de atenção pede: entrar na suspeita (vindo da ronda ou da volta ao posto) é o
 * "?"; entrar no alerta, de onde for, é o "!". O resto (procurar, voltar) não soa.
 */
export function noticeFor(before: Awareness, after: Awareness): 'suspect' | 'alert' | null {
  if (before === after) return null;
  if (after === 'alert') return 'alert';
  if (after === 'suspicious' && (before === 'patrol' || before === 'return')) return 'suspect';
  return null;
}

/**
 * Vigia a atenção dos inimigos a cada quadro (a mesma que as marcas acima da cabeça mostram,
 * ui/enemy-marks.ts): devolve quem acabou de notar a Nagi, para o som de suspeita e de alerta, e
 * diz se há luta agora (alguém em alerta por perto, com uma folga depois), para a música.
 */
export class NoticeWatch {
  private last = new WeakMap<WatchedEnemy, Awareness>();
  private lastSound = new WeakMap<WatchedEnemy, { time: number; level: 'suspect' | 'alert' }>();
  private time = 0;
  private lastAlert = -Infinity;

  /** Há luta (para a camada de luta da música): alguém em alerta por perto há menos de `hold` s. */
  get combat(): boolean {
    return this.time - this.lastAlert < cfg.hold;
  }

  update(dt: number, enemies: readonly WatchedEnemy[], nagi: { x: number; z: number }): Notice[] {
    this.time += dt;
    const out: Notice[] = [];
    for (const e of enemies) {
      const now = e.alive ? e.brain.awareness : 'patrol';
      const before = this.last.get(e);
      this.last.set(e, now);
      if (now === 'alert' && Math.hypot(e.position.x - nagi.x, e.position.z - nagi.z) < cfg.combatRange) this.lastAlert = this.time;
      // A primeira vez que o vê, só registra: carregar o mapa não é notar
      if (before === undefined || !e.alive) continue;
      const level = noticeFor(before, now);
      if (!level) continue;
      const last = this.lastSound.get(e);
      // O alerta logo depois da suspeita soa sempre; o mesmo som repetido, só depois da folga
      const since = last ? this.time - last.time : Infinity;
      if (level === 'suspect' ? since < cfg.repeat : last?.level === 'alert' && since < cfg.repeatAlert) continue;
      this.lastSound.set(e, { time: this.time, level });
      out.push({ enemy: e, level });
    }
    return out;
  }

  /** Mapa novo, volta ao título: esquece tudo (sem luta). */
  clear(): void {
    this.last = new WeakMap();
    this.lastSound = new WeakMap();
    this.lastAlert = -Infinity;
  }
}
