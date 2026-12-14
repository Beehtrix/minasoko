/** O que a troca de mapa conseguiu montar: o mapa e qual ele é. */
export interface MapSwapResult<T> {
  level: T;
  id: string;
  /** O erro do mapa pedido quando ele não entrou e o de antes voltou no lugar; null quando entrou. */
  failure: unknown;
}

/**
 * Carrega o mapa pedido na troca. O mapa de antes já saiu do mundo (colisores, inimigos): se o
 * pedido não carregar (a rede caiu no portão), o de antes volta no lugar, para o jogo nunca seguir
 * num mapa descartado. Se nem ele voltar, lança o erro do pedido: não há mapa para jogar.
 */
export async function loadMapOrReturn<T>(load: (id: string) => Promise<T>, wanted: string, previous: string | null): Promise<MapSwapResult<T>> {
  try {
    return { level: await load(wanted), id: wanted, failure: null };
  } catch (err) {
    if (previous === null) throw err;
    console.error(`O mapa ${wanted} não carregou; volta o ${previous}`, err);
    try {
      return { level: await load(previous), id: previous, failure: err };
    } catch (again) {
      console.error(`O mapa ${previous} também não voltou`, again);
      throw err;
    }
  }
}
