import { describe, expect, it } from 'vitest';
import { DEV_ROUTE_PARAMS, gameParams } from '../src/core/dev-tools';

describe('atalhos de desenvolvimento no endereço', () => {
  const search = '?scene=test&model=mogu&notitle&map=temple&tide=low&lang=ja';

  it('na versão publicada sem ?debug, os atalhos somem e o resto fica', () => {
    const params = gameParams(search, false);
    for (const key of DEV_ROUTE_PARAMS) expect(params.has(key)).toBe(false);
    expect(params.get('lang')).toBe('ja');
  });

  it('com as ferramentas liberadas (dev ou ?debug), os atalhos valem', () => {
    const params = gameParams(`${search}&debug`, true);
    expect(params.get('scene')).toBe('test');
    expect(params.get('model')).toBe('mogu');
    expect(params.has('notitle')).toBe(true);
    expect(params.get('map')).toBe('temple');
    expect(params.get('tide')).toBe('low');
  });
});
