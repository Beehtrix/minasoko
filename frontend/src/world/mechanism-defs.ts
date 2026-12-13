/**
 * Os mecanismos das dungeons, como o mapa os declara (`MapDefinition.mechanisms`). Cada um aponta
 * para a peça dele pelo `tag` (SitePiece.tag, único no mapa). Quem dá vida a eles é
 * `world/temple-mechanisms.ts` (uma feature: world/map-features.ts); aqui só os dados.
 *
 * Estado que precisa durar (comporta aberta, baú aberto) vai no registro de itens pegos
 * (PickupLedger), pela chave `${mapa}/${tag}`; o nível das águas vai no WaterLevels.
 */
export type MechanismDef = SluiceBellDef | BalanceDef | SluiceGateDef | ChestDef;

/**
 * Sino de comporta (`sunken-bell`): "Tocar o sino" faz a Nagi bater o tronco; a água `water` vai ao
 * próximo nível de `levels` (em ciclo), em `rush` segundos.
 */
export interface SluiceBellDef {
  kind: 'sluice-bell';
  tag: string;
  water: string;
  /** Os níveis (m, absolutos), na ordem do ciclo. A água começa no `start` dela. */
  levels: readonly number[];
  /** Segundos para a água chegar (padrão 6). */
  rush?: number;
}

/**
 * Balança com recipiente (`sluice-balance`): o Mogu se curva perto (até `reach` m do recipiente) e
 * despeja o prato nele. Juntando `needs` (fração de um prato cheio), a balança desce e abre a
 * comporta `opens` (e, se houver, manda a água `water` para `to`). Aberta, fica (ledger).
 */
export interface BalanceDef {
  kind: 'balance';
  tag: string;
  needs: number;
  reach?: number;
  /** O tag da comporta que abre. */
  opens?: string;
  water?: string;
  to?: number;
  rush?: number;
}

/** Comporta (`sluice-gate`): a tábua sobe quando a balança enche, e o colisor dela sai. */
export interface SluiceGateDef {
  kind: 'sluice-gate';
  tag: string;
}

/**
 * Baú (`temple-chest`): "Abrir o baú" dá `item` e fica aberto (ledger). `dry`: só abre com a água
 * a menos disto (m) acima da base (como o do porão); sem isto, abre sempre.
 */
export interface ChestDef {
  kind: 'chest';
  tag: string;
  item: string;
  dry?: number;
  /** A fala da Nagi ao abrir (legenda). */
  line?: string;
}
