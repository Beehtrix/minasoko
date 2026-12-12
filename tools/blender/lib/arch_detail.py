"""
Kit 2 das construções: peças detalhadas para tirar a cara de caixa (pilares redondos, sólidos de
revolução, cordas, perfis recortados, telhas modeladas, caibros, consolos, lanternas e sinos).

Tudo desenha num `Building` (lib/architecture.py), no espaço do jogo (x = direita, y = cima,
z = frente, metros) e com a textura mapeada em metros (S.TILE_M por repetição), como o resto do kit.
Nada aqui cria colisão: a colisão continua nas chamadas `col_*` e nas peças do kit 1, então a
malha pode ganhar detalhe sem mudar por onde a Nagi anda.

Superfícies curvas (`grid`, `lathe`, `rope`, `half_roll`) dividem os vértices entre faces vizinhas
e saem com sombreamento liso; peças de carpintaria (`extrude`, `block`) têm arestas vivas.
Peças pequenas devem ir dentro de `with b.details():` (nó `_detail`, escondido de longe).
"""
import math

from mathutils import Vector

from . import arch_style as S

T = S.TILE_M
UP = Vector((0, 1, 0))


def _emit(mb, pts, uvs, out=None, smooth=False):
    from .architecture import _emit as emit
    emit(mb, pts, uvs, out, smooth)


# =================== superfícies ===================
def grid(b, mat, P, UV, smooth=True, closed=False, inside=None):
    """
    Malha em grade com vértices divididos: P[i][j] (i ao longo, j em volta), UV[i][j] em metros/T.
    `closed`: a volta fecha (j = último liga a j = 0); aí UV precisa de uma coluna a mais.
    `inside`: um ponto de dentro; as faces são viradas para longe dele.
    """
    mb = b.mb(mat)
    rows, cols = len(P), len(P[0])
    base = len(mb.verts)
    for row in P:
        for p in row:
            mb.verts.append(Vector(p))
            mb.weights.append({})
    span = cols if closed else cols - 1
    flip = False
    if inside is not None:
        a, c, d = Vector(P[0][0]), Vector(P[0][1 % cols]), Vector(P[1][0])
        n = (c - a).cross(d - a)
        mid = (a + c + d) / 3
        if n.length > 1e-9 and n.dot(mid - Vector(inside)) < 0:
            flip = True
    first = len(mb.faces)
    for i in range(rows - 1):
        for j in range(span):
            j2 = (j + 1) % cols
            f = (base + i * cols + j, base + i * cols + j2, base + (i + 1) * cols + j2, base + (i + 1) * cols + j)
            uv = [UV[i][j], UV[i][j + 1], UV[i + 1][j + 1], UV[i + 1][j]]
            if flip:
                f, uv = tuple(reversed(f)), list(reversed(uv))
            mb.faces.append(f)
            mb.uvs.append(uv)
            mb.smooth.append(smooth)
    return first


def _fan(b, mat, center, rim, out, smooth=False, uv_scale=1.0):
    """Tampa em leque (vértices próprios), olhando para `out`."""
    for i in range(len(rim)):
        p, q = Vector(rim[i]), Vector(rim[(i + 1) % len(rim)])
        c = Vector(center)
        uvs = [(p.x / T * uv_scale, p.z / T * uv_scale), (q.x / T * uv_scale, q.z / T * uv_scale),
               (c.x / T * uv_scale, c.z / T * uv_scale)]
        _emit(b.mb(mat), [p, q, c], uvs, out, smooth)


def lathe(b, mat, x, z, prof, n=8, smooth=True, sharp=(), caps='', turn=0.5, base=(0.0, 0.0)):
    """
    Sólido de revolução em torno do eixo vertical (x, z): `prof` = [(raio, y), ...] de baixo para
    cima (y absoluto). `sharp`: índices do perfil onde a superfície quebra em aresta viva (disco,
    degrau). `caps`: 'y' fecha embaixo, 'Y' fecha em cima. Raio 0 numa ponta fecha em bico.
    `base`: inclinação do eixo (dx, dz por metro de altura), para pilares inclinados.
    """
    step = 2 * math.pi / n

    def ring(r, y):
        cx, cz = x + base[0] * y, z + base[1] * y
        return [Vector((cx + r * math.sin((j + turn) * step), y, cz + r * math.cos((j + turn) * step))) for j in range(n)]

    rmax = max(r for r, _ in prof) or 0.01
    circ = 2 * math.pi * rmax / n / T
    cuts = [0] + sorted(i for i in sharp if 0 < i < len(prof) - 1) + [len(prof) - 1]
    dist = [0.0]
    for (ra, ya), (rb, yb) in zip(prof, prof[1:]):
        dist.append(dist[-1] + math.hypot(rb - ra, yb - ya))
    for a, c in zip(cuts, cuts[1:]):
        seg = prof[a:c + 1]
        P = [ring(max(r, 1e-4), y) for r, y in seg]
        UV = [[(j * circ, dist[a + i] / T) for j in range(n + 1)] for i in range(len(seg))]
        mid_y = sum(y for _, y in seg) / len(seg)
        grid(b, mat, P, UV, smooth=smooth, closed=True, inside=(x + base[0] * mid_y, P[0][0].y, z + base[1] * mid_y))
    for key, k, out in (('y', 0, (0, -1, 0)), ('Y', len(prof) - 1, (0, 1, 0))):
        r, y = prof[k]
        if key in caps and r > 1e-4:
            rim = ring(r, y)
            _emit(b.mb(mat), rim, [(p.x / T, p.z / T) for p in rim], out)


