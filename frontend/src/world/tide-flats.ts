import { Perlin } from '../core/noise';

/**
 * O caminho da maré baixa, no Alagado (terrain-shape.ts): um banco de areia que sai da beira e vai
 * até a ilhota do porão afundado, entre dois canais. Na baixa o banco fica seco e os canais com um
 * palmo d'água dos dois lados (dá para ler o caminho de longe); no mar médio a água chega na cintura;
 * passando de ~+0,2 m, fundo demais para a Nagi atravessar (crest + playerConfig.wadeDepth).
 */
export const SANDBAR = {
  /** O traçado, da beira (oeste) até a ilhota (leste). */
  points: [
    [201, -23],
    [206, -26.5],
    [211, -25.5],
    [216, -28.5],
    [221, -27.5],
    [226, -28.5],
  ] as const,
  /**
   * Altura do topo do banco (m). −0,4 → −0,85 (fase 8): com o topo em −0,4 dava para vadear até a
   * maré +0,7 (quase a alta) e o banco não era "o caminho da baixa". Em −0,85 (as ondinhas descem
   * até −0,89), a água passa do peito dela (wadeDepth 1,1) a partir de ~+0,2 m, e na baixa
   * (tideConfig.low −1,05, a parada entre −1,05 e −0,89) ele fica seco.
   */
  crest: -0.85,
  /** Meia largura do topo (m) e quanto ela ondula. */
  half: 2,
  wobble: 0.6,
  /**
   * Os canais dos dois lados: largura (m) e fundo (m). channelFloor −1,2 → −1,45 (fase 8), para
   * os canais ainda terem água na baixa nova (−1,05) e o banco seco se ler de longe.
   */
  channel: 4,
  channelFloor: -1.45,
};

/**
 * A ilhota do porão: um fosso fundo em volta dela (fundo demais até na baixa, a não ser pelo banco),
 * para o banco ser o caminho. Centro, raios da elipse (m) e o fundo do fosso. moatFloor −2,3 → −2,5
 * (fase 8): com a baixa em −1,05 e o ruído de ±0,15 do fundo, −2,3 deixaria pontos com 1,1 m, no
 * limite do pé dela.
 */
export const ISLET = { x: 236, z: -29, rx: 13, rz: 7.5, moatFloor: -2.5, moatFrom: 1.05, moatTo: 1.6 };

/** Uma ilhota com fosso: centro, raios da elipse (m), o fundo do fosso e onde ele começa e acaba (em raios). */
type Islet = typeof ISLET;

/**
 * A ilhota do templo, a leste da do porão (fase 7): o portão afundado (village-layout.ts, gate
 * `templo` em maps/minasoko.ts) fica nela, de costas para o barranco da borda leste. O topo (`top`)
 * fica acima da maré alta: quem volta do templo com a maré cheia espera no seco. O fosso dela
 * encosta no da ilhota do porão e corta o pé do barranco, então só o 2º banco (TEMPLE_BAR) chega lá.
 */
export const TEMPLE_ISLET = { x: 266, z: -29, rx: 9, rz: 8, top: 1.0, moatFloor: -2.5, moatFrom: 1.05, moatTo: 1.6 };

/**
 * O 2º banco de areia, da ilhota do porão à do templo, por cima dos dois fossos: o mesmo jeito do
 * 1º (seco na baixa, dá pé só até ~+0,2 m; o topo e os canais baixaram junto com os dele na fase 8).
 */
export const TEMPLE_BAR = {
  points: [
    [246, -28.5],
    [249.5, -29.8],
    [253.5, -28.9],
    [258, -29.4],
  ] as const,
  crest: -0.85,
  half: 1.8,
  wobble: 0.5,
  channel: 3.5,
  channelFloor: -1.45,
};

/** Um banco de areia: traçado, topo, largura e os canais dos lados (ver SANDBAR). */
type Bar = { readonly points: readonly (readonly [number, number])[]; crest: number; half: number; wobble: number; channel: number; channelFloor: number };

const sand = new Perlin(1704);

/** Distância ao centro da ilhota, em "raios" da elipse (com a borda ondulando por Perlin). */
export function isletDistance(x: number, z: number, islet: Islet = ISLET): number {
  const d = rawIsletDistance(x, z, islet);
  return d * (1 + 0.08 * sand.noise2(Math.atan2(z - islet.z, x - islet.x) * 1.7, islet === ISLET ? 5.5 : 9.5));
}

/** A distância sem o ruído da borda (que muda até 8%): para descartar rápido o que está longe. */
const rawIsletDistance = (x: number, z: number, islet: Islet): number => Math.hypot((x - islet.x) / islet.rx, (z - islet.z) / islet.rz);

/** O topo da ilhota do templo: um patamar plano (com ruído de poucos centímetros) que desce até o alagado. */
function templeIsletHeight(h: number, x: number, z: number): number {
  if (rawIsletDistance(x, z, TEMPLE_ISLET) > 1.1) return h;
  const r = isletDistance(x, z, TEMPLE_ISLET);
  if (r >= 1) return h;
  const top = TEMPLE_ISLET.top - 0.06 + 0.06 * sand.noise2(x * 0.3 + 20, z * 0.3);
  return h + (Math.max(h, top) - h) * (1 - smooth(0.72, 0.98, r));
}

