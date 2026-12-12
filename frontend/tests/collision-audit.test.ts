import { writeFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { BUILDINGS } from '../src/world/buildings';
import { glbExists, modelPath, nodeNames, readGlb, readMesh, triangleCount } from './support/glb';

/**
 * Auditoria da colisão das construções e props: compara, peça por peça, a malha visível com a
 * colisão `<peça>_col`, olhando de cima e dos quatro lados (como raios paralelos que param na
 * primeira superfície). Aponta onde a Nagi afunda ou atravessa o que se vê (o visível passa da
 * colisão) e onde ela bate no ar (a colisão passa do visível).
 *
 * Não roda no `npm test`. Rodar com:
 *   COLLISION_AUDIT=/caminho/relatorio.md npx vitest run collision-audit
 * (COLLISION_AUDIT=1 só imprime no terminal.)
 */
const OUT = process.env.COLLISION_AUDIT;

/** Lado da célula da grade (m). */
const CELL = 0.2;
/** Diferença a partir da qual a célula conta (m). */
const TOL = 0.3;
/** Grupos menores que isso (células) ficam fora do relatório. */
const MIN_CELLS = 3;

/** Triângulo: 9 números (três vértices) e o material. */
type Tri = number[] & { mat?: string };

function triangles(mesh: { positions: number[]; indices: number[]; materials: string[] }): Tri[] {
  const out: Tri[] = [];
  const p = mesh.positions;
  for (let i = 0; i < mesh.indices.length; i += 3) {
    const t: Tri = [];
    for (let k = 0; k < 3; k++) {
      const v = mesh.indices[i + k] * 3;
      t.push(p[v], p[v + 1], p[v + 2]);
    }
    t.mat = mesh.materials[i / 3];
    out.push(t);
  }
  return out;
}

/** Material da superfície que o raio encontra primeiro em cada célula (preenchido por `project`). */
type MatMap = Map<string, string>;

/**
 * Projeção ao longo do eixo `axis`, vindo do lado `sign`: para cada célula do plano dos outros
 * dois eixos, a coordenada da primeira superfície que um raio encontra (a mais para o lado `sign`).
 */
function project(tris: Tri[], axis: number, sign: number, mats?: MatMap): Map<string, number> {
  const [ua, va] = [0, 1, 2].filter((a) => a !== axis);
  const out = new Map<string, number>();
  for (const t of tris) {
    const u = [t[ua], t[3 + ua], t[6 + ua]];
    const v = [t[va], t[3 + va], t[6 + va]];
    const w = [t[axis], t[3 + axis], t[6 + axis]];
    const den = (v[1] - v[2]) * (u[0] - u[2]) + (u[2] - u[1]) * (v[0] - v[2]);
    if (Math.abs(den) < 1e-12) continue; // de perfil para esse raio
    const i0 = Math.ceil(Math.min(...u) / CELL);
    const i1 = Math.floor(Math.max(...u) / CELL);
    const j0 = Math.ceil(Math.min(...v) / CELL);
    const j1 = Math.floor(Math.max(...v) / CELL);
    for (let i = i0; i <= i1; i++) {
      for (let j = j0; j <= j1; j++) {
        const x = i * CELL;
        const y = j * CELL;
        const a = ((v[1] - v[2]) * (x - u[2]) + (u[2] - u[1]) * (y - v[2])) / den;
        const b = ((v[2] - v[0]) * (x - u[2]) + (u[0] - u[2]) * (y - v[2])) / den;
        const c = 1 - a - b;
        if (a < -1e-6 || b < -1e-6 || c < -1e-6) continue;
        const d = sign * (a * w[0] + b * w[1] + c * w[2]);
        const key = `${i},${j}`;
        const prev = out.get(key);
        if (prev === undefined || d > prev) {
          out.set(key, d);
          mats?.set(key, t.mat ?? '');
        }
      }
    }
  }
  return out;
}

interface Cluster {
  view: string;
  kind: 'atravessa' | 'no ar' | 'sem colisão';
  cells: number;
  worst: number;
  fromDetail: boolean;
  /** Material visível na pior célula. */
  mat: string;
  box: [number, number, number, number]; // u0, u1, v0, v1
}

const VIEWS: { name: string; axis: number; sign: number; plane: [string, string] }[] = [
  { name: 'de cima', axis: 1, sign: 1, plane: ['x', 'z'] },
  { name: 'de +x', axis: 0, sign: 1, plane: ['y', 'z'] },
  { name: 'de -x', axis: 0, sign: -1, plane: ['y', 'z'] },
  { name: 'de +z', axis: 2, sign: 1, plane: ['x', 'y'] },
  { name: 'de -z', axis: 2, sign: -1, plane: ['x', 'y'] },
];

function audit(main: Tri[], detail: Tri[], col: Tri[]): Cluster[] {
  const clusters: Cluster[] = [];
  for (const view of VIEWS) {
    const mats: MatMap = new Map();
    const all = project([...main, ...detail], view.axis, view.sign, mats);
    const mainOnly = project(main, view.axis, view.sign);
    const c = project(col, view.axis, view.sign);
    const flagged = new Map<string, { kind: Cluster['kind']; diff: number; detail: boolean }>();
    const top = view.axis === 1;
    for (const [key, vis] of all) {
      let cv = near(c, key);
      // De cima, sem colisão embaixo, ela pisa no chão (y = 0)
      if (cv === undefined && top) cv = 0;
      if (cv === undefined) {
        // Nenhum sólido nessa linha: a Nagi passa reto pelo que se vê. Coisa rente ao chão
        // (até 0,35 m, o degrau sobe sozinho) não conta.
        const [i, j] = key.split(',').map(Number);
        const y = (view.axis === 0 ? i : j) * CELL; // altura da linha (eixo y do plano)
        if (y < 0.35) continue;
        flagged.set(key, { kind: 'sem colisão', diff: Infinity, detail: !mainOnly.has(key) });
        continue;
      }
      if (top && vis < 0.35 && cv < 0.35) continue;
      const diff = vis - cv;
      if (diff > TOL) {
        const m = near(mainOnly, key);
        flagged.set(key, { kind: 'atravessa', diff, detail: m === undefined || m - cv <= TOL });
      }
    }
    for (const [key, cv] of c) {
      const vis = near(all, key);
      if (vis === undefined) {
        if (!(top && cv < 0.05)) flagged.set(key, { kind: 'no ar', diff: Infinity, detail: false });
      } else if (cv - vis > TOL) {
        flagged.set(key, { kind: 'no ar', diff: cv - vis, detail: false });
      }
    }
    // Agrupa células vizinhas do mesmo tipo
    const seen = new Set<string>();
    for (const [start, f0] of flagged) {
      if (seen.has(start)) continue;
      const stack = [start];
      seen.add(start);
      const cl: Cluster = { view: view.name, kind: f0.kind, cells: 0, worst: 0, fromDetail: true, mat: '', box: [Infinity, -Infinity, Infinity, -Infinity] };
      while (stack.length) {
        const key = stack.pop()!;
        const f = flagged.get(key)!;
        const [i, j] = key.split(',').map(Number);
        cl.cells++;
        if (f.diff >= cl.worst) {
          cl.worst = f.diff;
          cl.mat = mats.get(key) ?? cl.mat;
        }
        cl.fromDetail &&= f.detail;
        cl.box = [Math.min(cl.box[0], i * CELL), Math.max(cl.box[1], i * CELL), Math.min(cl.box[2], j * CELL), Math.max(cl.box[3], j * CELL)];
        for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          const n = `${i + di},${j + dj}`;
          if (!seen.has(n) && flagged.get(n)?.kind === f0.kind) {
            seen.add(n);
            stack.push(n);
          }
        }
      }
      // Faixa de uma célula só é borda (arredondamento da grade), não buraco de verdade
      const thin = cl.box[1] - cl.box[0] < CELL / 2 || cl.box[3] - cl.box[2] < CELL / 2;
      if (cl.cells >= MIN_CELLS && !thin) clusters.push(cl);
    }
  }
  return clusters.sort((a, b) => b.cells * Math.min(b.worst, 3) - a.cells * Math.min(a.worst, 3));
}

