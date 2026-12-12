"""
Superfície paramétrica para personagens detalhados.

Parte dos mesmos anéis do loft (lib/mesh.py), mas trata-os como pontos de controle de uma superfície
contínua S(u, v): os anéis são interpolados por spline ao longo de v e a superfície pode ser
deslocada por funções de relevo (dobras, degraus de camadas de roupa, feições do rosto).

A mesma superfície serve a dois fins:
  - amostrada numa grade grossa, vira a malha do jogo (com o relevo grande já na silhueta);
  - amostrada texel a texel, dá o normal map: a diferença entre a superfície cheia (relevo grande
    + relevo fino) e a malha grossa, escrita no espaço tangente da malha.

u = 0,5 é a frente e a costura (u = 0 e 1) fica atrás, como no loft.
"""
import numpy as np
from mathutils import Vector

from .mesh import UV_PAD, ring_vs


def _unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def _spline(ts, vals, q, linear=False):
    """Interpola `vals` (K, d), dados nos parâmetros `ts` (K,), nos pontos `q` (Catmull-Rom ou linear)."""
    q = np.clip(q, 0.0, 1.0)
    k = np.clip(np.searchsorted(ts, q, side='right') - 1, 0, len(ts) - 2)
    t0, t1 = ts[k], ts[k + 1]
    h = (t1 - t0)[..., None]
    f = ((q - t0) / (t1 - t0))[..., None]
    p0, p1 = vals[k], vals[k + 1]
    if linear:
        return p0 + (p1 - p0) * f
    m = np.empty_like(vals)
    m[1:-1] = (vals[2:] - vals[:-2]) / (ts[2:] - ts[:-2])[:, None]
    m[0] = (vals[1] - vals[0]) / (ts[1] - ts[0])
    m[-1] = (vals[-1] - vals[-2]) / (ts[-1] - ts[-2])
    f2, f3 = f * f, f * f * f
    return (2 * f3 - 3 * f2 + 1) * p0 + (f3 - 2 * f2 + f) * h * m[k] + (-2 * f3 + 3 * f2) * p1 + (f3 - f2) * h * m[k + 1]