def column(b, mat, x, z, y0, y1, r0, r1=None, n=10, shape='round', lean=(0.0, 0.0)):
    """Pilar redondo (liso) ou chanfrado (8 faces, aresta viva), de y0 a y1, raio r0 afinando para r1."""
    r1 = r0 if r1 is None else r1
    if shape == 'chamfer':
        lathe(b, mat, x, z, [(r0 * 1.04, y0), (r1 * 1.04, y1)], n=8, smooth=False, turn=0.5, base=lean)
    else:
        lathe(b, mat, x, z, [(r0, y0), (r1, y1)], n=n, smooth=True, base=lean)


def rope(b, mat, pts, radius, n=6, smooth=True, caps=False, twist=0.0, swap_uv=False):
    """
    Tubo ao longo de uma polilinha (corda, vara curva, rolo de cumeeira). `radius`: número ou lista
    (um por ponto). `twist`: voltas da textura por metro (torção da palha). `swap_uv`: o v da
    textura dá a volta no tubo (as camadas da palha correm ao longo do rolo).
    """
    pts = [Vector(p) for p in pts]
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(pts)
    tangents = []
    for i in range(len(pts)):
        a = pts[max(i - 1, 0)]
        c = pts[min(i + 1, len(pts) - 1)]
        tangents.append((c - a).normalized())
    ref = UP if abs(tangents[0].dot(UP)) < 0.9 else Vector((1, 0, 0))
    side = tangents[0].cross(ref).normalized()
    frames = []
    for t in tangents:
        side = (side - t * side.dot(t)).normalized()     # transporte paralelo
        frames.append((side, t.cross(side).normalized()))
    P, UV, dist = [], [], 0.0
    for i, (p, (s, u)) in enumerate(zip(pts, frames)):
        if i:
            dist += (p - pts[i - 1]).length
        ring_ = [p + (s * math.cos(2 * math.pi * j / n) + u * math.sin(2 * math.pi * j / n)) * radii[i] for j in range(n)]
        P.append(ring_)
        circ = 2 * math.pi * radii[i] / T
        row = [(circ * j / n + twist * dist, dist / T) for j in range(n + 1)]
        UV.append([(v, u) for u, v in row] if swap_uv else row)
    first = grid(b, mat, P, UV, smooth=smooth, closed=True)
    # Orientação: a primeira face olha para longe do eixo
    mb = b.mb(mat)
    f = mb.faces[first]
    a, c, d = (mb.verts[k] for k in f[:3])
    if (c - a).cross(d - a).dot((a + c + d) / 3 - pts[0]) < 0:
        for k in range(first, len(mb.faces)):
            mb.faces[k] = tuple(reversed(mb.faces[k]))
            mb.uvs[k] = list(reversed(mb.uvs[k]))
    if caps:
        for k, sign in ((0, -1), (len(pts) - 1, 1)):
            _emit(b.mb(mat), P[k], [(0.5 + 0.5 * math.cos(2 * math.pi * j / n), 0.5 + 0.5 * math.sin(2 * math.pi * j / n))
                                    for j in range(n)], tangents[k] * sign)
    return P


