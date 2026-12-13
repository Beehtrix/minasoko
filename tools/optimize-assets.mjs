// Otimiza o `dist` do frontend depois do `vite build` (roda sozinho no `npm run build -w frontend`).
// Uso: node tools/optimize-assets.mjs [pasta-do-dist]      (padrão: frontend/dist)
//      MINASOKO_KTX2=1 node tools/optimize-assets.mjs        (também gera .ktx2 das texturas; pede o toktx)
//
// O que faz, sempre no `dist` (os arquivos do git não mudam: os .glb ficam como o Blender exporta, para o
// git não ganhar ~50 MB de binário novo a cada passada):
//   1. modelos (.glb): dedup, prune, weld, reorder e compressão Meshopt; textura embutida que não é WebP
//      vira WebP sem perda, e a maior que o limite é reduzida. Cada modelo é relido depois de escrito e
//      comparado com o original (nós, ossos, animações, materiais, triângulos, caixa): se algo mudou, o
//      build falha;
//   2. texturas compartilhadas (assets/textures/*.png): WebP sem perda, conferido pixel a pixel. O
//      core/assets.ts pede o .webp no build e cai no .png se ele não existir;
//   3. tira os .map do `dist` (o Vite gera com `sourcemap: 'hidden'`) para frontend/dist-maps/: servem
//      para ler um erro de produção, mas não são publicados;
//   4. apaga dist/basis, se uma cópia antiga de public/basis entrou: o transcoder vai com hash em assets/.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP } from '@gltf-transform/extensions';
import { dedup, listTextureSlots, prune, quantize, reorder, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, unlinkSync, writeFileSync } from 'node:fs';
import { availableParallelism } from 'node:os';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const dist = resolve(process.argv[2] ?? join(here, '../frontend/dist'));
const mapsDir = join(dirname(dist), 'dist-maps');

/** Lado máximo (px) de uma textura embutida; acima disso ela é reduzida (WebP com perda, q 90). */
const TEXTURE_MAX = 2048;
/**
 * Exceções ao limite: a Nagi HD do inventário é vista de perto, com lupa, e o atlas de 8192 px foi
 * escolha do usuário (docs: nagi-hd). Fica como está.
 */
const TEXTURE_MAX_BY_FILE = { 'nagi-hd.glb': 8192 };
/**
 * Modelos com normais em 12 bits (Int16) em vez do filtro octaédrico de 8 bits do Meshopt: as duas
 * Nagis, vistas de perto o tempo todo (a do jogo atrás da câmera, a HD no inventário). Os outros ficam
 * em 8 bits, o padrão do gltfpack: com a luz difusa do estilo PS2 a diferença não aparece.
 */
const HIGH_PRECISION = new Set(['nagi.glb', 'nagi-hd.glb']);

/**
 * Por que não quantizar POSITION nem TEXCOORD (o que o `meshopt()` do gltf-transform faz sozinho): o jogo
 * lê a geometria crua em vários lugares que contam com float no espaço do nó:
 *   - world/buildings.ts lê `position.array` e `uv.array` da malha `_col` (o número inteiro do u é o
 *     sólido de colisão) e zera a posição do nó de cada peça;
 *   - player/nagi-model.ts monta os morphs do punho com as posições do bind;
 *   - os UV das construções passam de [0, 1] (textura que repete), trocados pelo material compartilhado.
 * Quantizar a posição muda a escala/deslocamento do nó (ou os inverseBindMatrices), e esses pontos
 * quebrariam. Medido em castle-keep: com posição quantizada, 467 KB; sem, 483 KB. Não compensa.
 */
const QUANTIZE_PATTERN = /^(COLOR_\d+|WEIGHTS_\d+|JOINTS_\d+)$/;
const QUANTIZE_PATTERN_HIGH = /^(NORMAL|TANGENT|COLOR_\d+|WEIGHTS_\d+|JOINTS_\d+)$/;

