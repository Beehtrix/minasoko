/**
 * As ferramentas de desenvolvimento (o painel de debug na tecla `) só existem no `npm run dev` ou
 * com `?debug` no endereço; na versão publicada, o jogador nem vê a tecla nas configurações.
 */
export function devToolsAllowed(): boolean {
  if (import.meta.env.DEV) return true;
  return typeof location !== 'undefined' && new URLSearchParams(location.search).has('debug');
}

/**
 * Os atalhos de desenvolvimento no endereço: `?scene=` (fase de teste, visualizador), `?model=` (do
 * visualizador), `?notitle` (pula a abertura e o save), `?map=` (começa noutro mapa) e `?tide=` (maré
 * numa virada). Na versão publicada eles pulariam a história e o save de quem abrisse um link
 * compartilhado, por isso só valem junto com as ferramentas (dev ou `?debug`).
 */
export const DEV_ROUTE_PARAMS = ['scene', 'model', 'notitle', 'map', 'tide'] as const;

/**
 * Os parâmetros do endereço que o jogo deve obedecer: sem as ferramentas liberadas, os atalhos de
 * {@link DEV_ROUTE_PARAMS} somem e o jogo abre como para qualquer jogador (título, mapa inicial, save).
 */
export function gameParams(search: string, allowed: boolean = devToolsAllowed()): URLSearchParams {
  const params = new URLSearchParams(search);
  if (!allowed) for (const key of DEV_ROUTE_PARAMS) params.delete(key);
  return params;
}
