"""
Montes do pano de fundo: o relevo que se vê no horizonte, além das colinas (o jogador nunca chega lá).

Contrato de um monte (o jogo depende dele, ver frontend/src/render/distant-backdrop.ts):
  - um arquivo `<nome>.glb` com um objeto só, de tamanho unitário: o pé num círculo de raio ~1 em
    volta da origem e o cume em y = 1. O jogo estica para o raio e a altura de cada mapa;
  - a textura de cor (rocha, neve, mato, com a oclusão já pintada, mas sem a luz do sol) e um mapa
    de normais vão dentro do .glb. As duas são projetadas de cima: u = x, v = z;
  - um vulcão leva ainda um mapa de brilho (a lava), que o jogo soma por cima da luz e da névoa;
  - o mapa de normais está no espaço do modelo unitário (não no espaço tangente): o jogo corrige a
    normal para a proporção do monte e aplica o sol do mapa, que muda no crepúsculo.

O relevo é um campo de alturas. As cristas são linhas que descem do cume e se bifurcam; cada ponto
fica com a crista mais alta que o alcança, descontada a distância até ela, então as cristas saem
vivas e entre duas delas fica uma grota. Por cima entram sulcos de ruído que acompanham a descida.
"""
import math
import os

import bpy
import numpy as np

from . import bake, export, preview
from .textures import fbm2, mix, perlin2, smoothstep, srgb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Luz do monte (linear): a sombra puxa para o azul do céu, o lado do sol para o quente. A mesma
# conta está no shader do jogo (frontend/src/render/distant-backdrop.ts)
SHADE = np.array([0.36, 0.43, 0.56])
SUNLIT = np.array([1.08, 1.0, 0.9])

EXTENT = 1.12  # meio-lado do quadrado coberto pelas texturas, em raios do monte


