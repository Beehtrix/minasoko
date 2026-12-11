// Copia o transcoder Basis (KTX2) do three para public/basis, usado pelo KTX2Loader.
import { cpSync, existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
let dir = resolve(here, '..');
while (true) {
  const src = join(dir, 'node_modules/three/examples/jsm/libs/basis');
  if (existsSync(src)) {
    cpSync(src, join(here, '../public/basis'), { recursive: true });
    break;
  }
  const parent = dirname(dir);
  if (parent === dir) break; // three ainda não instalado
  dir = parent;
}