if (!existsSync(dist)) {
  console.error(`optimize-assets: ${dist} não existe (rode o vite build antes)`);
  process.exit(1);
}

await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });

const kb = (n) => `${(n / 1024).toFixed(0)} KB`;
const mb = (n) => `${(n / 1e6).toFixed(2)} MB`;
const started = performance.now();

/** Todos os arquivos de `dir` (recursivo) que passam no teste. */
function walk(dir, test) {
  if (!existsSync(dir)) return [];
  const out = [];
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) out.push(...walk(path, test));
    else if (test(name)) out.push(path);
  }
  return out;
}

/** Roda `fn` em cada item, com no máximo `limit` ao mesmo tempo. */
async function pool(items, limit, fn) {
  const results = new Array(items.length);
  let next = 0;
  const worker = async () => {
    while (next < items.length) {
      const i = next++;
      results[i] = await fn(items[i], i);
    }
  };
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  return results;
}

// ---------------------------------------------------------------------------------------------------
// 1. Modelos

const round = (v) => Math.round(v * 1e5) / 1e5;

/** Caixa de um accessor, lida dos dados (os min/max gravados podem faltar). */
function bounds(accessor) {
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  const el = [];
  for (let i = 0; i < accessor.getCount(); i++) {
    accessor.getElement(i, el);
    for (let k = 0; k < 3; k++) {
      min[k] = Math.min(min[k], el[k]);
      max[k] = Math.max(max[k], el[k]);
    }
  }
  return [...min, ...max].map(round);
}

/**
 * O que o jogo enxerga de um modelo, para conferir que a otimização não mudou nada que importe:
 * a árvore de nós (nomes, pais, transformações, extras), malha e pele de cada nó, e de cada primitiva o
 * material (e as texturas dele), os atributos, os triângulos e a caixa; as animações.
 */
function summarize(doc) {
  const root = doc.getRoot();
  const parent = new Map();
  for (const node of root.listNodes()) for (const child of node.listChildren()) parent.set(child, node.getName());
  const nodes = root.listNodes().map((node) => {
    const mesh = node.getMesh();
    const skin = node.getSkin();
    return {
      name: node.getName(),
      parent: parent.get(node) ?? null,
      children: node.listChildren().length,
      trs: [...node.getTranslation(), ...node.getRotation(), ...node.getScale()].map(round),
      extras: JSON.stringify(node.getExtras()),
      skin: skin ? skin.listJoints().map((j) => j.getName()) : null,
      mesh: mesh
        ? {
            name: mesh.getName(),
            weights: mesh.getWeights().length,
            prims: mesh.listPrimitives().map((prim) => {
              const indices = prim.getIndices();
              const position = prim.getAttribute('POSITION');
              return {
                mode: prim.getMode(),
                material: prim.getMaterial()?.getName() ?? null,
                semantics: prim.listSemantics().sort().join(','),
                elements: indices ? indices.getCount() : position.getCount(),
                targets: prim.listTargets().length,
                maps: mapsOf(prim.getMaterial()),
                box: bounds(position),
              };
            }),
          }
        : null,
    };
  });
  return {
    scenes: root.listScenes().length,
    nodes,
    animations: root.listAnimations().map((a) => `${a.getName()}:${a.listChannels().length}`),
    materials: [...new Set(root.listMaterials().map((m) => m.getName()))].sort(),
  };
}

/** Quais texturas o material usa (o número de texturas pode cair no dedup sem mudar nada). */
function mapsOf(material) {
  if (!material) return '';
  return [
    material.getBaseColorTexture() && 'cor',
    material.getNormalTexture() && 'normal',
    material.getEmissiveTexture() && 'emissão',
    material.getOcclusionTexture() && 'oclusão',
    material.getMetallicRoughnessTexture() && 'metal',
  ]
    .filter(Boolean)
    .join(',');
}