def extrude(b, mat, prof, origin, u_axis, v_axis, depth, caps=True, grain='u'):
    """
    Peça recortada: o polígono `prof` [(u, v), ...] (no plano de u_axis e v_axis, a partir de
    `origin`) ganha espessura `depth` para os dois lados da normal. Serve para telha de demônio,
    braço de consolo, tábua de empena, chama do pináculo, placas. `grain`: eixo do veio ('u' ou 'v').
    """
    o, U, V = Vector(origin), Vector(u_axis).normalized(), Vector(v_axis).normalized()
    N = U.cross(V).normalized()
    h = depth / 2
    front = [o + U * u + V * v + N * h for u, v in prof]
    back = [o + U * u + V * v - N * h for u, v in prof]
    mb = b.mb(mat)

    def uv2(u, v):
        return (u / T, v / T) if grain == 'u' else (v / T, u / T)

    if caps:
        _emit(mb, front, [uv2(u, v) for u, v in prof], N)
        _emit(mb, back, [uv2(u, v) for u, v in prof], -N)
    center = sum(front, Vector()) / len(front)
    k = len(prof)
    run = 0.0
    for i in range(k):
        j = (i + 1) % k
        edge = (front[j] - front[i])
        if edge.length < 1e-5:
            continue
        out = edge.cross(N)
        if out.dot((front[i] + front[j]) / 2 - center) < 0:
            out = -out
        length = edge.length
        _emit(mb, [front[i], front[j], back[j], back[i]],
              [(run / T, 0), ((run + length) / T, 0), ((run + length) / T, depth / T), (run / T, depth / T)], out)
        run += length


def block(b, mat, c, half_u, half_v, h, taper_h=0.0, taper=0.7, yaw=0.0, top=True):
    """
    Bloco de apoio (masu, daito): caixa de base `half_u` x `half_v` e altura `h` com o topo em
    c = (x, y, z); os `taper_h` de baixo afinam até `taper` do tamanho (o 'gargalo' do masu).
    `yaw`: giro em radianos em torno do eixo vertical.
    """
    cx, cy, cz = c
    cs, sn = math.cos(yaw), math.sin(yaw)

    def P(u, v, y):
        return Vector((cx + u * cs + v * sn, y, cz - u * sn + v * cs))

    levels = [(1.0, cy), (1.0, cy - (h - taper_h))]
    if taper_h > 0:
        levels.append((taper, cy - h))
    mb = b.mb(mat)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for (ka, ya), (kb, yb) in zip(levels, levels[1:]):
        for i in range(4):
            (ua, va), (ub, vb) = corners[i], corners[(i + 1) % 4]
            pts = [P(ua * half_u * kb, va * half_v * kb, yb), P(ub * half_u * kb, vb * half_v * kb, yb),
                   P(ub * half_u * ka, vb * half_v * ka, ya), P(ua * half_u * ka, va * half_v * ka, ya)]
            mid = (pts[0] + pts[1]) / 2
            out = Vector((mid.x - cx, 0, mid.z - cz))
            w = (pts[1] - pts[0]).length
            _emit(mb, pts, [(0, yb / T), (w / T, yb / T), (w / T, ya / T), (0, ya / T)], out)
    k, yb = levels[-1]
    if top:
        pts = [P(u * half_u, v * half_v, cy) for u, v in corners]
        _emit(mb, pts, [(p.x / T, p.z / T) for p in pts], (0, 1, 0))
    pts = [P(u * half_u * k, v * half_v * k, yb) for u, v in corners]
    _emit(mb, pts, [(p.x / T, p.z / T) for p in pts], (0, -1, 0))


def chamfer_beam(b, mat, a, c, w, h, cut=0.25, ends=True):
    """Viga de quinas chanfradas (seção de oito lados), de `a` até `c`; `cut` = fração chanfrada."""
    a, c = Vector(a), Vector(c)
    d = (c - a).normalized()
    side = UP.cross(d)
    if side.length < 1e-4:
        side = Vector((1, 0, 0))
    side.normalize()
    up = d.cross(side)
    k = cut
    sec = [(1, 1 - 2 * k), (1, -1 + 2 * k), (1 - 2 * k, -1), (-1 + 2 * k, -1), (-1, -1 + 2 * k), (-1, 1 - 2 * k),
           (-1 + 2 * k, 1), (1 - 2 * k, 1)]
    ring_a = [a + side * (u * w / 2) + up * (v * h / 2) for u, v in sec]
    ring_c = [c + side * (u * w / 2) + up * (v * h / 2) for u, v in sec]
    mb = b.mb(mat)
    L = (c - a).length / T
    run = 0.0
    for i in range(8):
        j = (i + 1) % 8
        mid = (ring_a[i] + ring_a[j]) / 2 - a
        e = (ring_a[j] - ring_a[i]).length / T
        _emit(mb, [ring_a[i], ring_a[j], ring_c[j], ring_c[i]], [(run, 0), (run + e, 0), (run + e, L), (run, L)], mid)
        run += e
    if ends:
        _emit(mb, ring_a, [(0.5 + u * w / T / 2, 0.5 + v * h / T / 2) for u, v in sec], -d)
        _emit(mb, ring_c, [(0.5 + u * w / T / 2, 0.5 + v * h / T / 2) for u, v in sec], d)


