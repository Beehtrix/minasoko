"""
Texturas procedurais pintadas com numpy, usando ruído de Perlin (gradiente) e fBm.
O ruído pode ser periódico em u, para a textura fechar sem emenda em volta de braços e pernas.
"""
import bpy
import numpy as np

_PERMS = {}
_GX = np.array([1, -1, 0, 0, 0.7071, -0.7071, 0.7071, -0.7071])
_GY = np.array([0, 0, 1, -1, 0.7071, 0.7071, -0.7071, -0.7071])


def _perm(seed):
    if seed not in _PERMS:
        p = np.random.default_rng(seed).permutation(256)
        _PERMS[seed] = np.concatenate([p, p])
    return _PERMS[seed]


def perlin2(x, y, period=(None, None), seed=0):
    """Perlin noise 2D vetorizado, saída aproximada em [-1, 1]. `period` (inteiros) faz o ruído repetir."""
    p = _perm(seed)
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    xf = x - xi
    yf = y - yi

    def wrap(i, per):
        return (i % per if per else i) & 255

    x0, x1 = wrap(xi, period[0]), wrap(xi + 1, period[0])
    y0, y1 = wrap(yi, period[1]), wrap(yi + 1, period[1])

    def g(xx, yy, dx, dy):
        h = p[p[xx] + yy] & 7
        return _GX[h] * dx + _GY[h] * dy

    u = xf * xf * xf * (xf * (xf * 6 - 15) + 10)
    v = yf * yf * yf * (yf * (yf * 6 - 15) + 10)
    a = g(x0, y0, xf, yf) * (1 - u) + g(x1, y0, xf - 1, yf) * u
    b = g(x0, y1, xf, yf - 1) * (1 - u) + g(x1, y1, xf - 1, yf - 1) * u
    return (a * (1 - v) + b * v) * 1.41


def fbm2(x, y, octaves=4, period=(None, None), seed=0, gain=0.5):
    total = np.zeros_like(x, dtype=np.float64)
    amp, norm, f = 1.0, 0.0, 1
    for o in range(octaves):
        per = (period[0] * f if period[0] else None, period[1] * f if period[1] else None)
        total += amp * perlin2(x * f, y * f, per, seed + o * 17)
        norm += amp
        amp *= gain
        f *= 2
    return total / norm


def srgb(hex_color):
    h = hex_color.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    """Mistura cores (ou imagens) a e b com a máscara t (0 a 1)."""
    t = np.asarray(t)
    if t.ndim == 2:
        t = t[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def band(x, center, half_width, soft=0.004):
    """Máscara 1 dentro de |x - center| < half_width, com borda suave."""
    return 1 - smoothstep(half_width - soft, half_width + soft, np.abs(x - center))


class Canvas:
    """
    Atlas quadrado. As funções de pintura recebem grades U e V (0 a 1) do retângulo e devolvem a cor
    ou, num atlas com `alpha=True`, o par (cor, alfa) para partes recortadas (folhagem).
    """

    def __init__(self, size, fill='#000000', alpha=False):
        self.size = size
        self.px = np.empty((size, size, 3), dtype=np.float64)
        self.px[:] = srgb(fill)
        self.alpha = np.ones((size, size), dtype=np.float64) if alpha else None

    def paint(self, rect, fn):
        s = self.size
        x0, y0 = int(round(rect[0] * s)), int(round(rect[1] * s))
        x1, y1 = int(round(rect[2] * s)), int(round(rect[3] * s))
        u = (np.arange(x0, x1) + 0.5 - x0) / (x1 - x0)
        v = (np.arange(y0, y1) + 0.5 - y0) / (y1 - y0)
        U, V = np.meshgrid(u, v)
        out = fn(U, V)
        if isinstance(out, tuple):
            out, a = out
            self.alpha[y0:y1, x0:x1] = np.clip(a, 0, 1)
        self.px[y0:y1, x0:x1] = np.clip(out, 0, 1)

    def to_image(self, name, path):
        has_alpha = self.alpha is not None
        img = bpy.data.images.new(name, self.size, self.size, alpha=has_alpha)
        a = self.alpha[..., None] if has_alpha else np.ones((self.size, self.size, 1))
        rgba = np.concatenate([self.px, a], axis=2)
        img.pixels.foreach_set(rgba.astype(np.float32).ravel())
        img.filepath_raw = path
        img.file_format = 'PNG'
        img.save()
        return img


# ---------- relevo de tecido (alturas, para deslocar malha e gerar normal map) ----------
def fold_field(U, along, cycles_u, freq, seed=0, skew=0.0):
    """
    Campo de dobras de tecido, de -1 a 1, sem emenda em u: cristas arredondadas e vales mais fundos.
      along     distância ao longo da peça, em metros
      cycles_u  quantas dobras cabem numa volta (inteiro); muitas = dobras ao comprido
      freq      dobras por metro ao longo da peça; muitas = dobras atravessadas (tecido amontoado)
      skew      inclina as dobras (voltas por metro)
    """
    x = (U + skew * along) * cycles_u
    y = along * freq
    soft = perlin2(x, y, (cycles_u, None), seed)
    crease = 0.5 - np.abs(perlin2(x + 3.7, y * 1.3 + 1.9, (cycles_u, None), seed + 31))
    return np.clip(0.75 * soft + 0.9 * crease, -1.0, 1.0)


def weave(U, along, cycles_u, freq, seed=0):
    """Grão fino do tecido, de -1 a 1."""
    return perlin2(U * cycles_u, along * freq, (cycles_u, None), seed)