def to_linear(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def blur(a, radius, passes=3):
    """Desfoque (caixa repetida, perto de um gaussiano) com a borda repetida."""
    if radius < 1:
        return a
    for _ in range(passes):
        for axis in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (radius + 1, radius)
            c = np.cumsum(np.pad(a, pad, mode='edge'), axis=axis)
            n = a.shape[axis]
            hi = np.take(c, np.arange(2 * radius + 1, 2 * radius + 1 + n), axis=axis)
            lo = np.take(c, np.arange(0, n), axis=axis)
            a = (hi - lo) / (2 * radius + 1)
    return a


def profile(s, concave=2.3, straight=0.3, dome=0.0):
    """
    Altura de uma encosta ao longo da descida (s = 0 no alto, 1 no pé): empinada em cima, suave embaixo.
    `dome` (0 a 1) arredonda o alto: a encosta começa quase plana e só depois empina.
    """
    t = np.clip(1 - s, 0, 1)
    sharp = straight * t + (1 - straight) * t ** concave
    return sharp * (1 - dome) + dome * t * t * (3 - 2 * t)


class Mount:
    """
    Um monte.
      seed      sorteio das cristas e do ruído
      aspect    altura / raio no jogo: entra na inclinação real (onde a neve segura, a luz da prévia)
      peaks     os picos, (x, y, altura, cristas), na ordem em que a cumeeira os liga; y = norte.
                O mais alto tem altura 1
      dome      quanto o alto dos picos é arredondado (0 = pontudo, 1 = cúpula)
      crater    a cratera de um vulcão: (x, y, raio, fundura, rumo da brecha em rad, fundura da brecha).
                A brecha é o lado por onde a borda cedeu e a lava escorre
      size      lado das texturas, em pixels
    """

    def __init__(self, seed, aspect=1.1, peaks=((0.0, 0.0, 1.0, 7),), dome=0.5, crater=None, size=1024):
        self.seed = seed
        self.aspect = aspect
        self.size = size
        self.rng = np.random.default_rng(seed)
        self.peaks = peaks
        self.dome = dome
        self.crater = crater
        self.segments = []  # (x0, y0, h0, x1, y1, h1) no plano do Blender (y = norte)
        self._lines()
        axis = (np.arange(size) + 0.5) / size * 2 * EXTENT - EXTENT
        self.X, self.Y = np.meshgrid(axis, axis)
        self.H = self._heights()
        self.texel = 2 * EXTENT / size
        gy, gx = np.gradient(self.H, self.texel)
        self.gx, self.gy = gx, gy
        self.slope = np.hypot(gx, gy) * aspect  # tangente da inclinação real

    # ---------- relevo ----------
    def _lines(self):
        rng = self.rng
        # A cumeeira: de pico a pico, descendo até um colo no meio
        for (ax, ay, ah, _), (bx, by, bh, _) in zip(self.peaks, self.peaks[1:]):
            gap = math.hypot(bx - ax, by - ay)
            saddle = min(ah, bh) - gap * rng.uniform(0.45, 0.6)
            px, py = -(by - ay) / gap, (bx - ax) / gap
            prev = (ax, ay, ah)
            for k in range(1, 5):
                t = k / 4
                off = rng.normal(0, 0.035) * gap if k < 4 else 0.0
                low = saddle + (ah * (1 - t) + bh * t - saddle) * abs(2 * t - 1) ** 1.5
                cur = (ax + (bx - ax) * t + px * off, ay + (by - ay) * t + py * off, low)
                self.segments.append((*prev, *cur))
                prev = cur
        for x, y, h, count in self.peaks:
            base = rng.uniform(0, 2 * math.pi)
            for i in range(count):
                angle = base + (i + rng.uniform(-0.3, 0.3)) * 2 * math.pi / count
                # A crista vai até a beira do monte, ou até onde a altura do pico dá
                out = max(0.15, self._reach(x, y, angle))
                self._ridge((x, y, h), angle, min(out, h * 1.05) * rng.uniform(0.85, 1.0), depth=0)

    @staticmethod
    def _reach(x, y, angle, radius=0.98):
        """Distância do ponto até o círculo do pé, na direção dada."""
        dx, dy = math.cos(angle), math.sin(angle)
        b = x * dx + y * dy
        return -b + math.sqrt(max(0.0, b * b - (x * x + y * y - radius * radius)))

    def _ridge(self, start, angle, length, depth):
        rng = self.rng
        steps = 9 if depth == 0 else 6
        x, y, top = start
        prev = (x, y, top)
        knob_at = rng.integers(2, 6)
        for k in range(1, steps + 1):
            s = k / steps
            angle += rng.normal(0, 0.13)
            x += math.cos(angle) * length / steps
            y += math.sin(angle) * length / steps
            h = top * float(profile(s, concave=2.0, straight=0.4 if depth == 0 else 0.55, dome=self.dome if depth == 0 else 0.0))
            if k == knob_at and depth == 0:
                h += rng.uniform(0.01, 0.05) * top  # um ombro: a crista para de descer por um trecho
            cur = (x, y, h)
            self.segments.append((*prev, *cur))
            if depth < 2 and 1 <= k <= steps - 3 and rng.random() < (0.6 if depth == 0 else 0.3):
                turn = rng.choice((-1, 1)) * rng.uniform(0.45, 0.9)
                self._ridge(cur, angle + turn, length * (1 - s) * rng.uniform(0.7, 1.0), depth + 1)
            prev = cur

    def _heights(self):
        X, Y, seed = self.X, self.Y, self.seed
        # As linhas retas das cristas entortam com o chão
        wx = X + 0.04 * fbm2(X * 2.6 + 7, Y * 2.6, 3, seed=seed + 1) + 0.01 * fbm2(X * 11, Y * 11 + 3, 2, seed=seed + 2)
        wy = Y + 0.04 * fbm2(X * 2.6, Y * 2.6 + 11, 3, seed=seed + 3) + 0.01 * fbm2(X * 11 + 5, Y * 11, 2, seed=seed + 4)
        r = np.hypot(wx, wy)
        theta = np.arctan2(wy, wx)

        # O corpo do monte: o que sobra no fundo das grotas
        H = np.zeros_like(X)
        for x, y, h, _ in self.peaks:
            d = np.hypot(wx - x, wy - y)
            H = np.maximum(H, 0.62 * h * profile(d / (0.85 * h ** 0.7), concave=2.2, straight=0.3, dome=self.dome))
        # Dentes ao longo das cristas: a linha do alto não desce lisa
        teeth = 0.03 * perlin2(X * 13 + 2, Y * 13, seed=seed + 9) + 0.015 * perlin2(X * 31, Y * 31 + 4, seed=seed + 10)
        for x0, y0, h0, x1, y1, h1 in self.segments:
            dx, dy = x1 - x0, y1 - y0
            t = np.clip(((wx - x0) * dx + (wy - y0) * dy) / (dx * dx + dy * dy), 0, 1)
            dist = np.hypot(wx - (x0 + t * dx), wy - (y0 + t * dy))
            top = h0 + (h1 - h0) * t
            top = top + teeth * smoothstep(0.05, 0.3, top)
            # A encosta cai mais depressa junto das cristas altas; perto do pé elas viram lombadas
            fall = (0.7 + 0.45 * top) * dist + 1.5 * dist * dist
            H = np.maximum(H, top - fall)

        H *= 1 - smoothstep(0.86, 1.04, r)  # o pé fecha dentro do círculo
        on = smoothstep(0.0, 0.06, H)
        low = 1 - smoothstep(0.7, 1.0, H)
        # Sulcos que acompanham a descida: ruído esticado ao longo do raio
        period = 30
        u = (theta / (2 * math.pi) + 0.5) * period
        gully = 1 - np.abs(fbm2(u + 0.8 * fbm2(X * 5, Y * 5, 2, seed=seed + 5), r * 3.2, 3, period=(period, None), seed=seed + 6)) * 2.4
        H += 0.035 * on * low * (np.clip(gully, -1, 1) - 0.45)
        # Pedra quebrada: cristas miúdas e grão
        crag = 1 - np.abs(fbm2(X * 9, Y * 9, 4, seed=seed + 7)) * 2
        H += on * (0.02 * crag + 0.005 * fbm2(X * 34, Y * 34, 3, seed=seed + 8))
        H = blur(np.maximum(H, 0), 1, passes=1)
        H *= 1.0 / H.max()
        if self.crater:
            cx, cy, radius, depth, toward, breach = self.crater
            d = np.hypot(wx - cx, wy - cy) / radius
            side = np.clip(np.cos(np.arctan2(wy - cy, wx - cx) - toward), 0, 1) ** 3
            # Uma tigela cavada no cume; do lado da brecha a borda é mais baixa
            H = np.minimum(H, (1 - depth) + (depth - breach * side) * d * d)
            H *= 1.0 / H.max()
        return H

    # ---------- texturas ----------
    def normals(self):
        """Normal do modelo unitário no espaço do jogo (x, y = cima, z = sul), por texel."""
        n = np.stack([-self.gx, np.ones_like(self.gx), self.gy], axis=2)
        return n / np.linalg.norm(n, axis=2, keepdims=True)

    def paint(self, rock=('#77736f', '#5f6066', '#8b8478'), snow='#f3f6fa', shade='#c5d3e6', scrub='#4d5a4c',
              snow_line=0.55):
        """
        A cor, sem o sol: rocha em faixas, mato escuro nas encostas de baixo, neve onde o chão segura.
        Devolve (cor em sRGB, máscara de neve).
        """
        X, Y, H, seed = self.X, self.Y, self.H, self.seed
        steep = np.arctan(self.slope)  # rad
        hollow = blur(H, 6) - H        # > 0 no fundo das grotas, < 0 em cima das cristas
        wide = blur(H, 22) - H

        # Rocha: três tons misturados por ruído largo, com as camadas inclinadas marcadas
        tone = fbm2(X * 4, Y * 4, 4, seed=seed + 20)
        col = mix(srgb(rock[0]), srgb(rock[1]), smoothstep(-0.25, 0.3, tone))
        strata = np.sin((H * 1.0 + 0.16 * X + 0.05 * fbm2(X * 3, Y * 3, 3, seed=seed + 21)) * 150)
        col = mix(col, srgb(rock[2]), 0.35 * smoothstep(0.2, 0.9, strata) * smoothstep(0.5, 0.95, steep))
        grain = fbm2(X * 60, Y * 60, 3, seed=seed + 22)
        col = col * (1 + 0.1 * grain)[..., None]
        # Paredes muito íngremes ficam mais escuras
        col = col * (1 - 0.2 * smoothstep(0.85, 1.2, steep))[..., None]

        # Mato e floresta rala nas encostas baixas e menos íngremes
        tree_line = 0.26 + 0.07 * fbm2(X * 5 + 9, Y * 5, 3, seed=seed + 23)
        green = (1 - smoothstep(tree_line - 0.07, tree_line + 0.07, H)) * (1 - 0.8 * smoothstep(0.7, 1.0, steep))
        patch = 0.75 + 0.25 * fbm2(X * 26, Y * 26, 3, seed=seed + 24)
        col = mix(col, srgb(scrub) * patch[..., None], green * 0.85)

        # Neve: acima da linha, fora das paredes; desce em línguas pelas grotas e falha nas cristas
        line = snow_line + 0.07 * fbm2(X * 3.2 + 4, Y * 3.2, 3, seed=seed + 25)
        level = H + 3.0 * np.clip(hollow, -0.012, 0.03) + 0.03 * fbm2(X * 22, Y * 22, 3, seed=seed + 26)
        hold = 0.88 + 0.5 * smoothstep(line, 1.0, H)  # no alto a neve segura em chão mais íngreme
        cover = smoothstep(line - 0.035, line + 0.05, level) * (1 - smoothstep(hold - 0.12, hold + 0.1, steep))
        # Manchas soltas logo abaixo da linha
        dust = smoothstep(line - 0.16, line, level) * smoothstep(0.15, 0.5, fbm2(X * 40, Y * 40, 3, seed=seed + 27))
        cover = np.clip(cover + 0.5 * dust * (1 - smoothstep(0.8, 1.0, steep)), 0, 1)
        white = mix(srgb(snow), srgb(shade), smoothstep(0.0, 0.02, hollow) * 0.6 + 0.1 * (grain + 0.5))
        col = mix(col, white, cover)

        # Oclusão: o fundo das grotas escurece, o alto das cristas clareia um pouco
        ao = 1 - np.clip(wide * 9, -0.12, 0.42) - np.clip(hollow * 14, -0.08, 0.2)
        col = col * ao[..., None]
        # Fora do monte, a cor do pé (o jogo cobre com a névoa)
        return np.clip(col, 0, 1), cover

    def paint_fire(self, rock=('#3b3236', '#2b272b', '#54484a'), ash='#5e5757', rust='#5b3a32', lava='#e0562a', hot='#ffc76a'):
        """
        A cor de um vulcão aceso: rocha escura, cinza nas encostas suaves, a borda queimada e a lava na
        cratera e nos veios que descem pela brecha. Devolve (cor em sRGB, brilho em sRGB).
        """
        X, Y, H, seed = self.X, self.Y, self.H, self.seed
        steep = np.arctan(self.slope)
        hollow = blur(H, 4) - H
        wide = blur(H, 22) - H
        cx, cy, radius, _, toward, _ = self.crater
        d = np.hypot(X - cx, Y - cy)
        side = np.clip(np.cos(np.arctan2(Y - cy, X - cx) - toward), 0, 1)

        tone = fbm2(X * 4, Y * 4, 4, seed=seed + 20)
        col = mix(srgb(rock[0]), srgb(rock[1]), smoothstep(-0.25, 0.3, tone))
        strata = np.sin((H + 0.1 * X + 0.05 * fbm2(X * 3, Y * 3, 3, seed=seed + 21)) * 130)
        col = mix(col, srgb(rock[2]), 0.15 * smoothstep(0.2, 0.9, strata) * smoothstep(0.45, 0.9, steep))
        # Cinza assentada onde o chão é suave
        settle = (1 - smoothstep(0.45, 0.8, steep)) * smoothstep(-0.1, 0.35, fbm2(X * 7 + 3, Y * 7, 3, seed=seed + 23))
        col = mix(col, srgb(ash), 0.7 * settle * smoothstep(0.02, 0.15, H))
        # Perto da boca a pedra é queimada, avermelhada
        col = mix(col, srgb(rust), 0.6 * smoothstep(0.62, 0.95, H) * (0.6 + 0.4 * fbm2(X * 15, Y * 15, 2, seed=seed + 24)))
        grain = fbm2(X * 60, Y * 60, 3, seed=seed + 22)
        col = col * (1 + 0.12 * grain)[..., None]

        # Lava: o fundo da cratera e os veios que escorrem pelas grotas, mais do lado da brecha
        pool = 1 - smoothstep(radius * 0.35, radius * 0.8, d)
        ang = np.arctan2(Y - cy, X - cx)
        rng = np.random.default_rng(seed + 77)
        vein = np.zeros_like(H)
        for k in range(11):
            # Cada veio sai da borda e desce serpenteando; os da brecha são mais largos e vão mais longe
            main = k < 4
            start = toward + (rng.normal(0, 0.28) if main else rng.uniform(-math.pi, math.pi))
            length = rng.uniform(0.55, 0.85) if main else rng.uniform(0.3, 0.55)
            width = rng.uniform(0.014, 0.022) if main else rng.uniform(0.007, 0.012)
            bend = 0.35 * perlin2(d * 5.0, np.full_like(d, k * 7.3), seed=seed + 25)
            off = np.abs((ang - start - bend + math.pi) % (2 * math.pi) - math.pi) * d
            w = width * (1 - 0.6 * np.clip(d / length, 0, 1))
            along = smoothstep(radius * 0.75, radius * 1.05, d) * (1 - smoothstep(length * 0.7, length, d))
            cool = 1 - 0.55 * np.clip(d / length, 0, 1)
            vein = np.maximum(vein, (1 - smoothstep(w * 0.45, w, off)) * along * cool)
        vein *= 0.8 + 0.2 * fbm2(X * 50, Y * 50, 2, seed=seed + 27)
        heat = np.clip(pool * (0.75 + 0.25 * fbm2(X * 40, Y * 40, 2, seed=seed + 26)) + vein, 0, 1)
        # A crosta escura em volta do que ainda corre
        col = mix(col, srgb(rock[1]) * 0.7, smoothstep(0.05, 0.4, blur(heat, 2)))
        ao = 1 - np.clip(wide * 9, -0.12, 0.42) - np.clip(hollow * 14, -0.08, 0.2)
        col = col * ao[..., None]
        glow = mix(srgb(lava), srgb(hot), smoothstep(0.55, 1.0, heat)) * smoothstep(0.1, 0.6, heat)[..., None]
        # O clarão na pedra em volta
        glow = glow + srgb(lava) * (0.3 * blur(heat, 7))[..., None]
        return np.clip(col, 0, 1), np.clip(glow, 0, 1)

    def lit(self, color, sun, haze, haze_top=0.2, glow=None):
        """A cor como o jogo mostra: sol do mapa e névoa crescendo para o pé. Só para a prévia."""
        n = np.stack([-self.gx * self.aspect, np.ones_like(self.gx), self.gy * self.aspect], axis=2)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        s = np.asarray(sun, dtype=np.float64)
        s /= np.linalg.norm(s)
        lin = to_linear(color) * mix(SHADE, SUNLIT, np.clip(n @ s, 0, 1))
        t = np.clip(self.H, 0, 1)
        veil = haze_top + (1 - haze_top) * (1 - t) ** 2.6
        lin = mix(lin, to_linear(srgb(haze)), veil)
        if glow is not None:
            lin = lin + to_linear(glow) * (1 - 0.7 * veil)[..., None]
        return to_srgb(lin)

    # ---------- malha ----------
    def mesh(self, name, grid=256, budget=7000):
        """A malha do jogo: a grade do relevo, reduzida até caber em `budget` triângulos."""
        idx = np.linspace(0, self.size - 1, grid).round().astype(int)
        H = blur(self.H, 1, passes=1)[np.ix_(idx, idx)]
        X, Y = self.X[np.ix_(idx, idx)], self.Y[np.ix_(idx, idx)]
        verts = np.stack([X, Y, H], axis=2).reshape(-1, 3)
        uvs = np.stack([(X + EXTENT) / (2 * EXTENT), (Y + EXTENT) / (2 * EXTENT)], axis=2).reshape(-1, 2)
        up = H > 0.0015
        faces = []
        for j in range(grid - 1):
            for i in range(grid - 1):
                if up[j, i] or up[j, i + 1] or up[j + 1, i] or up[j + 1, i + 1]:
                    a = j * grid + i
                    faces.append((a, a + 1, a + grid + 1, a + grid))
        data = bpy.data.meshes.new(name + '-full')
        data.from_pydata(verts.tolist(), [], faces)
        layer = data.uv_layers.new(name='UVMap')
        loops = np.empty(len(data.loops), dtype=np.int32)
        data.loops.foreach_get('vertex_index', loops)
        layer.data.foreach_set('uv', uvs[loops].ravel())
        data.update()
        full = bpy.data.objects.new(name + '-full', data)
        bpy.context.scene.collection.objects.link(full)
        # Tira os vértices que ficaram sem face (o quadrado em volta do pé)
        bpy.context.view_layer.objects.active = full
        full.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.delete_loose()
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.quads_convert_to_tris()
        bpy.ops.object.mode_set(mode='OBJECT')
        mod = full.modifiers.new('decimate', 'DECIMATE')
        mod.ratio = min(1.0, budget / len(full.data.polygons))
        mod.use_collapse_triangulate = True
        final = bpy.data.meshes.new_from_object(full.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        final.name = name
        bpy.data.objects.remove(full)
        bpy.data.meshes.remove(data)
        for poly in final.polygons:
            poly.use_smooth = True
        obj = bpy.data.objects.new(name, final)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def save_image(name, px, path, data=False):
    """Grava uma matriz (linhas de baixo para cima, como o Blender) em PNG."""
    size = px.shape[0]
    img = bpy.data.images.new(name, size, size, alpha=False, is_data=data)
    rgba = np.concatenate([np.clip(px, 0, 1), np.ones((size, size, 1))], axis=2)
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    return img


def finish(name, mount, color, sun, haze, budget=7000, sky='#8fb0d0', closeup=None, glow=None):
    """
    Fecha um monte: malha, texturas, .glb, .blend e a prévia.
      color     a cor pintada (sRGB), de `Mount.paint`
      sun       direção do sol do mapa, no espaço do jogo (para a prévia)
      haze      cor da névoa do mapa (para a prévia)
      glow      a lava, de `Mount.paint_fire`: vai no .glb como textura de emissão
      closeup   quadro extra da prévia: (centro no Blender, tamanho)
    """
    tex_dir = os.path.join(ROOT, 'assets-src', 'textures')
    obj = mount.mesh(name, budget=budget)
    image = save_image(name, color, os.path.join(tex_dir, f'{name}.png'))
    normal = save_image(f'{name}-normal', mount.normals() * 0.5 + 0.5, os.path.join(tex_dir, f'{name}-normal.png'), data=True)
    material = preview.make_material(name, image)
    bake.add_normal_map(material, normal)
    if glow is not None:
        lava = save_image(f'{name}-glow', glow, os.path.join(tex_dir, f'{name}-glow.png'))
        nodes, links = material.node_tree.nodes, material.node_tree.links
        bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = lava
        links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 1.0
    obj.data.materials.append(material)
    glb = export.export_glb(os.path.join(ROOT, 'frontend', 'public', 'assets', 'models', f'{name}.glb'), [obj], webp=90)

    # Prévia: a mesma conta de luz e névoa do jogo, pintada na textura e mostrada sem luz do Blender
    shown = save_image(f'{name}-preview', mount.lit(color, sun, haze, glow=glow), os.path.join(bpy.app.tempdir, f'{name}-preview.png'))
    look = bpy.data.materials.new(f'{name}-preview')
    look.use_nodes = True
    nodes, links = look.node_tree.nodes, look.node_tree.links
    nodes.clear()
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = shown
    emit = nodes.new('ShaderNodeEmission')
    out = nodes.new('ShaderNodeOutputMaterial')
    links.new(tex.outputs['Color'], emit.inputs['Color'])
    links.new(emit.outputs['Emission'], out.inputs['Surface'])
    obj.data.materials[0] = look
    obj.scale = (1, 1, mount.aspect)

    preview.setup_scene()
    bg = bpy.context.scene.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*to_linear(mix(srgb(sky), srgb(haze), 0.5)), 1)
    mid = (0, 0, mount.aspect * 0.5)
    tiles = [
        {'az': 0, 'el': 3, 'center': mid, 'size': 2.5},      # como se vê do vale (do sul)
        {'az': -40, 'el': 3, 'center': mid, 'size': 2.5},
        {'az': 45, 'el': 3, 'center': mid, 'size': 2.5},
        {'az': 180, 'el': 3, 'center': mid, 'size': 2.5},
        {'az': 0, 'el': 38, 'center': (0, 0, mount.aspect * 0.4), 'size': 2.5},
        {'az': 0, 'el': 6, 'center': closeup[0] if closeup else (0, 0, mount.aspect * 0.8), 'size': closeup[1] if closeup else 0.9},
    ]
    preview.render_grid(os.path.join(ROOT, 'docs', 'previews', f'{name}.png'), tiles, cols=3, res=(800, 560))

    obj.scale = (1, 1, 1)
    obj.data.materials[0] = material
    export.save_blend(os.path.join(ROOT, 'assets-src', f'{name}.blend'))
    print(f'[{name}] {len(obj.data.polygons)} triângulos (orçamento {budget}), .glb {glb / 1024:.0f} KB')
    return obj