# =================== ornamentos ===================
def paper_lantern(b, x, top_y, z, r=0.17, h=0.42, cord=0.25, n=8):
    """Lanterna de papel (chōchin) pendurada: cordão, tampas escuras e o bojo de papel."""
    y1 = top_y - cord
    b.box(S.DARK, (x - 0.008, y1, z - 0.008), (x + 0.008, top_y, z + 0.008), faces='xXzZ')
    lathe(b, S.DARK, x, z, [(r * 0.45, y1 - 0.06), (r * 0.5, y1 - 0.03), (r * 0.45, y1)], n=n, caps='Y', sharp=(1,))
    yb = y1 - 0.06 - h
    prof = [(r * (0.55 + 0.45 * math.sin(math.pi * k / 6)), yb + h * k / 6) for k in range(7)]
    lathe(b, S.PAPER, x, z, prof, n=n)
    lathe(b, S.DARK, x, z, [(r * 0.45, yb - 0.05), (r * 0.5, yb - 0.02), (r * 0.55, yb)], n=n, caps='y', sharp=(1,))


def wind_bell(b, x, top_y, z, r=0.07):
    """Sino de vento (fūtaku) de bronze, pendurado na ponta do espigão, com a plaqueta embaixo."""
    b.box(S.BRONZE, (x - 0.006, top_y - 0.08, z - 0.006), (x + 0.006, top_y, z + 0.006), faces='xXzZ')
    y = top_y - 0.08
    lathe(b, S.BRONZE, x, z, [(0.02, y), (r * 0.7, y - 0.04), (r * 0.9, y - 0.12), (r, y - 0.2)], n=6, caps='y')
    pl = y - 0.27
    b.quad(S.BRONZE, [(x - 0.04, pl - 0.12, z), (x + 0.04, pl - 0.12, z), (x + 0.04, pl, z), (x - 0.04, pl, z)], out=(0, 0, 1))
    b.quad(S.BRONZE, [(x - 0.04, pl - 0.12, z), (x + 0.04, pl - 0.12, z), (x + 0.04, pl, z), (x - 0.04, pl, z)], out=(0, 0, -1))


def shide(b, x, y, z, along=(1, 0, 0), length=0.42, width=0.07, steps=4):
    """Tira de papel em zigue-zague (shide), dos dois lados, pendurada em (x, y, z)."""
    along = Vector(along).normalized()
    n = along.cross(UP).normalized()
    pts = []
    for k in range(steps + 1):
        off = (k % 2) * width
        pts.append(Vector((x, y - length * k / steps, z)) + along * off)
    for k in range(steps):
        a, c = pts[k], pts[k + 1]
        quad = [a, a + along * width, c + along * width, c]
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for sign in (1, -1):
            _emit(b.mb(S.PAPER), quad, [(u * 0.05, v * 0.1) for u, v in uv], n * sign)


def stone_base(b, x, z, y0, y1, r_bottom, r_top, n=8, mat=S.GRANITE):
    """Base de pedra de pilar (soseki / kamebara): tronco com a borda de cima arredondada."""
    h = y1 - y0
    lathe(b, mat, x, z, [(r_bottom, y0), (r_top * 1.02, y1 - h * 0.25), (r_top * 0.75, y1)], n=n, caps='Y')


# =================== telhado de telha (kit 2) ===================
def _solve_t(half, limit, need):
    """Maior t em [0, limit] com half(t) >= need (half decresce com t)."""
    if half(limit) >= need:
        return limit
    if half(0.0) < need:
        return -1.0
    lo, hi = 0.0, limit
    for _ in range(30):
        mid = (lo + hi) / 2
        if half(mid) >= need:
            lo = mid
        else:
            hi = mid
    return lo


def _t_stations(R, t1, t0=0.0, step=0.7, corner=True):
    """Estações ao longo da subida, mais juntas no beiral quando o canto levanta (`corner`)."""
    span_m = R.ez * (t1 - t0)
    out = {t0, t1}
    if t0 < R.tw < t1:
        out.add(R.tw)
        if R.lift > 0 and corner:
            out.add(t0 + (R.tw - t0) * 0.5)
    n = max(1, math.ceil(span_m / step))
    out.update(t0 + (t1 - t0) * k / n for k in range(1, n))
    return sorted(out)


def _waters(R):
    """
    As águas do telhado: (função ponto(l, t, drop), meia largura(t), t final, direção para fora).
    `l` é a distância lateral absoluta (metros) ao longo do beiral da água.
    """
    out = []
    for sgn in (1, -1):
        def pz(l, t, drop=0.0, sgn=sgn):
            h = R.hx(t)
            return R.PZ(sgn, l / h if h > 1e-6 else 0.0, t, drop)
        out.append((pz, R.hx, R.t_end, R.D(0, 0, sgn)))
    if R.ends:
        for sgn in (1, -1):
            def px(l, t, drop=0.0, sgn=sgn):
                h = R.hz(t)
                return R.PX(sgn, l / h if h > 1e-6 else 0.0, t, drop)
            out.append((px, R.hz, min(R.hip, R.t_end), R.D(sgn, 0, 0)))
    return out


