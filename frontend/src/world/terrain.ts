import { RAPIER, type Physics } from '../core/physics';

export type HeightFn = (x: number, z: number) => number;

/**
 * Terreno em grade: amostra uma função de altura e guarda os valores. A malha desenhada
 * (terrain-mesh.ts), a colisão (heightfield do Rapier) e a água leem esta mesma grade, com os
 * mesmos triângulos, então o que se vê é exatamente onde se pisa.
 *
 * A grade é quadrada, centrada na origem. Vértice (ix, iz) fica em x = -size/2 + ix * step.
 * Cada célula é cortada pela diagonal que liga (ix, iz+1) a (ix+1, iz), como no Rapier.
 */
export class Terrain {
  /** Vértices por lado (células + 1). */
  readonly side: number;
  /** Tamanho de uma célula (m). */
  readonly step: number;
  /** Alturas, índice = ix + iz * side. */
  readonly heights: Float32Array;

  constructor(
    readonly size: number,
    readonly cells: number,
    heightFn: HeightFn,
  ) {
    this.side = cells + 1;
    this.step = size / cells;
    this.heights = new Float32Array(this.side * this.side);
    for (let iz = 0; iz < this.side; iz++) {
      for (let ix = 0; ix < this.side; ix++) {
        this.heights[ix + iz * this.side] = heightFn(this.coord(ix), this.coord(iz));
      }
    }
  }

  /** Posição (x ou z) de um índice da grade. */
  coord(i: number): number {
    return -this.size / 2 + i * this.step;
  }

  index(ix: number, iz: number): number {
    return ix + iz * this.side;
  }

  /** Altura no vértice, com os índices presos dentro da grade. */
  vertexHeight(ix: number, iz: number): number {
    const cx = Math.min(this.cells, Math.max(0, ix));
    const cz = Math.min(this.cells, Math.max(0, iz));
    return this.heights[cx + cz * this.side];
  }

  contains(x: number, z: number): boolean {
    const half = this.size / 2;
    return x >= -half && x <= half && z >= -half && z <= half;
  }

  /** Altura do chão em qualquer ponto, interpolada pelos mesmos triângulos da malha. */
  heightAt(x: number, z: number): number {
    const gx = Math.min(this.cells - 1e-6, Math.max(0, (x + this.size / 2) / this.step));
    const gz = Math.min(this.cells - 1e-6, Math.max(0, (z + this.size / 2) / this.step));
    const ix = Math.floor(gx);
    const iz = Math.floor(gz);
    const fx = gx - ix;
    const fz = gz - iz;
    const h00 = this.heights[ix + iz * this.side];
    const h10 = this.heights[ix + 1 + iz * this.side];
    const h01 = this.heights[ix + (iz + 1) * this.side];
    const h11 = this.heights[ix + 1 + (iz + 1) * this.side];
    // Diagonal (0,1)–(1,0): o triângulo de cima contém (0,0); o de baixo, (1,1)
    return fx + fz <= 1 ? h00 + (h10 - h00) * fx + (h01 - h00) * fz : h11 + (h01 - h11) * (1 - fx) + (h10 - h11) * (1 - fz);
  }

  /** Normal suave do vértice (diferenças centrais), como [nx, ny, nz]. */
  vertexNormal(ix: number, iz: number): [number, number, number] {
    const dx = (this.vertexHeight(ix + 1, iz) - this.vertexHeight(ix - 1, iz)) / (2 * this.step);
    const dz = (this.vertexHeight(ix, iz + 1) - this.vertexHeight(ix, iz - 1)) / (2 * this.step);
    const len = Math.hypot(dx, 1, dz);
    return [-dx / len, 1 / len, -dz / len];
  }

  /** Inclinação do chão em graus (0 = plano). */
  slopeAt(x: number, z: number): number {
    const e = this.step * 0.5;
    const dx = (this.heightAt(x + e, z) - this.heightAt(x - e, z)) / (2 * e);
    const dz = (this.heightAt(x, z + e) - this.heightAt(x, z - e)) / (2 * e);
    return (Math.atan(Math.hypot(dx, dz)) * 180) / Math.PI;
  }

  /** Colisor fixo com a mesma grade. */
  addCollider(physics: Physics): RAPIER.Collider {
    // O Rapier guarda a matriz por colunas: linha = z, coluna = x
    const m = new Float32Array(this.side * this.side);
    for (let iz = 0; iz < this.side; iz++) {
      for (let ix = 0; ix < this.side; ix++) m[iz + ix * this.side] = this.heights[ix + iz * this.side];
    }
    const desc = RAPIER.ColliderDesc.heightfield(this.cells, this.cells, m, { x: this.size, y: 1, z: this.size });
    return physics.world.createCollider(desc);
  }

  /**
   * Onde a água de nível `level` chega a partir de um ponto: preenche os vértices vizinhos que
   * estão abaixo do nível (como despejar água ali). Devolve uma máscara por vértice (1 = molhado).
   */
  flood(level: number, seedX: number, seedZ: number): Uint8Array {
    const mask = new Uint8Array(this.heights.length);
    const sx = Math.round((seedX + this.size / 2) / this.step);
    const sz = Math.round((seedZ + this.size / 2) / this.step);
    if (sx < 0 || sz < 0 || sx > this.cells || sz > this.cells || this.heights[this.index(sx, sz)] >= level) return mask;
    const stack = [this.index(sx, sz)];
    mask[stack[0]] = 1;
    while (stack.length > 0) {
      const i = stack.pop()!;
      const ix = i % this.side;
      const iz = (i - ix) / this.side;
      for (const [nx, nz] of [
        [ix - 1, iz],
        [ix + 1, iz],
        [ix, iz - 1],
        [ix, iz + 1],
      ]) {
        if (nx < 0 || nz < 0 || nx > this.cells || nz > this.cells) continue;
        const n = this.index(nx, nz);
        if (mask[n] === 0 && this.heights[n] < level) {
          mask[n] = 1;
          stack.push(n);
        }
      }
    }
    return mask;
  }
}
