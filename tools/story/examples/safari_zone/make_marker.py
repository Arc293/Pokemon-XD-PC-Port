"""Makes the Safari Zone's own world-map marker (original geometry and colours: no game art), as a .glb.

  python -I make_marker.py <out.glb> [hut|ball|palms]      (default: hut)

Same rules as the Battle Tower's marker (battle_tower/make_marker.py, whose mesh helpers this uses): the world map keeps the game's own base,
pin and motions and puts this model on the base. About 10 wide and 10 to 20 high on the map, front facing south (+z), shading painted in.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'battle_tower'))
from make_marker import Mesh, BASE_Y

TAN, STRAW, BROWN, DARK = (0.86, 0.74, 0.52), (0.80, 0.66, 0.30), (0.45, 0.30, 0.16), (0.12, 0.14, 0.10)
GREEN, LEAF, CAMO, CREAM = (0.30, 0.62, 0.26), (0.22, 0.58, 0.20), (0.40, 0.52, 0.22), (0.93, 0.90, 0.78)


def safari_emblem(m, cx, cy, z, r):
    """the Safari Ball's face: camouflage green top with darker spots, a dark band, a cream bottom and button"""
    m.emblem(cx, cy, z, r, top=CAMO, bottom=CREAM, band=DARK)
    for dx, dy, rr in ((-0.45, 0.55, 0.20), (0.35, 0.62, 0.16), (0.05, 0.80, 0.13)):
        pts = [(cx + r * dx + r * rr * math.cos(2 * math.pi * i / 10), cy + r * dy + r * rr * math.sin(2 * math.pi * i / 10), z + 0.2) for i in range(10)]
        m.face(pts, (0.25, 0.33, 0.12), (cx, cy, z - 1.0), shade=False)


def roof_cone(m, r, y0, h, n=12):
    m.frustum(n, r, 0.0, y0, y0 + h, STRAW, caps=True, cap_colour=BROWN)
    m.ring(n, r - 0.4, r + 0.4, y0 - 0.3, y0 + 0.2, BROWN)


def hut():
    """a round hut with a straw cone roof and the Safari Ball's face over its door"""
    m = Mesh()
    y = BASE_Y
    m.frustum(12, 3.6, 3.4, y, y + 6.0, TAN, cap_colour=BROWN)
    roof_cone(m, 4.6, y + 6.0, 6.5)
    m.face([(-1.0, y, 3.48), (1.0, y, 3.48), (1.0, y + 3.2, 3.42), (-1.0, y + 3.2, 3.42)], DARK, (0, y + 1, 0), shade=False)
    safari_emblem(m, 0.0, y + 4.6, 3.45, 1.0)
    return m.bytes()


def ball():
    """a big Safari Ball sitting on a grass mound"""
    m = Mesh()
    y = BASE_Y
    m.frustum(14, 4.2, 3.4, y, y + 1.4, GREEN, cap_colour=GREEN)
    cy, r, n = y + 1.4 + 4.6, 4.6, 14
    for i in range(n):
        a0, a1 = math.pi * i / n - math.pi / 2, math.pi * (i + 1) / n - math.pi / 2
        col = CREAM if a1 <= -0.12 else DARK if a0 < 0.12 else CAMO
        for k in range(16):
            b0, b1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
            p = lambda a, b: (r * math.cos(a) * math.sin(b), cy + r * math.sin(a), r * math.cos(a) * math.cos(b))
            m.face([p(a0, b0), p(a0, b1), p(a1, b1), p(a1, b0)], col, (0, cy, 0))
    for dx, dy, dz in ((-1.8, 2.6, 3.4), (1.6, 3.2, 3.0), (0.2, 4.2, 2.0), (-3.0, 1.6, 2.6)):
        c = (dx, cy + dy, dz)
        ln = math.sqrt(dx * dx + dy * dy + dz * dz)
        nx, ny, nz = dx / ln, dy / ln, dz / ln
        ux, uz = nz, -nx
        pts = [(c[0] * 1.02 + 0.8 * (ux * math.cos(t)), c[1] * 1.0 + 0.8 * math.sin(t), c[2] * 1.02 + 0.8 * (uz * math.cos(t)))
               for t in [2 * math.pi * i / 8 for i in range(8)]]
        m.face(pts, (0.24, 0.32, 0.12), (0, cy, 0), shade=False)
    m.frustum(12, 1.1, 1.1, cy - 0.3, cy + 0.3, CREAM, turn=0.0)
    m.face([(1.0 * math.cos(t), cy + 1.0 * math.sin(t), r + 0.15) for t in [2 * math.pi * i / 12 for i in range(12)]], CREAM, (0, cy, 0), shade=False)
    return m.bytes()


def palms():
    """two palm trees leaning over a small straw hut"""
    m = Mesh()
    y = BASE_Y
    m.frustum(10, 2.4, 2.2, y, y + 3.6, TAN, cap_colour=BROWN)
    roof_cone(m, 3.0, y + 3.6, 3.6, n=10)
    safari_emblem(m, 0.0, y + 2.0, 2.32, 0.8)
    for sx, lean in ((-3.4, -0.25), (3.2, 0.3)):
        top = (sx + lean * 14, y + 15.0, -1.0)
        segs = 5
        for s in range(segs):
            a = s / segs
            b = (s + 1) / segs
            pa = (sx + (top[0] - sx) * a, y + (top[1] - y) * a, -1.0)
            pb = (sx + (top[0] - sx) * b, y + (top[1] - y) * b, -1.0)
            w = 0.55 - 0.15 * a
            for k in range(6):
                t0, t1 = 2 * math.pi * k / 6, 2 * math.pi * (k + 1) / 6
                q = lambda p, t, ww: (p[0] + ww * math.cos(t), p[1], p[2] + ww * math.sin(t))
                m.face([q(pa, t0, w), q(pa, t1, w), q(pb, t1, w - 0.03), q(pb, t0, w - 0.03)], BROWN, (pa[0], pa[1], pa[2]))
        for k in range(7):
            ang = 2 * math.pi * k / 7
            dx, dz = math.cos(ang), math.sin(ang)
            tip = (top[0] + 5.5 * dx, top[1] - 2.4, top[2] + 5.5 * dz)
            mid = (top[0] + 2.8 * dx, top[1] + 0.8, top[2] + 2.8 * dz)
            side = (-dz * 0.9, 0.0, dx * 0.9)
            m.face([top, (mid[0] + side[0], mid[1], mid[2] + side[2]), tip, (mid[0] - side[0], mid[1], mid[2] - side[2])], LEAF, (top[0], top[1] - 3, top[2]))
            m.face([top, (mid[0] - side[0], mid[1], mid[2] - side[2]), tip, (mid[0] + side[0], mid[1], mid[2] + side[2])], LEAF, (top[0], top[1] + 3, top[2]))
    return m.bytes()


DESIGNS = {'hut': hut, 'ball': ball, 'palms': palms}

if __name__ == '__main__':
    out = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else 'hut'
    if name not in DESIGNS:
        sys.exit('design must be one of ' + ', '.join(DESIGNS))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, 'wb').write(DESIGNS[name]())
    print('wrote', out, '(' + name + ')')