def _frame_at(P, l, t, dt=1e-3, dl=1e-3):
    p = P(l, t)
    along = (P(l, min(t + dt, 0.999)) - P(l, max(t - dt, 0.0)))
    across = (P(l + dl, t) - P(l - dl, t))
    along.normalize()
    across.normalize()
    n = across.cross(along)
    if n.y < 0:
        n = -n
    across = along.cross(n).normalized()
    return p, along, across, n


def half_roll(b, mat, stations, r, segs=2, raise_=0.01, end_disc=None):
    """
    Telha redonda: meio cilindro deitado ao longo de `stations` [(ponto, along, across, normal)].
    Com o sombreamento liso, dois lados já leem como meio-cano.
    `end_disc`: raio do disco da ponta de baixo (nokigawara), ou None.
    """
    P, UV = [], []
    dist = 0.0
    for i, (p, along, across, n) in enumerate(stations):
        if i:
            dist += (p - stations[i - 1][0]).length
        ring_ = [p + n * raise_ + across * (r * math.cos(math.pi * k / segs)) + n * (r * 0.85 * math.sin(math.pi * k / segs))
                 for k in range(segs + 1)]
        P.append(ring_)
        UV.append([(r * math.pi * k / segs / T, dist / T) for k in range(segs + 1)])
    p0, along0, _, n0 = stations[0]
    grid(b, mat, P, UV, smooth=True, inside=p0 - n0 * 0.5)
    if end_disc:
        c = p0 + n0 * (raise_ + r * 0.3) - along0 * 0.015
        k = 6
        rim = [c + (stations[0][2] * math.cos(2 * math.pi * j / k) + n0 * math.sin(2 * math.pi * j / k)) * end_disc
               for j in range(k)]
        _emit(b.mb(mat), rim, [(0.5 + 0.5 * math.cos(2 * math.pi * j / k), 0.5 + 0.5 * math.sin(2 * math.pi * j / k))
                               for j in range(k)], -along0)


def onigawara(b, mat, c, facing, width=0.55, height=0.5, depth=0.14):
    """Telha de demônio na ponta da cumeeira: placa em arco com aba, de pé, olhando para `facing`."""
    f = Vector(facing).normalized()
    u = UP.cross(f).normalized()   # lateral
    w, h = width / 2, height
    prof = [(-w, 0), (w, 0), (w * 0.95, h * 0.45), (w * 0.8, h * 0.75), (w * 0.55, h * 0.93), (w * 0.3, h * 1.05),
            (0, h * 0.95), (-w * 0.3, h * 1.05), (-w * 0.55, h * 0.93), (-w * 0.8, h * 0.75), (-w * 0.95, h * 0.45)]
    extrude(b, mat, prof, c, u, UP, depth)


