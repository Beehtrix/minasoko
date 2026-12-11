import * as THREE from 'three';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { palette } from '../data/palette';
import { glslNoise } from './glsl-noise';

/**
 * Contorno de pincel por "casco invertido": uma cópia da malha, expandida pelas normais,
 * desenhando só as faces de trás. A espessura varia com ruído (traço de pincel)
 * e é maior na parte de baixo dos objetos.
 */
export const outlineUniforms = {
  uScale: { value: 1 },
  uColor: { value: new THREE.Color(palette.ink) },
};

const outlines: THREE.Mesh[] = [];
const geometryCache = new WeakMap<THREE.BufferGeometry, THREE.BufferGeometry>();
const materialCache = new Map<number, THREE.ShaderMaterial>();

const vertexShader = /* glsl */ `
#include <common>
#include <fog_pars_vertex>
uniform float uWidth;
uniform float uScale;
${glslNoise}
void main() {
  vec3 wp = (modelMatrix * vec4(position, 1.0)).xyz;
  vec3 wn = normalize(mat3(modelMatrix) * normal);
  float brush = 0.35 + 1.3 * valueNoise(wp * 3.0);
  float bottom = 1.0 + 0.6 * saturate(-wn.y);
  wp += wn * uWidth * uScale * brush * bottom;
  vec4 mvPosition = viewMatrix * vec4(wp, 1.0);
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}
`;

const fragmentShader = /* glsl */ `
#include <common>
#include <fog_pars_fragment>
uniform vec3 uColor;
void main() {
  gl_FragColor = vec4(uColor, 1.0);
  #include <colorspace_fragment>
  #include <fog_fragment>
}
`;

function outlineGeometry(src: THREE.BufferGeometry): THREE.BufferGeometry {
  let g = geometryCache.get(src);
  if (!g) {
    const clone = src.clone();
    for (const name of Object.keys(clone.attributes)) if (name !== 'position') clone.deleteAttribute(name);
    g = mergeVertices(clone); // normais suavizadas: sem buracos nas quinas
    g.computeVertexNormals();
    clone.dispose();
    geometryCache.set(src, g);
  }
  return g;
}

function outlineMaterial(width: number): THREE.ShaderMaterial {
  let m = materialCache.get(width);
  if (!m) {
    m = new THREE.ShaderMaterial({
      uniforms: {
        ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog),
        uWidth: { value: width },
        uScale: outlineUniforms.uScale,
        uColor: outlineUniforms.uColor,
      },
      vertexShader,
      fragmentShader,
      side: THREE.BackSide,
      fog: true,
    });
    materialCache.set(width, m);
  }
  return m;
}

/** Adiciona contorno a uma malha (como filho, herda a transformação). */
export function addInkOutline(mesh: THREE.Mesh, width = 0.025): THREE.Mesh {
  const o = new THREE.Mesh(outlineGeometry(mesh.geometry), outlineMaterial(width));
  o.castShadow = false;
  o.receiveShadow = false;
  o.raycast = () => {};
  mesh.add(o);
  outlines.push(o);
  return o;
}

export function setOutlinesVisible(visible: boolean): void {
  for (const o of outlines) o.visible = visible;
}