/** O fosso em volta da ilhota (o banco atravessa por cima dele). */
function moatHeight(h: number, x: number, z: number, islet: Islet = ISLET): number {
  const { moatFrom, moatTo, moatFloor } = islet;
  if (rawIsletDistance(x, z, islet) > (moatTo + 0.35) * 1.1) return h;
  const r = isletDistance(x, z, islet);
  if (r < moatFrom - 0.25 || r > moatTo + 0.35) return h;
  const down = smooth(moatFrom - 0.25, moatFrom + 0.05, r) * (1 - smooth(moatTo, moatTo + 0.35, r));
  return h + (Math.min(h, moatFloor + 0.15 * sand.noise2(x * 0.15, z * 0.15 + 4)) - h) * down;
}
const smooth = (a: number, b: number, x: number): number => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** Distância (m) de (x, z) ao traçado do banco e quanto já se andou nele (m), e o comprimento todo. */
export function sandbarDistance(x: number, z: number, bar: Bar = SANDBAR): { d: number; s: number; length: number } {
  const pts = bar.points;
  let best = Infinity;
  let bestS = 0;
  let s = 0;
  for (let i = 0; i + 1 < pts.length; i++) {
    const [ax, az] = pts[i];
    const [bx, bz] = pts[i + 1];
    const len = Math.hypot(bx - ax, bz - az);
    const t = Math.min(1, Math.max(0, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / (len * len)));
    const d = Math.hypot(x - (ax + (bx - ax) * t), z - (az + (bz - az) * t));
    if (d < best) {
      best = d;
      bestS = s + t * len;
    }
    s += len;
  }
  return { d: best, s: bestS, length: s };
}

/**
 * O relevo do Alagado com os bancos: o topo sobe até `crest` (sem rebaixar o que já é mais alto, na
 * beira e nas ilhotas) e os canais descem até `channelFloor`, sumindo perto das pontas. Primeiro as
 * ilhotas e os fossos, depois os bancos por cima deles.
 */
export function sandbarHeight(h: number, x: number, z: number): number {
  const islets = moatHeight(templeIsletHeight(moatHeight(h, x, z), x, z), x, z, TEMPLE_ISLET);
  return barHeight(barHeight(islets, x, z, SANDBAR), x, z, TEMPLE_BAR);
}

function barHeight(h: number, x: number, z: number, b: Bar): number {
  const reach = b.half + b.wobble + b.channel + 4;
  const { d, s, length } = sandbarDistance(x, z, b);
  if (d > reach) return h;
  const half = b.half + b.wobble * sand.noise2(s * 0.12, 3.7);
  // Os canais (e o topo cortado reto): só no meio do caminho, não na beira nem colados na ilhota
  const ends = smooth(0, 5, s) * smooth(0, 5, length - s);
  // O topo: areia firme, com ondinhas de poucos centímetros (entre crest − 4 cm e crest). No meio,
  // corta o que for mais alto (o banco não pode virar ilhota); nas pontas, sobe para a beira e a ilhota
  const flat = b.crest - 0.02 + 0.02 * sand.noise2(x * 0.4, z * 0.4);
  const crest = flat + (Math.max(h, flat) - flat) * (1 - ends);
  const channel = h + (Math.min(h, b.channelFloor + 0.1 * sand.noise2(x * 0.2 + 9, z * 0.2)) - h) * ends;
  if (d <= half) return crest;
  if (d <= half + 1.5) return crest + (channel - crest) * smooth(half, half + 1.5, d);
  if (d <= half + b.channel) return channel;
  return channel + (h - channel) * smooth(half + b.channel, reach, d);
}

/**
 * O porão afundado (village-layout.ts, tools/blender/build-sunken-cellar.py), no meio da ilhota,
 * com a porta para o oeste (para o banco). A planta do porão desce até −1,1 e o piso de dentro fica
 * em −0,8: o chão em volta dele é cavado até `floor`. Centro escolhido para a grade de 2 m do
 * terreno cair em vértices certos no espaço da peça (x par em volta de 0, z ímpar): os de |x| ≤ 2 e
 * |z| ≤ 3 descem, os de |x| = 4 e |z| = 5 ficam no chão do terreno (o patamar de pedra da porta
 * cobre a rampa da frente).
 */
export const CELLAR = { x: 237, z: -28, floor: -1.0 };

/** O chão cavado debaixo e em volta da planta do porão (sobre todo o resto do relevo). */
export function cellarPit(h: number, x: number, z: number): number {
  // No espaço da peça (fachada para o oeste): x da peça = z − z0, z da peça = x0 − x
  const across = Math.abs(z - CELLAR.z);
  const along = Math.abs(CELLAR.x - x);
  if (across >= 3.8 || along >= 4.8) return h;
  const dig = (1 - smooth(2.2, 3.8, across)) * (1 - smooth(3.1, 4.8, along));
  return h + (Math.min(h, CELLAR.floor) - h) * dig;
}
