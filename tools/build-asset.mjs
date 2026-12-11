// Gera um modelo pelo Blender, sem abrir a janela.
// Uso: npm run assets:build -- nagi     (roda tools/blender/build-nagi.py)
//      npm run assets:build             (lista os modelos disponíveis)
import { spawnSync } from 'node:child_process';
import { existsSync, readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const scriptsDir = join(here, 'blender');
const available = readdirSync(scriptsDir)
  .filter((f) => /^build-.+\.py$/.test(f))
  .map((f) => f.slice('build-'.length, -'.py'.length));

const names = process.argv.slice(2);
if (names.length === 0) {
  console.log(`Modelos disponíveis: ${available.join(', ')}\nUso: npm run assets:build -- <modelo> [outro-modelo...]`);
  process.exit(0);
}

// BLENDER=/caminho/do/blender troca o executável (no macOS, o Homebrew põe "blender" no PATH)
const blender = process.env.BLENDER ?? 'blender';
for (const name of names) {
  const script = join(scriptsDir, `build-${name}.py`);
  if (!existsSync(script)) {
    console.error(`Modelo "${name}" não existe. Disponíveis: ${available.join(', ')}`);
    process.exit(1);
  }
  const run = spawnSync(blender, ['-b', '-P', script], { stdio: 'inherit' });
  if (run.error) {
    console.error(`Não consegui rodar o Blender (${run.error.message}). Instale com: brew install --cask blender`);
    process.exit(1);
  }
  if (run.status !== 0) process.exit(run.status ?? 1);
}
