import * as THREE from 'three';
import type { Assets } from '../core/assets';
import { applyRetroMaterials } from '../render/retro-material';

/**
 * A arte dos itens: cada item com modelo (tools/blender/build-item-<id>.py) tem um .glb, um ícone
 * renderizado dele e as medidas em data/item-art/<id>.json. Item sem arte continua com o kanji
 * (data/items.ts, `icon`).
 */
export interface ItemArtMeta {
  /** Tamanho da caixa do modelo (x, y, z), em metros. */
  size: [number, number, number];
  /** Centro da caixa, no espaço do modelo. */
  center: [number, number, number];
  /** Onde a mão da Nagi segura, no espaço do modelo. */
  grip: [number, number, number];
  triangles: number;
}

const META: Record<string, ItemArtMeta> = Object.fromEntries(
  Object.entries(import.meta.glob<ItemArtMeta>('../data/item-art/*.json', { eager: true, import: 'default' })).map(([path, meta]) => [
    path.slice(path.lastIndexOf('/') + 1, -'.json'.length),
    meta,
  ]),
);

/**
 * Modelos que saem pelo mesmo kit dos itens mas não são itens do catálogo (não vão para o inventário
 * nem usam o ícone): peças que o jogo põe na cena, como o dardo em voo da zarabatana.
 */
export const MODEL_ONLY_ART: readonly string[] = ['sleep-dart-flight'];

/** As medidas do modelo do item, se ele tiver arte. */
export function itemArt(id: string): ItemArtMeta | undefined {
  return META[id];
}

/** Os itens que têm arte. */
export function itemsWithArt(): string[] {
  return Object.keys(META);
}

/** O ícone do item (PNG com fundo transparente), ou null se ele ainda é só um kanji. */
export function itemIconUrl(id: string): string | null {
  return META[id] ? `/assets/icons/items/${id}.png` : null;
}

export function itemModelUrl(id: string): string {
  return `/assets/models/items/${id}.glb`;
}

/**
 * Mostra o item num elemento da tela (barra, mochila, mão): o ícone, se houver, ou o kanji. `icon`
 * é o kanji do catálogo; `id` vazio limpa o elemento.
 */
export function paintItemIcon(el: HTMLElement, id: string | null, icon: string): void {
  const url = id ? itemIconUrl(id) : null;
  el.classList.toggle('item-art', !!url);
  if (url) {
    el.textContent = '';
    el.style.backgroundImage = `url("${url}")`;
  } else {
    el.textContent = id ? icon : '';
    el.style.backgroundImage = '';
  }
}

/**
 * Os modelos dos itens, carregados uma vez. `instance` devolve uma cópia (geometria e material
 * divididos) com o ponto escolhido na origem: o centro da caixa (`'center'`) ou o ponto de pegar
 * (`'grip'`).
 */
export class ItemModels {
  private readonly sources = new Map<string, THREE.Object3D>();

  /** Carrega todos os modelos que existem; um que falhe só fica de fora (o item volta ao kanji). */
  async load(assets: Assets): Promise<void> {
    await Promise.all(
      itemsWithArt().map((id) =>
        assets
          .loadGLTF(itemModelUrl(id))
          .then((gltf) => {
            const root = gltf.scene;
            applyRetroMaterials(root);
            this.sources.set(id, root);
          })
          .catch((err) => console.warn(`Modelo do item ${id} não carregou`, err)),
      ),
    );
  }

  has(id: string): boolean {
    return this.sources.has(id);
  }

  instance(id: string, anchor: 'center' | 'grip' = 'center'): THREE.Object3D | null {
    const source = this.sources.get(id);
    const meta = META[id];
    if (!source || !meta) return null;
    const holder = new THREE.Group();
    holder.name = `item-${id}`;
    const model = source.clone(true);
    const [x, y, z] = anchor === 'grip' ? meta.grip : meta.center;
    model.position.set(-x, -y, -z);
    holder.add(model);
    return holder;
  }
}
