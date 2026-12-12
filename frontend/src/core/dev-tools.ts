/**
 * As ferramentas de desenvolvimento (o painel de debug na tecla `) só existem no `npm run dev` ou
 * com `?debug` no endereço; na versão publicada, o jogador nem vê a tecla nas configurações.
 */
export function devToolsAllowed(): boolean {
  if (import.meta.env.DEV) return true;
  return typeof location !== 'undefined' && new URLSearchParams(location.search).has('debug');
}