/** As diferenças entre dois resumos (vazio: iguais). A caixa tolera 1e-4 m (arredondamento do float). */
function differences(a, b, path = '') {
  if (typeof a !== typeof b) return [`${path}: ${JSON.stringify(a)} → ${JSON.stringify(b)}`];
  if (Array.isArray(a)) {
    if (a.length !== b.length) return [`${path}: ${a.length} → ${b.length} itens`];
    return a.flatMap((v, i) => differences(v, b[i], `${path}[${i}]`));
  }
  if (a && typeof a === 'object') {
    return Object.keys({ ...a, ...b }).flatMap((k) => differences(a[k], b[k], path ? `${path}.${k}` : k));
  }
  if (typeof a === 'number' && Math.abs(a - b) <= 1e-4) return [];
  return a === b ? [] : [`${path}: ${JSON.stringify(a)} → ${JSON.stringify(b)}`];
}

/** Alguma tangente nula? (o exportador do Blender grava zero em placas espelhadas; ver render/retro-material.ts) */
function hasNullTangents(doc) {
  const el = [];
  for (const mesh of doc.getRoot().listMeshes()) {
    for (const prim of mesh.listPrimitives()) {
      const tangent = prim.getAttribute('TANGENT');
      if (!tangent) continue;
      for (let i = 0; i < tangent.getCount(); i++) {
        tangent.getElement(i, el);
        if (Math.hypot(el[0], el[1], el[2]) < 1e-4) return true;
      }
    }
  }
  return false;
}

/** Textura embutida que não é WebP vira WebP sem perda; maior que o limite é reduzida (q 90; dado: sem perda). */
async function compressTextures(doc, limit) {
  let changed = 0;
  for (const texture of doc.getRoot().listTextures()) {
    const mime = texture.getMimeType();
    const image = texture.getImage();
    if (!image || mime === 'image/ktx2') continue;
    const meta = await sharp(Buffer.from(image)).metadata();
    const resize = Math.max(meta.width, meta.height) > limit;
    if (mime === 'image/webp' && !resize) continue;
    // Normal map e afins são dado, não cor: nunca com perda
    const data = listTextureSlots(texture).some((slot) => !/baseColor|emissive|diffuse/i.test(slot));
    let pipe = sharp(Buffer.from(image));
    if (resize) pipe = pipe.resize(limit, limit, { fit: 'inside' });
    const webp = await pipe.webp(resize && !data ? { quality: 90, effort: 6 } : { lossless: true, effort: 6 }).toBuffer();
    texture.setImage(new Uint8Array(webp)).setMimeType('image/webp');
    if (texture.getURI()) texture.setURI(texture.getURI().replace(/\.\w+$/, '.webp'));
    changed++;
  }
  if (changed) doc.createExtension(EXTTextureWebP).setRequired(true);
  return changed;
}

