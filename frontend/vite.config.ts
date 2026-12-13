/// <reference types="vitest/config" />
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig, type Plugin } from 'vite';

/**
 * A Yuji Syuku só em woff2: todo navegador que roda WebGL 2 lê woff2, e o fallback em woff dobrava a
 * fonte no `dist` (7,8 MB). Tira o `url(...woff) format('woff')` dos CSS do fontsource.
 */
function woff2Only(): Plugin {
  return {
    name: 'minasoko-woff2-only',
    enforce: 'pre',
    transform(code, id) {
      if (!/@fontsource[\\/].*\.css$/.test(id)) return null;
      return { code: code.replace(/,\s*url\([^)]*\.woff\)\s*format\(['"]woff['"]\)/g, ''), map: null };
    },
  };
}

/** Os caracteres fora do ASCII que o jogo escreve (src/ e index.html), lidos no começo do build. */
function textChars(): Set<number> {
  const chars = new Set<number>();
  const read = (path: string): void => {
    for (const ch of readFileSync(path, 'utf8')) {
      const code = ch.codePointAt(0)!;
      if (code > 0x7f) chars.add(code);
    }
  };
  const walk = (dir: string): void => {
    for (const name of readdirSync(dir)) {
      const path = join(dir, name);
      if (statSync(path).isDirectory()) walk(path);
      else if (/\.(ts|css|json)$/.test(name)) read(path);
    }
  };
  const root = fileURLToPath(new URL('.', import.meta.url));
  walk(join(root, 'src'));
  read(join(root, 'index.html'));
  return chars;
}

/**
 * No build, das 123 fatias da Yuji Syuku ficam só as que têm algum caractere do jogo (o latim sempre):
 * as outras ~100 `@font-face` só engordavam o CSS, que segura a primeira pintura. Um caractere novo no
 * código entra no próximo build; um que só chegue de fora (save, servidor) cai na fonte do sistema
 * da lista de `font-family` (Hiragino/Yu Mincho).
 */
/** Daqui para cima, kana e kanji (U+2E80: radicais CJK). */
const CJK = 0x2e80;

function fontSlicesInUse(): Plugin {
  let chars: Set<number> | null = null;
  /** As fatias de latim/cirílico ficam todas; uma de kanji/kana só se tiver algum caractere do jogo. */
  const inUse = (range: string): boolean => {
    const parts = range.split(',').map((part) => {
      const [a, b] = part.trim().replace(/^U\+/i, '').split('-');
      const lo = parseInt(a, 16);
      return [lo, b ? parseInt(b, 16) : lo];
    });
    // As de alfabeto começam no ASCII/latim/cirílico. As japonesas também trazem pontuação (…, —) que a
    // do latim já cobre: nelas só o CJK conta
    if (parts.some(([lo]) => lo < 0x500)) return true;
    return parts.some(([lo, hi]) => hi >= CJK && [...chars!].some((code) => code >= lo && code <= hi));
  };
  return {
    name: 'minasoko-font-slices',
    apply: 'build',
    enforce: 'pre',
    transform(code, id) {
      if (!/@fontsource[\\/]yuji-syuku[\\/]400\.css$/.test(id)) return null;
      chars ??= textChars();
      const faces = code.match(/(\/\*[^*]*\*\/\s*)?@font-face\s*{[^}]*}/g) ?? [];
      const kept = faces.filter((face) => {
        const range = /unicode-range:\s*([^;]+);/.exec(face)?.[1];
        return !range || inUse(range);
      });
      return { code: kept.join('\n\n'), map: null };
    },
  };
}

export default defineConfig({
  server: {
    port: 5173,
    // Em dev, /api vai para o backend (npm run dev:back)
    proxy: { '/api': 'http://localhost:3001' },
  },
  plugins: [woff2Only(), fontSlicesInUse()],
  resolve: {
    alias: [
      // A fonte em fatias por unicode-range (como a do Google Fonts): o navegador baixa só as fatias
      // dos caracteres que aparecem na tela. O `japanese-400.css` era um arquivo único de 3,6 MB baixado
      // inteiro no primeiro kanji; o `400.css` tem o mesmo desenho em 123 fatias (latim incluso).
      // Os imports em ui/ continuam os mesmos.
      { find: /^@fontsource\/yuji-syuku\/(latin|japanese)-400\.css$/, replacement: '@fontsource/yuji-syuku/400.css' },
    ],
  },
  build: {
    target: 'es2022',
    // O .map existe (para ler um erro de produção), mas o .js não aponta para ele e o
    // tools/optimize-assets.mjs o tira do `dist`: não é publicado
    sourcemap: 'hidden',
    // O rapier3d-compat embute o WASM em base64 (~2,9 MB) num chunk só dele
    chunkSizeWarningLimit: 4000,
    rolldownOptions: {
      output: {
        // three e rapier em chunks à parte: mudam só quando a versão muda, e o navegador os guarda
        // entre uma publicação e outra (o código do jogo muda toda hora)
        codeSplitting: {
          groups: [
            { name: 'rapier', test: /node_modules[\\/]@dimforge[\\/]/ },
            { name: 'three', test: /node_modules[\\/]three[\\/]/ },
          ],
        },
      },
    },
  },
  optimizeDeps: { exclude: ['@dimforge/rapier3d-compat'] },
  // Vários testes simulam minutos de jogo com a física real; com todos os arquivos rodando juntos,
  // passam dos 5 s padrão. Montar o mundo (beforeAll) leva 1 a 2 s, mas com o jogo aberto ao lado
  // a máquina fica carregada e os 10 s padrão do gancho não bastam
  test: { testTimeout: 60_000, hookTimeout: 60_000 },
});