def tiled_roof(b, R):
    """
    Detalhe do telhado de telha (chamado por Building.roof com detail=True). Devolve ridge_y e as
    pontas dos espigões (onde penduram sinos e lanternas).
    Na malha principal ficam as águas lisas e a cumeeira; no `_detail`, as fiadas de telha
    redonda com os discos do beiral, os espigões arredondados, os caibros e os sinos.
    """
    o = R.o
    r = o.get('tile_r', S.TILE_R)
    pitch = o.get('tile_pitch', S.TILE_PITCH)
    rw, rh = o['ridge']
    ridge_y = R.y(R.t_end)
    waters = _waters(R)
    tips = []

    with b.details():
        # --- fiadas de telha redonda (marugawara) ---
        # As fiadas ficam em l = pitch * (k + 1/2), as mesmas que a textura arch-tile pinta (6 por
        # repetição de 2 m): de longe, sem o nó _detail, o telhado continua mostrando as fiadas.
        for P, half, t_lim, _out in waters:
            h0 = half(0.0)
            n_side = int((h0 - r * 1.2) / pitch + 0.5)
            for k in range(-n_side, n_side):
                l = pitch * (k + 0.5)
                t_max = _solve_t(half, t_lim, abs(l) + r * 1.6) if R.ends else t_lim
                if t_max < 0.04:
                    continue
                near_corner = abs(l) > h0 - R.o.get('corner_span', 1.6)
                stations = [_frame_at(P, l, t) for t in _t_stations(R, t_max, corner=near_corner)]
                half_roll(b, S.TILE, stations, r, end_disc=r * 1.25)

        # --- espigões: rolo grosso no encontro das águas, com a ponta virada para cima ---
        if R.ends:
            t_top = min(R.hip, R.t_end)
            for sx in (1, -1):
                for sz in (1, -1):
                    ts = _t_stations(R, t_top, step=0.35)
                    pts = [R.PZ(sz, sx, t) + UP * 0.05 for t in ts]
                    tip = pts[0] + (pts[0] - pts[1]).normalized() * 0.16 + UP * 0.1
                    rope(b, S.TILE, [tip] + pts, [0.11] + [0.13] * len(pts), n=5, caps=True)
                    tips.append(tip.copy())
                    if o.get('bells', False):
                        wind_bell(b, tip.x, tip.y - 0.08, tip.z)

        _rafters(b, R, waters)

        # --- beiradas da empena (telha redonda sobre a tábua) e enfeite no alto ---
        if R.has_gable and o.get('verges', True):  # verges=False: a empena tem muro (udatsu) por cima
            _verges(b, R, S.TILE, 0.1, lift=0.05)
            if o.get('gegyo', True):
                _gegyo(b, R, o.get('fascia_mat', S.DARK))

    # --- cumeeira em camadas (noshi), com o rolo em cima e as telhas de demônio ---
    if R.cut is None and R.hx(1) > 0.15:
        ext = 0.12 if R.ends else 0.0
        L = R.hx(1) + ext
        layers = 3
        y0 = ridge_y - 0.06
        for i in range(layers):
            w = rw * (1.0 - 0.12 * i) / 2
            ya, yb = y0 + (rh * 0.72) * i / layers, y0 + (rh * 0.72) * (i + 1) / layers
            lo, hi = R.W(-L + 0.02 * i, ya, -w), R.W(L - 0.02 * i, yb, w)
            b.box(S.TILE, lo, hi, along=R.axis, faces='xXzZY')
        cap_y = y0 + rh * 0.72
        # Telha de demônio proporcional ao telhado: numa cumeeira curta (o telhadinho de cima do
        # castelo, um portão pequeno) a de tamanho cheio parece um bloco de pé.
        k_oni = max(0.6, min(1.0, L / 2.2))
        rope(b, S.TILE, [R.W(-L, cap_y, 0), R.W(L, cap_y, 0)], rw * 0.3, n=6, caps=True)
        with b.details():
            for sgn in (1, -1) if o.get('onigawara', True) else ():
                onigawara(b, S.TILE, R.W(sgn * (L + 0.02), y0, 0), R.D(sgn, 0, 0), width=rw * 1.7 * k_oni,
                          height=rh * 1.9 * k_oni, depth=0.14)
        ridge_y += rh
    return ridge_y, tips


def _rafters(b, R, waters):
    """Caibros debaixo do forro de cada água, do pé da parede (ou do espigão) até o beiral."""
    o = R.o
    if not o.get('rafters', True):
        return
    rafter_w, rafter_h, step = o.get('rafter', S.RAFTER)
    mat = o.get('rafter_mat', S.DARK)
    for P, half, t_lim, _out in waters:
        wall_half = half(R.tw)
        h0 = half(0.0)
        n_r = max(1, int(2 * h0 / step))
        for k in range(n_r + 1):
            l = -h0 + 0.12 + k * (2 * h0 - 0.24) / n_r
            t_in = R.tw if abs(l) <= wall_half else _solve_t(half, R.tw, abs(l) + 0.05)
            if t_in <= 0.02:
                continue
            _rafter(b, mat, P, l, t_in, R.th, rafter_w, rafter_h)
            if o.get('double_rafters', False) and k % 3 == 0:
                _rafter(b, mat, P, l, t_in * 0.55, R.th + rafter_h + 0.03, rafter_w * 0.9, rafter_h * 0.9, start=-0.06)


def _verges(b, R, mat, radius, lift=0.0, drop=0.0, n=5, swap_uv=False):
    """Rolo nas quatro beiradas da empena (da quebra do irimoya, ou do beiral, até a cumeeira)."""
    ts = _t_stations(R, R.t_end, t0=R.v0, step=0.6, corner=False)
    for sgn in (1, -1):
        for zs in (1, -1):
            pts = [R.PZ(zs, sgn, t, drop) + UP * lift for t in ts]
            rope(b, mat, pts, radius, n=n, caps=True, swap_uv=swap_uv)