async function optimizeModel(path) {
  const rel = relative(join(dist, 'assets/models'), path);
  const original = readFileSync(path);
  const doc = await io.readBinary(new Uint8Array(original));
  if (doc.getRoot().listExtensionsUsed().some((e) => e.extensionName === 'EXT_meshopt_compression')) {
    return { rel, before: original.length, after: original.length, note: 'já otimizado' };
  }
  doc.setLogger(quietLogger);
  const before = summarize(doc);
  const high = HIGH_PRECISION.has(rel) || hasNullTangents(doc);
  await doc.transform(
    // keepUniqueNames: as construções trocam o material pelo nome (render/architecture-materials.ts);
    // dois materiais iguais com nomes diferentes não podem virar um
    dedup({ keepUniqueNames: true }),
    // keepLeaves: nós vazios são encaixes (mão, sinos, _detail); keepAttributes: o UV de uma malha sem
    // textura no .glb serve à textura compartilhada; keepExtras: as propriedades do Blender
    prune({ keepLeaves: true, keepAttributes: true, keepExtras: true, keepSolidTextures: true }),
    weld(),
    reorder({ encoder: MeshoptEncoder, target: 'size' }),
    quantize({
      pattern: high ? QUANTIZE_PATTERN_HIGH : QUANTIZE_PATTERN,
      quantizeNormal: 12,
      // A cor de vértice é a oclusão assada (kit 2), gravada em 16 bits pelo Blender; em 8 bits o erro
      // máximo é 1/510 linear, ~1/255 no sRGB mesmo no escuro. Corta ~13% das construções
      quantizeColor: 8,
      // Os pesos da pele ficam em 16 bits: as dobras das Nagis são finas
      quantizeWeight: 16,
    }),
  );
  const textures = await compressTextures(doc, TEXTURE_MAX_BY_FILE[rel] ?? TEXTURE_MAX);
  doc
    .createExtension(EXTMeshoptCompression)
    .setRequired(true)
    // FILTER: normais e tangentes no filtro octaédrico de 8 bits; QUANTIZE: sem filtro (as normais já
    // estão em 12 bits e uma tangente nula continua nula para o repairTangents a refazer)
    .setEncoderOptions({ method: high ? EXTMeshoptCompression.EncoderMethod.QUANTIZE : EXTMeshoptCompression.EncoderMethod.FILTER });
  const written = await io.writeBinary(doc);

  // Relê o que foi escrito (decodificando o Meshopt) e compara com o original
  const check = await io.readBinary(written);
  check.setLogger(quietLogger);
  const diff = differences(before, summarize(check));
  if (diff.length) throw new Error(`${rel}: a otimização mudou o modelo:\n  ${diff.slice(0, 12).join('\n  ')}`);

  if (written.length >= original.length) return { rel, before: original.length, after: original.length, note: 'mantido (não diminuiu)' };
  writeFileSync(path, written);
  return { rel, before: original.length, after: written.length, note: [high ? 'normais 12 bits' : '', textures ? `${textures} textura(s) → WebP` : ''].filter(Boolean).join(', ') };
}

const quietLogger = { debug() {}, info() {}, warn() {}, error: (m) => console.error(m) };

const models = walk(join(dist, 'assets/models'), (n) => n.endsWith('.glb'));
const modelResults = await pool(models, Math.min(6, availableParallelism()), optimizeModel);
const modelBefore = modelResults.reduce((s, r) => s + r.before, 0);
const modelAfter = modelResults.reduce((s, r) => s + r.after, 0);

// ---------------------------------------------------------------------------------------------------
// 2. Texturas compartilhadas

/** Os pixels RGBA de uma imagem (para conferir que o WebP sem perda é igual ao PNG). */
const pixels = (input) => sharp(input).ensureAlpha().raw().toBuffer();

const ktx2 = process.env.MINASOKO_KTX2 === '1';
if (ktx2 && spawnSync('toktx', ['--version']).error) {
  console.error(
    'optimize-assets: MINASOKO_KTX2=1 pede o toktx (KTX-Software 4.x) no PATH.\n' +
      '  CI (Ubuntu): baixe o .deb de https://github.com/KhronosGroup/KTX-Software/releases e `sudo apt-get install -y ./KTX-Software-*.deb`\n' +
      '  macOS: `brew install ktx-software` ou o .pkg da mesma página',
  );
  process.exit(1);
}

/**
 * KTX2 (opcional, só com MINASOKO_KTX2=1): cor em ETC1S, normal map em UASTC, com mipmaps. Os .ktx2
 * ficam ao lado dos WebP para o comparativo lado a lado; o jogo só passa a pedi-los depois que o
 * visual for aprovado (o retrô não pode borrar). O chão (`terrain-*`) é lido com flipY no
 * TextureLoader e o KTX2 não vira: a imagem já sai virada (--lower_left_maps_to_s0t0).
 * Não testado nesta máquina (sem o toktx).
 */
