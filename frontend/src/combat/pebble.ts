import { pebbleConfig as cfg } from '../data/config';
import type { NoiseEvent } from '../enemies/enemy-ai';
import type { LobLanding, Lobber, ToolUser } from './lob';

/** O que aconteceu com uma pedrinha (para o som): saiu da mão, ou bateu em algo. */
export interface PebbleEvent {
  readonly kind: 'throw' | 'land';
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** No 'land': bateu num corpo (um inimigo, o boneco, a corda de uma lanterna), não no chão ou numa parede. */
  readonly struck: boolean;
}

export interface PebbleDeps {
  /** O arremesso em arco, comum às ferramentas (combat/lob.ts). */
  lob: Lobber;
  /** De onde ela joga (a mão; o mesmo do `Lobber`): só para pôr o 'throw' no lugar. Sem ele, o 'throw' sai em (0, 0, 0). */
  origin?(): { from: { readonly x: number; readonly y: number; readonly z: number } };
  onEvent?(event: PebbleEvent): void;
}

/**
 * A pedrinha (docs/design/mechanics.md, Itens): jogada em arco pelo `Lobber` (até `range` m, no
 * alvo travado, no alvo da ajuda de mira ou a `ahead` m à frente), faz um barulho forte onde bate
 * (`NoiseEvent` 'pebble', raio `noiseRadius`, força `noiseStrength`) e some. Quem ouve desconfia e
 * vai olhar o ponto; o barulho sozinho nunca põe ninguém em alerta (enemy-brain.ts). Não machuca.
 *
 * Batendo direto num corpo (o lob vai no peito do alvo e bate nos alvos do caminho): não há dano
 * nem `takeHit` (o golpe faria o inimigo entrar em alerta virado para ela, e a pedrinha não é arma).
 * A pedra quica de volta e cai a `bounceBack` m dele, do lado de quem jogou: o barulho é ali, no
 * chão, aos pés dele. Ele desconfia na hora (ouve no máximo) e se vira para olhar o ponto, isto é,
 * para o lado de onde a pedra veio: se ela estiver no cone e à vista, ele a vê. Acertar o guarda é
 * chamar a atenção dele para perto; para tirá-lo do lugar, jogue longe dele.
 *
 * `use()` só joga (o item sai do inventário no `useSelected`); `can()` é falso enquanto o arremesso
 * espera (`lobConfig.cooldown`). Os ruídos dos pousos saem no `fixedUpdate` seguinte ao passo do
 * `Lobber` (o main.ts chama o `lob.fixedUpdate` antes): no mesmo passo fixo, então.
 */
export class PebbleThrower implements ToolUser {
  /** Os ruídos dos pousos deste passo, à espera do `fixedUpdate`. */
  private readonly noises: NoiseEvent[] = [];

  constructor(protected readonly deps: PebbleDeps) {}

  can(): boolean {
    return this.deps.lob.canThrow();
  }

  use(): boolean {
    const thrown = this.deps.lob.throw({
      item: 'pebble',
      range: cfg.range,
      ahead: cfg.ahead,
      hitsTargets: true,
      aimAt: 'chest',
      spin: cfg.spin,
      onLand: (landing) => this.land(landing),
    });
    if (thrown) {
      const from = this.deps.origin?.().from ?? { x: 0, y: 0, z: 0 };
      this.deps.onEvent?.({ kind: 'throw', x: from.x, y: from.y, z: from.z, struck: false });
    }
    return thrown;
  }

  fixedUpdate(_dt: number): NoiseEvent[] {
    if (this.noises.length === 0) return [];
    return this.noises.splice(0);
  }

  /** A pedra em voo é o modelo do `Lobber` (ele desenha); pousada, some: nada a desenhar aqui. */
  render(_frameDt: number): void {}

  /** Troca de mapa: os barulhos que ainda não saíram ficam para trás (o `Lobber` limpa o que voa). */
  clear(): void {
    this.noises.length = 0;
  }

  /** Pousou ou bateu: onde fica o barulho (no ponto, ou aos pés de quem levou a pedrada), e o som. */
  private land(l: LobLanding): void {
    let { x, y, z } = l.at;
    const t = l.target;
    if (t) {
      // Quica no corpo e cai do lado de quem jogou (contra o rumo do voo)
      const back = t.radius + cfg.bounceBack;
      x = t.position.x - l.dirX * back;
      z = t.position.z - l.dirZ * back;
      y = this.deps.lob.groundBelow(x, t.position.y + 1, z) ?? t.position.y;
    }
    this.noises.push({ x, y, z, radius: cfg.noiseRadius, strength: cfg.noiseStrength, source: 'pebble' });
    this.deps.onEvent?.({ kind: 'land', x, y, z, struck: !!t });
  }
}