def _gegyo(b, R, mat):
    """
    Enfeite pendurado (gegyo) no alto de cada empena. Fica rente à cumeeira quando cabe; numa
    empena estreita (a recuada do irimoya), desce até onde o triângulo é mais largo que ele, para as
    abas não furarem as águas que passam por cima; e encolhe se a empena for baixa demais para
    descer, sem chegar à água da ponta. Se sobrar pouco, não entra.
    """
    y_top, y_low = R.y(R.t_end), R.y(R.v0)

    def t_at_half(h):  # t em que a metade da largura do triângulo vale h (hz diminui com t)
        lo, hi = R.v0, R.t_end
        for _ in range(30):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if R.hz(mid) > h else (lo, mid)
        return lo

    s = min(1.0, max(0.0, y_top - y_low - 0.18) / 0.46)
    while s >= 0.35:
        w, d = 0.32 * s, 0.34 * s
        top = min(y_top - 0.12, R.y(t_at_half(w * 1.2)))
        if top - d >= y_low + 0.05:
            break
        s *= 0.85
    else:
        return
    prof = [(-w, 0.0), (-w * 0.7, -d * 0.35), (-w * 0.35, -d * 0.47), (0.0, -d), (w * 0.35, -d * 0.47),
            (w * 0.7, -d * 0.35), (w, 0.0)]
    for sgn in (1, -1):
        c = R.W(sgn * (R.xg + 0.03), top, 0.0)
        extrude(b, mat, prof, c, R.D(0, 0, 1), UP, 0.06)


def _eave_edges(R, waters, drop, step=0.5, inset=0.0):
    """Polilinhas da borda do beiral de cada água (t = 0), a `drop` abaixo do topo."""
    out = []
    for P, half, _t_lim, _o in waters:
        h0 = half(0.0) - inset
        n = max(2, math.ceil(2 * h0 / step))
        out.append([P(-h0 + 2 * h0 * k / n, 0.0, drop) for k in range(n + 1)])
    return out


def plain_roof(b, R, ridge_y):
    """
    Detalhe dos telhados que não são de telha (chamado por Building.roof com detail=True):
      palha  rolo arredondado no beiral e um segundo, menor, um palmo acima (as camadas), rolo nas
             beiradas da empena e nos espigões;
      lasca  degraus das fiadas modelados nas águas;
      tábua  ripas arredondadas descendo as águas.
    Todos com caibros debaixo do beiral. Devolve as pontas do beiral (cantos).
    """
    o = R.o
    mat = o['mat']
    waters = _waters(R)
    tips = []
    with b.details():
        _rafters(b, R, waters)
        if mat == S.THATCH:
            for edge in _eave_edges(R, waters, R.th * 0.5):
                rope(b, S.THATCH, edge, R.th * 0.56, n=6, caps=True, swap_uv=True)
            step_t = min(0.45 / R.ez, R.tw * 0.8)
            for P, half, t_lim, _out in waters:
                h0 = half(step_t) - 0.1
                n = max(2, math.ceil(2 * h0 / 0.5))
                rope(b, S.THATCH, [P(-h0 + 2 * h0 * k / n, step_t, -0.02) for k in range(n + 1)], R.th * 0.3, n=5,
                     caps=True, swap_uv=True)
            if R.has_gable:
                _verges(b, R, S.THATCH, R.th * 0.45, drop=R.th * 0.45, swap_uv=True)
            if R.ends:
                for sx in (1, -1):
                    for sz in (1, -1):
                        ts = _t_stations(R, min(R.hip, R.t_end), step=0.5, corner=False)
                        rope(b, S.THATCH, [R.PZ(sz, sx, t) + UP * 0.04 for t in ts], R.th * 0.4, n=6, caps=True, swap_uv=True)
        elif mat == S.SHINGLE:
            for P, half, t_lim, _out in waters:
                n_c = max(1, int(R.ez * t_lim / 0.4))
                for k in range(1, n_c):
                    t = t_lim * k / n_c
                    h = half(t) - 0.02
                    if h < 0.15:
                        continue
                    _step_strip(b, S.SHINGLE, P, -h, h, t, 0.03)
        elif mat == S.WOOD:
            for P, half, t_lim, _out in waters:
                h0 = half(0.0)
                n_b = max(1, int(2 * h0 / 0.55))
                for k in range(n_b + 1):
                    l = -h0 + 0.1 + k * (2 * h0 - 0.2) / n_b
                    t_max = _solve_t(half, t_lim, abs(l) + 0.05) if R.ends else t_lim
                    if t_max < 0.05:
                        continue
                    stations = [_frame_at(P, l, t) for t in _t_stations(R, t_max, step=1.0, corner=False)]
                    half_roll(b, S.DARK, stations, 0.035, raise_=0.0)
        if R.ends:
            tips = [R.PZ(sz, sx, 0.0) for sx in (1, -1) for sz in (1, -1)]
    return tips