function toKtx2(png) {
  const name = png.split('/').pop().replace(/\.png$/, '');
  const normal = name.endsWith('-normal');
  const args = ['--t2', '--genmipmap'];
  if (normal) args.push('--encode', 'uastc', '--uastc_quality', '2', '--zcmp', '19', '--assign_oetf', 'linear');
  else args.push('--encode', 'etc1s', '--clevel', '4', '--qlevel', '255', '--assign_oetf', 'srgb');
  if (name.startsWith('terrain-')) args.push('--lower_left_maps_to_s0t0');
  const out = png.replace(/\.png$/, '.ktx2');
  const run = spawnSync('toktx', [...args, out, png], { stdio: 'inherit' });
  if (run.status !== 0) throw new Error(`toktx falhou em ${name}`);
  return statSync(out).size;
}

const pngs = walk(join(dist, 'assets/textures'), (n) => n.endsWith('.png'));
const textureResults = await pool(pngs, Math.min(6, availableParallelism()), async (png) => {
  const source = readFileSync(png);
  const webp = await sharp(source).webp({ lossless: true, effort: 6 }).toBuffer();
  const [a, b] = await Promise.all([pixels(source), pixels(webp)]);
  if (!a.equals(b)) throw new Error(`${png}: o WebP sem perda não ficou igual ao PNG`);
  const ktx = ktx2 ? toKtx2(png) : 0;
  writeFileSync(png.replace(/\.png$/, '.webp'), webp);
  unlinkSync(png);
  return { before: source.length, after: webp.length, ktx };
});
const texBefore = textureResults.reduce((s, r) => s + r.before, 0);
const texAfter = textureResults.reduce((s, r) => s + r.after, 0);
const texKtx = textureResults.reduce((s, r) => s + r.ktx, 0);

// ---------------------------------------------------------------------------------------------------
// 3. Source maps fora do dist  ·  4. cópia antiga do transcoder

rmSync(mapsDir, { recursive: true, force: true });
const maps = walk(dist, (n) => n.endsWith('.map'));
let mapBytes = 0;
for (const map of maps) {
  const target = join(mapsDir, relative(dist, map));
  mkdirSync(dirname(target), { recursive: true });
  mapBytes += statSync(map).size;
  renameSync(map, target);
}
const oldBasis = join(dist, 'basis');
const hadBasis = existsSync(oldBasis);
if (hadBasis) rmSync(oldBasis, { recursive: true, force: true });

// ---------------------------------------------------------------------------------------------------
// Relatório

const top = [...modelResults].sort((a, b) => b.before - b.after - (a.before - a.after)).slice(0, 8);
console.log(`\noptimize-assets (${((performance.now() - started) / 1000).toFixed(1)} s)`);
console.log(`  modelos:   ${models.length} .glb, ${mb(modelBefore)} → ${mb(modelAfter)} (−${(100 - (modelAfter / modelBefore) * 100).toFixed(0)}%)`);
for (const r of top) console.log(`    ${r.rel.padEnd(28)} ${kb(r.before).padStart(8)} → ${kb(r.after).padStart(8)}  ${r.note}`);
for (const r of modelResults.filter((r) => r.note.startsWith('mantido') || r.note.startsWith('já'))) console.log(`    ${r.rel}: ${r.note}`);
console.log(`  texturas:  ${pngs.length} PNG → WebP sem perda, ${mb(texBefore)} → ${mb(texAfter)}${ktx2 ? ` (KTX2 ao lado: ${mb(texKtx)})` : ''}`);
const mapsShown = relative(process.cwd(), mapsDir).startsWith('..') ? mapsDir : relative(process.cwd(), mapsDir);
console.log(`  source maps: ${maps.length} (${mb(mapBytes)}) movidos para ${mapsShown}`);
if (process.env.MINASOKO_OPTIMIZE_REPORT) {
  // Tabela completa por modelo (para medir antes/depois)
  writeFileSync(process.env.MINASOKO_OPTIMIZE_REPORT, JSON.stringify({ models: modelResults, textures: { before: texBefore, after: texAfter, ktx2: texKtx } }, null, 1));
}
if (hadBasis) console.log('  dist/basis (cópia antiga do transcoder) apagado');