class Surface:
    """
    rings       anéis de controle (lib.mesh.ring)
    rect        retângulo do atlas (u0, v0, u1, v1)
    cols, rows  resolução da malha do jogo
    v_rows      posições v das fileiras, para concentrar malha onde há detalhe (em vez de `rows`)
    u_warp      função t -> u (ambos de 0 a 1), para concentrar colunas (na frente do rosto, p. ex.)
    disp        relevo grande, em metros: fn(U, V, P) com P = pontos da superfície lisa. Vai para a malha
    micro       relevo fino, em metros, mesma assinatura. Vai só para o normal map
    offset      deslocamento livre (x, y, z), em metros, mesma assinatura: barras desiguais, fendas
    linear      anéis ligados por retas (peças duras), sem spline
    cap_*       fecha a ponta com um leque; um número dá o quanto o centro avança (ponta arredondada)
    lip_*       (recuo, profundidade): dobra a borda para dentro, dando espessura ao tecido
    """

    def __init__(self, rings, rect, cols, rows=None, *, v_rows=None, u_warp=None, disp=None, micro=None, offset=None,
                 linear=False, cap_start=False, cap_end=False, lip_start=None, lip_end=None):
        self.rings = rings
        self.rect = rect
        self.cols = cols
        self.ts = np.array(ring_vs(rings))
        self.c = np.array([tuple(r['c']) for r in rings], dtype=float)
        self.params = np.array(
            [[r['rx'], r['rz'], r['rz'] if r['rz_back'] is None else r['rz_back'], r['power']] for r in rings], dtype=float)
        self.ua = np.array([tuple(r['u_axis']) for r in rings], dtype=float)
        self.fa = np.array([tuple(r['f_axis']) for r in rings], dtype=float)
        self.disp, self.micro, self.offset, self.linear = disp, micro, offset, linear
        self.cap_start, self.cap_end = cap_start, cap_end
        self.lip_start, self.lip_end = lip_start, lip_end
        t = np.linspace(0.0, 1.0, cols + 1)
        self.u_cols = np.asarray(u_warp(t)) if u_warp else t
        self.v_rows = np.asarray(v_rows, dtype=float) if v_rows is not None else np.linspace(0.0, 1.0, rows + 1)
        self._grid = None
        # Quanto do relevo fino entra também na malha (0 a 1), filtrado no tamanho da célula para não
        # serrilhar: numa malha densa, camadas, costuras e dobras miúdas viram forma de verdade, e o
        # normal map (assado contra esta malha) fica só com o que sobra
        self.mesh_micro = 0.0

    # ---------- avaliação ----------
    def v_at(self, value, axis=1):
        """Parâmetro v em que o centro da superfície passa por `value` no eixo dado (y por padrão)."""
        cs = self.c[:, axis]
        if cs[0] > cs[-1]:
            return float(np.interp(value, cs[::-1], self.ts[::-1]))
        return float(np.interp(value, cs, self.ts))

    def base(self, U, V):
        """Superfície lisa: pontos e normal radial (direção em que o relevo desloca)."""
        V = np.clip(V, 0.0, 1.0)
        c = _spline(self.ts, self.c, V, self.linear)
        pr = _spline(self.ts, self.params, V, self.linear)
        ua = _unit(_spline(self.ts, self.ua, V, True))
        fa = _unit(_spline(self.ts, self.fa, V, True))
        th = 2 * np.pi * U + np.pi
        s, co = np.sin(th), np.cos(th)
        power = pr[..., 3]
        s = np.sign(s) * np.abs(s) ** power
        co = np.sign(co) * np.abs(co) ** power
        rx = np.maximum(pr[..., 0], 1e-4)
        rz = np.maximum(np.where(co >= 0, pr[..., 1], pr[..., 2]), 1e-4)
        P = c + ua * (rx * s)[..., None] + fa * (rz * co)[..., None]
        n = _unit(ua * (s / rx)[..., None] + fa * (co / rz)[..., None])
        return P, n

    def points(self, U, V, detail=False):
        P, n = self.base(U, V)
        h = np.zeros(P.shape[:-1])
        if self.disp:
            h = h + self.disp(U, V, P)
        if detail and self.micro:
            h = h + self.micro(U, V, P)
        out = P + n * h[..., None]
        if self.offset:
            out = out + self.offset(U, V, P)
        return out

    def grid(self):
        """Vértices da malha do jogo (fileiras x colunas, com a coluna da costura repetida) e normais."""
        if self._grid is None:
            UU, VV = np.meshgrid(self.u_cols, self.v_rows)
            G = self.points(UU, VV)
            if self.mesh_micro and self.micro:
                G = G + self._micro_lowpass(UU, VV) * self.mesh_micro
            _, radial = self.base(UU, VV)
            du = np.roll(G[:, :-1], -1, axis=1) - np.roll(G[:, :-1], 1, axis=1)
            du = np.concatenate([du, du[:, :1]], axis=1)
            dv = np.gradient(G, axis=0)
            N = np.cross(du, dv)
            orient = 1.0 if np.sum(N * radial) >= 0 else -1.0
            length = np.linalg.norm(N, axis=-1, keepdims=True)
            N = np.where(length > 1e-9, N * orient / np.maximum(length, 1e-12), radial)
            self._grid = (G, N, orient)
        return self._grid

    def _micro_lowpass(self, UU, VV, taps=4):
        """Relevo fino na malha: a média do `micro` na célula em volta de cada vértice, ao longo da normal."""
        cu = np.gradient(self.u_cols)[None, :] * np.ones_like(UU)
        cv = (np.gradient(self.v_rows)[:, None] if len(self.v_rows) > 1 else np.ones((1, 1))) * np.ones_like(VV)
        h = np.zeros(UU.shape)
        offsets = (np.arange(taps) + 0.5) / taps - 0.5
        for a in offsets:
            for b in offsets:
                U = UU + a * cu
                V = np.clip(VV + b * cv, 0.0, 1.0)
                P, _ = self.base(U, V)
                h = h + self.micro(U, V, P)
        _, n = self.base(UU, VV)
        return n * (h / taps ** 2)[..., None]

    # ---------- malha ----------
    def _weight(self, v, p):
        ts = self.ts
        k = int(np.clip(np.searchsorted(ts, v, side='right') - 1, 0, len(ts) - 2))
        f = float(np.clip((v - ts[k]) / (ts[k + 1] - ts[k]), 0, 1))
        out = {}
        for r, amount in ((self.rings[k], 1 - f), (self.rings[k + 1], f)):
            w = r['w'](p) if callable(r['w']) else r['w']
            for bone, x in w.items():
                out[bone] = out.get(bone, 0.0) + x * amount
        return out

    def add_to(self, builder):
        G, _, orient = self.grid()
        C = self.cols
        rows = [(G[r, :C], self.v_rows[r], self.v_rows[r]) for r in range(len(self.v_rows))]  # (pontos, v do peso, v do uv)

        # Bordas com espessura: uma fileira a mais, recuada para dentro
        _, radial = self.base(*np.meshgrid(self.u_cols[:C], self.v_rows[[0, -1]]))
        path = _unit(self.c[-1] - self.c[-2]), _unit(self.c[0] - self.c[1])   # para fora, no fim e no começo
        if self.lip_end:
            inset, depth = self.lip_end
            rows.append((G[-1, :C] - radial[1] * inset - path[0] * depth, 1.0, 0.93))
        if self.lip_start:
            inset, depth = self.lip_start
            rows.insert(0, (G[0, :C] - radial[0] * inset - path[1] * depth, 0.0, 0.07))

        u0, v0, u1, v1 = self.rect
        u0 += UV_PAD; v0 += UV_PAD; u1 -= UV_PAD; v1 -= UV_PAD

        def uv(i, v):
            return (u0 + (u1 - u0) * float(self.u_cols[i]), v0 + (v1 - v0) * float(v))

        base = len(builder.verts)
        for pts, wv, _ in rows:
            for p in pts:
                p = Vector(p)
                builder.verts.append(p)
                builder.weights.append(self._weight(wv, p))

        def add(face, uvs):
            if orient < 0:
                face, uvs = tuple(reversed(face)), list(reversed(uvs))
            builder.faces.append(face)
            builder.uvs.append(uvs)
            builder.smooth.append(True)

        # A dobra da borda repete, espelhado, o trecho de textura vizinho: não escreve nos mapas assados
        lips = ({0} if self.lip_start else set()) | ({len(rows) - 2} if self.lip_end else set())
        for r in range(len(rows) - 1):
            va, vb = rows[r][2], rows[r + 1][2]
            if r in lips:
                builder.skip_bake.update(range(len(builder.faces), len(builder.faces) + C))
            for i in range(C):
                j = (i + 1) % C
                a, b = base + r * C + i, base + r * C + j
                c, d = base + (r + 1) * C + j, base + (r + 1) * C + i
                add((a, b, c, d), [uv(i, va), uv(i + 1, va), uv(i + 1, vb), uv(i, vb)])

        for is_end, cap in ((False, self.cap_start), (True, self.cap_end)):
            if cap is False or cap is None:
                continue
            r = len(rows) - 1 if is_end else 0
            v = 1.0 if is_end else 0.0
            center = Vector(self.c[-1 if is_end else 0] + path[0 if is_end else 1] * (0.0 if cap is True else cap))
            ci = len(builder.verts)
            builder.verts.append(center)
            builder.weights.append(self._weight(v, center))
            for i in range(C):
                j = (i + 1) % C
                a, b = base + r * C + i, base + r * C + j
                uvs = [uv(i, v), uv(i + 1, v)]
                uvs.append(((uvs[0][0] + uvs[1][0]) / 2, uvs[0][1]))
                if is_end:
                    add((a, b, ci), uvs)
                else:
                    add((b, a, ci), [uvs[1], uvs[0], uvs[2]])

    # ---------- normal map ----------
    def _bilinear(self, A, U, V):
        uc, vr = self.u_cols, self.v_rows
        Uq = np.mod(U, 1.0)
        Vq = np.clip(V, 0.0, 1.0)
        i = np.clip(np.searchsorted(uc, Uq, side='right') - 1, 0, len(uc) - 2)
        j = np.clip(np.searchsorted(vr, Vq, side='right') - 1, 0, len(vr) - 2)
        fu = ((Uq - uc[i]) / (uc[i + 1] - uc[i]))[..., None]
        fv = ((Vq - vr[j]) / (vr[j + 1] - vr[j]))[..., None]
        return (A[j, i] * (1 - fu) + A[j, i + 1] * fu) * (1 - fv) + (A[j + 1, i] * (1 - fu) + A[j + 1, i + 1] * fu) * fv

    def normal_tile(self, U, V):
        """Normal em espaço tangente (x, y, z de -1 a 1) para cada texel (U, V) desta superfície."""
        G, NG, orient = self.grid()
        full = self.points(U, V, detail=True)
        fu, fv = np.gradient(full, axis=1), np.gradient(full, axis=0)
        Nf = np.cross(fu, fv) * orient
        length = np.linalg.norm(Nf, axis=-1, keepdims=True)

        N = _unit(self._bilinear(NG, U, V))
        low = self._bilinear(G, U, V)
        lu, lv = np.gradient(low, axis=1), np.gradient(low, axis=0)
        T = _unit(lu - N * np.sum(N * lu, axis=-1, keepdims=True))
        B = np.cross(N, T)
        B = B * np.where(np.sum(B * lv, axis=-1, keepdims=True) < 0, -1.0, 1.0)

        Nf = np.where(length > 1e-12, Nf / np.maximum(length, 1e-20), N)
        ts = np.stack([np.sum(Nf * T, axis=-1), np.sum(Nf * B, axis=-1), np.sum(Nf * N, axis=-1)], axis=-1)
        ts[..., 2] = np.maximum(ts[..., 2], 0.15)   # nunca virar a normal para dentro
        return _unit(ts)


def tube(points, radii, weights, flat=None, ref=(0, 0, 1)):
    """
    Anéis ao longo de uma linha quebrada (dedos, tiras, cordões).
      radii     raio em cada ponto
      flat      se dado, raio na outra direção (fita achatada): número ou lista
      ref       direção aproximada do eixo "frente" dos anéis
    """
    from .mesh import ring

    pts = [Vector(p) for p in points]
    out = []
    for i, p in enumerate(pts):
        tangent = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = tangent.cross(Vector(ref))
        if side.length < 1e-5:
            side = tangent.cross(Vector((1, 0, 0)))
        side.normalize()
        front = side.cross(tangent).normalized()
        w = weights[i] if isinstance(weights, (list, tuple)) else weights
        rz = radii[i] if flat is None else (flat[i] if isinstance(flat, (list, tuple)) else flat)
        out.append(ring(p, radii[i], rz, w, u_axis=side, f_axis=front))
    return out
