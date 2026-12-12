import { RAPIER, type Physics } from '../core/physics';

export type HeightFn = (x: number, z: number) => number;

/**
 * Terreno em grade: amostra uma função de altura e guarda os valores. A malha desenhada
 * (terrain-mesh.ts), a colisão (heightfield do Rapier) e a água leem esta mesma grade, com os
 * mesmos triângulos, então o que se vê é exatamente onde se pisa.
 *
 * A grade é quadrada, centrada em `center` (a origem, se não for dito). O vértice (ix, iz) fica em
 * x = minX + ix * step, z = minZ + iz * step.
 * Cada célula é cortada pela diagonal que liga (ix, iz+1) a (ix+1, iz), como no Rapier.
 */
export class Terrain {
  /** Vértices por lado (células + 1). */
  readonly side: number;
  /** Tamanho de uma célula (m). */
  readonly step: number;
  /** Alturas, índice = ix + iz * side. */
  readonly heights: Float32Array;
  /** Os limites do mapa (m). */
  readonly minX: number;
  readonly maxX: number;
  readonly minZ: number;
  readonly maxZ: number;

  constructor(
    readonly size: number,
    readonly cells: number,
    heightFn: HeightFn,
    readonly center: { readonly x: number; readonly z: number } = { x: 0, z: 0 },
  ) {
    this.side = cells + 1;
    this.step = size / cells;
    this.minX = center.x - size / 2;
    this.maxX = center.x + size / 2;
    this.minZ = center.z - size / 2;
    this.maxZ = center.z + size / 2;
    this.heights = new Float32Array(this.side * this.side);
    for (let iz = 0; iz < this.side; iz++) {
      for (let ix = 0; ix < this.side; ix++) {
        this.heights[ix + iz * this.side] = heightFn(this.coordX(ix), this.coordZ(iz));
      }
    }
  }

  /** Posição x de uma coluna da grade. */
  coordX(ix: number): number {
    return this.minX + ix * this.step;
  }

  /** Posição z de uma linha da grade. */
  coordZ(iz: number): number {
    return this.minZ + iz * this.step;
  }

  /** Os limites do mapa, num objeto só. */
  get bounds(): { minX: number; maxX: number; minZ: number; maxZ: number } {
    return { minX: this.minX, maxX: this.maxX, minZ: this.minZ, maxZ: this.maxZ };
  }

  /** O ponto está dentro do mapa, a pelo menos `margin` metros da borda? */
  inside(x: number, z: number, margin = 0): boolean {
    return x >= this.minX + margin && x <= this.maxX - margin && z >= this.minZ + margin && z <= this.maxZ - margin;
  }

  /** O ponto, preso dentro do mapa a pelo menos `margin` metros da borda. */
  clampX(x: number, margin = 0): number {
    return Math.min(this.maxX - margin, Math.max(this.minX + margin, x));
  }

  clampZ(z: number, margin = 0): number {
    return Math.min(this.maxZ - margin, Math.max(this.minZ + margin, z));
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
    return this.inside(x, z);
  }

  /** Altura do chão em qualquer ponto, interpolada pelos mesmos triângulos da malha. */
  heightAt(x: number, z: number): number {
    const gx = Math.min(this.cells - 1e-6, Math.max(0, (x - this.minX) / this.step));
    const gz = Math.min(this.cells - 1e-6, Math.max(0, (z - this.minZ) / this.step));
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
    desc.setTranslation(this.center.x, 0, this.center.z);
    return physics.world.createCollider(desc);
  }

  /**
   * Onde a água de nível `level` chega a partir de um ponto: preenche os vértices vizinhos que
   * estão abaixo do nível (como despejar água ali). Devolve uma máscara por vértice (1 = molhado).
   */
  flood(level: number, seedX: number, seedZ: number): Uint8Array {
    const mask = new Uint8Array(this.heights.length);
    const sx = Math.round((seedX - this.minX) / this.step);
    const sz = Math.round((seedZ - this.minZ) / this.step);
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