def _step_strip(b, mat, P, l0, l1, t, h, n=None):
    """Degrau de fiada (borda de uma camada de lasca) atravessando a água na altura t."""
    n = n or max(1, math.ceil((l1 - l0) / 0.8))
    mb = b.mb(mat)
    for k in range(n):
        la, lc = l0 + (l1 - l0) * k / n, l0 + (l1 - l0) * (k + 1) / n
        pa, pc = P(la, t), P(lc, t)
        _, along, _, nrm = _frame_at(P, (la + lc) / 2, t)
        up = nrm * h
        _emit(mb, [pa, pc, pc + up, pa + up], [(la / T, 0), (lc / T, 0), (lc / T, h / T), (la / T, h / T)], -along)
        back = along * 0.06
        _emit(mb, [pa + up, pc + up, pc + up + back, pa + up + back], [(la / T, 0), (lc / T, 0), (lc / T, 0.03), (la / T, 0.03)],
              nrm)


def _rafter(b, mat, P, l, t_in, drop, w, h, start=0.0):
    """Um caibro debaixo do forro, da linha da parede (t_in) até o beiral (t=0)."""
    ts = [t_in, 0.0]
    tops = [P(l, t, drop) for t in ts]
    end = tops[-1] + (tops[-1] - tops[-2]).normalized() * start if start else tops[-1]
    tops[-1] = end
    along = (tops[-1] - tops[0])
    along.y = 0
    along.normalize()
    side = UP.cross(along).normalized() * (w / 2)
    down = Vector((0, -h, 0))
    mb = b.mb(mat)
    run = 0.0
    for a, c in zip(tops, tops[1:]):
        seg = (c - a).length / T
        _emit(mb, [a - side + down, a + side + down, c + side + down, c - side + down],
              [(0, run), (w / T, run), (w / T, run + seg), (0, run + seg)], (0, -1, 0))
        for s in (1, -1):
            _emit(mb, [a + side * s, a + side * s + down, c + side * s + down, c + side * s],
                  [(0, run), (h / T, run), (h / T, run + seg), (0, run + seg)], side * s)
        run += seg
    e = tops[-1]
    _emit(mb, [e - side, e + side, e + side + down, e - side + down], [(0, 0), (w / T, 0), (w / T, h / T), (0, h / T)],
          along)


# =================== consolos (tokyō) ===================
def bracket_set(b, x, z, y_top, out, steps=1, mat=S.LACQUER, scale=1.0, reach=0.34, corner=False, arms=True):
    """
    Conjunto de consolos no topo de um pilar, cujo topo fica em `y_top`, saindo para `out` (vetor
    horizontal). Cada degrau: um braço (hijiki) ao longo da parede com três blocos (masu) e um
    braço que avança `reach` metros para fora, com outro bloco na ponta.
    `corner`: no canto, os braços saem nas duas direções da parede e na diagonal.
    `arms=False`: só o bloco e o braço ao longo da parede (conjunto simples, entre os de canto).
    Devolve a altura do topo do último bloco.
    """
    out = Vector(out)
    out.y = 0
    out.normalize()
    side = UP.cross(out).normalized()
    s = scale
    daito_h, masu_h = 0.16 * s, 0.09 * s
    arm_h, arm_w = 0.1 * s, 0.09 * s
    yaw = math.atan2(out.x, out.z)
    block(b, mat, (x, y_top + daito_h, z), 0.15 * s, 0.15 * s, daito_h, taper_h=daito_h * 0.45, taper=0.72, yaw=yaw)
    y = y_top + daito_h
    base = Vector((x, 0, z))
    for k in range(steps):
        # braço ao longo da parede, com um bloco em cada ponta
        L = 0.42 * s
        prof = [(-L, 0), (L, 0), (L, arm_h * 0.55), (L * 0.88, arm_h), (-L * 0.88, arm_h), (-L, arm_h * 0.55)]
        reach_k = reach * k
        center = base + out * reach_k
        extrude(b, mat, [(u, v) for u, v in prof], Vector((center.x, y, center.z)), side, UP, arm_w)
        for u in (-L * 0.8, L * 0.8):
            p = center + side * u
            block(b, mat, (p.x, y + arm_h + masu_h, p.z), 0.075 * s, 0.075 * s, masu_h, yaw=yaw)
        # braço para fora (ozaki), do pilar até a ponta do degrau seguinte
        reach_next = reach * (k + 1)
        dirs = [] if not arms else [out] if not corner else [out, (out + side).normalized(), (out - side).normalized()]
        for d in dirs:
            length = reach_next / (d.dot(out) if d.dot(out) > 0.3 else 1.0)
            prof2 = [(-0.1 * s, 0), (length, 0), (length + 0.02, arm_h * 0.6), (length - 0.04, arm_h), (-0.1 * s, arm_h)]
            extrude(b, mat, prof2, Vector((x, y, z)), d, UP, arm_w)
            tip = base + d * length
            block(b, mat, (tip.x, y + arm_h + masu_h, tip.z), 0.08 * s, 0.08 * s, masu_h, yaw=yaw)
        y += arm_h + masu_h
    return y