/** Valor da célula ou, se ela não tem, o maior das oito vizinhas (tira o serrilhado das bordas). */
function near(map: Map<string, number>, key: string): number | undefined {
  const v = map.get(key);
  if (v !== undefined) return v;
  const [i, j] = key.split(',').map(Number);
  let best: number | undefined;
  for (let di = -1; di <= 1; di++) {
    for (let dj = -1; dj <= 1; dj++) {
      const n = map.get(`${i + di},${j + dj}`);
      if (n !== undefined && (best === undefined || n > best)) best = n;
    }
  }
  return best;
}

const fmt = (n: number) => (Number.isFinite(n) ? n.toFixed(2) : '—');

describe.skipIf(!OUT)('auditoria da colisão (malha visível × colisão)', () => {
  it('relatório', { timeout: 600_000 }, () => {
    const lines: string[] = [
      '# Auditoria de colisão',
      '',
      `Grade de ${CELL} m, diferença mínima ${TOL} m, grupos de ${MIN_CELLS}+ células.`,
      '"atravessa": o visível passa da colisão (afunda/entra); "sem colisão": nenhum sólido na linha;',
      '"no ar": a colisão passa do visível. "detalhe" = só o nó `_detail` causa.',
      '',
      '| peça | vista | tipo | área m² | pior m | detalhe | material | faixa (eixos do plano) | tris col |',
      '|---|---|---|---|---|---|---|---|---|',
    ];
    for (const name of BUILDINGS) {
      const path = modelPath(name);
      if (!glbExists(path)) continue;
      const glb = readGlb(path);
      const names = nodeNames(glb);
      for (const piece of names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail'))) {
        const main = triangles(readMesh(glb, piece));
        const detail = names.includes(`${piece}_detail`) ? triangles(readMesh(glb, `${piece}_detail`)) : [];
        const col = triangles(readMesh(glb, `${piece}_col`));
        const colTris = triangleCount(glb, `${piece}_col`);
        for (const cl of audit(main, detail, col)) {
          const plane = VIEWS.find((v) => v.name === cl.view)!.plane;
          const [u0, u1, v0, v1] = cl.box;
          lines.push(
            `| ${name}/${piece} | ${cl.view} | ${cl.kind} | ${(cl.cells * CELL * CELL).toFixed(2)} | ${fmt(cl.worst)} | ` +
              `${cl.fromDetail ? 'sim' : ''} | ${cl.mat} | ${plane[0]} ${u0.toFixed(1)}…${u1.toFixed(1)}, ${plane[1]} ${v0.toFixed(1)}…${v1.toFixed(1)} | ${colTris} |`,
          );
        }
      }
    }
    const report = lines.join('\n');
    if (OUT && OUT !== '1') writeFileSync(OUT, report + '\n');
    else console.log(report);
    expect(lines.length).toBeGreaterThan(8);
  });
});
