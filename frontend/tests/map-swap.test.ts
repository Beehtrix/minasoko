import { describe, expect, it, vi } from 'vitest';
import { loadMapOrReturn } from '../src/world/map-swap';

// Um carregador falso: os mapas em `broken` lançam (a rede caiu), os outros entram
const loader = (broken: string[]) =>
  vi.fn(async (id: string) => {
    if (broken.includes(id)) throw new Error(`sem rede: ${id}`);
    return { map: id };
  });

describe('troca de mapa que falha (loadMapOrReturn)', () => {
  it('o mapa pedido entra quando carrega', async () => {
    const load = loader([]);
    const swap = await loadMapOrReturn(load, 'temple', 'village');
    expect(swap).toEqual({ level: { map: 'temple' }, id: 'temple', failure: null });
    expect(load).toHaveBeenCalledTimes(1);
  });

  it('o pedido falhou: o mapa de antes volta no lugar, com o erro junto', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    const load = loader(['temple']);
    const swap = await loadMapOrReturn(load, 'temple', 'village');
    expect(swap.id).toBe('village');
    expect(swap.level).toEqual({ map: 'village' });
    expect((swap.failure as Error).message).toBe('sem rede: temple');
    expect(load.mock.calls.map((c) => c[0])).toEqual(['temple', 'village']);
  });

  it('nem o de antes voltou: lança o erro do pedido (não há mapa para jogar)', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    await expect(loadMapOrReturn(loader(['temple', 'village']), 'temple', 'village')).rejects.toThrow('sem rede: temple');
  });

  it('sem mapa de antes: o erro passa direto', async () => {
    const load = loader(['temple']);
    await expect(loadMapOrReturn(load, 'temple', null)).rejects.toThrow('sem rede: temple');
    expect(load).toHaveBeenCalledTimes(1);
  });
});
