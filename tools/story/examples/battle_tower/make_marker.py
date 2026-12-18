"""Makes the Battle Tower's own world-map marker (original geometry and colours: no game art), as a .glb.

  python -I make_marker.py <out.glb> [spire|crown|obelisk]      (default: spire)

The world map keeps the game's own base, pin and motions for the place and puts this model on the base (room-format.md, "marker": "model").
Units are the map's: the game's markers are about 10 wide and 10 to 20 high; the building stands on the base at y = BASE_Y. The map's
camera looks from the south and above, so the emblem faces south (+z). Every face gets its own corners and a colour shaded by a fixed
light (the marker meshes are drawn with their vertex colours), so the shape reads at map size.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'reading_room'))
from make_parts import glb

BASE_Y = 4.2
SIZE = 0.6
LIGHT = (-0.45, 0.75, 0.5)
_l = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / _l for c in LIGHT)


class Mesh:
    def __init__(self):
        self.pos, self.col, self.idx = [], [], []

    def face(self, pts, colour, out=None, shade=True):
        """a flat polygon (convex, corners in order); `out` = a point inside the solid (the face is turned to look away from it)"""
        a, b, c = pts[0], pts[1], pts[2]
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        ln = math.sqrt(sum(x * x for x in n)) or 1.0
        n = [x / ln for x in n]
        if out is not None:
            cen = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
            if sum(n[i] * (cen[i] - out[i]) for i in range(3)) < 0:
                pts = list(reversed(pts))
                n = [-x for x in n]
        k = 0.50 + 0.55 * max(0.0, sum(n[i] * LIGHT[i] for i in range(3))) if shade else 1.0
        rgb = tuple(min(1.0, c * k) for c in colour[:3]) + (1.0,)
        base = len(self.pos)
        self.pos += [tuple(p) for p in pts]
        self.col += [rgb] * len(pts)
        for i in range(1, len(pts) - 1):
            self.idx += [base, base + i, base + i + 1]

    def frustum(self, n, r0, r1, y0, y1, colour, turn=0.0, caps=True, cap_colour=None):
        """an n-sided prism / frustum standing on the y axis"""
        ring = lambda r, y: [(r * math.sin(turn + 2 * math.pi * i / n), y, r * math.cos(turn + 2 * math.pi * i / n)) for i in range(n)]
        lo, hi = ring(r0, y0), ring(r1, y1)
        inside = (0.0, (y0 + y1) / 2, 0.0)
        for i in range(n):
            j = (i + 1) % n
            if r1 > 1e-4:
                self.face([lo[i], lo[j], hi[j], hi[i]], colour, inside)
            else:
                self.face([lo[i], lo[j], hi[0]], colour, inside)
        if caps:
            self.face(list(reversed(lo)), cap_colour or colour, (0, y0 + 1, 0))
            if r1 > 1e-4:
                self.face(hi, cap_colour or colour, (0, y1 - 1, 0))

    def ring(self, n, r_in, r_out, y0, y1, colour, turn=0.0):
        """a flat ring (a washer) round the y axis: outer and inner walls, top and bottom"""
        p = lambda r, y, i: (r * math.sin(turn + 2 * math.pi * i / n), y, r * math.cos(turn + 2 * math.pi * i / n))
        for i in range(n):
            j = i + 1
            mid = (y0 + y1) / 2
            self.face([p(r_out, y0, i), p(r_out, y0, j), p(r_out, y1, j), p(r_out, y1, i)], colour, (0, mid, 0))

            self.face([p(r_in, y0, i), p(r_in, y1, i), p(r_in, y1, j), p(r_in, y0, j)], colour,
                      (2 * r_in * math.sin(turn + 2 * math.pi * (i + 0.5) / n), mid, 2 * r_in * math.cos(turn + 2 * math.pi * (i + 0.5) / n)))
            self.face([p(r_in, y1, i), p(r_out, y1, i), p(r_out, y1, j), p(r_in, y1, j)], colour, (0, y1 - 1, 0))
            self.face([p(r_in, y0, i), p(r_in, y0, j), p(r_out, y0, j), p(r_out, y0, i)], colour, (0, y0 + 1, 0))

    def emblem(self, cx, cy, z, r, n=20, top=(0.86, 0.12, 0.12), bottom=(0.95, 0.95, 0.93), band=(0.08, 0.08, 0.10)):
        """a round emblem in two colours with a dark band and a light button, standing upright and facing south (+z)"""
        def arc(rr, a0, a1, zz, steps):
            return [(cx + rr * math.cos(a0 + (a1 - a0) * i / steps), cy + rr * math.sin(a0 + (a1 - a0) * i / steps), zz) for i in range(steps + 1)]
        behind = (cx, cy, z - 1.0)

        self.face(arc(r * 1.12, 0, 2 * math.pi, z, n * 2)[:-1], band, behind, shade=False)
        hb = r * 0.12
        hy = math.asin(min(1.0, hb / r))
        self.face([(cx + r * math.cos(a), cy + r * math.sin(a), z + 0.05) for a in [hy + (math.pi - 2 * hy) * i / n for i in range(n + 1)]], top, behind, shade=False)
        self.face([(cx + r * math.cos(a), cy + r * math.sin(a), z + 0.05) for a in [math.pi + hy + (math.pi - 2 * hy) * i / n for i in range(n + 1)]], bottom, behind, shade=False)
        self.face(arc(r * 0.36, 0, 2 * math.pi, z + 0.10, n)[:-1], band, behind, shade=False)
        self.face(arc(r * 0.22, 0, 2 * math.pi, z + 0.15, n)[:-1], bottom, behind, shade=False)

    def bytes(self):

        pos = [(x * SIZE, BASE_Y + (y - BASE_Y) * SIZE, z * SIZE) for x, y, z in self.pos]
        return glb(pos, None, self.col, self.idx, {'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1]}, 'doubleSided': False})


def spire():
    """a slim stepped spire: four tiers of an eight-sided tower, each narrower, a gold crown ring near the top and a needle"""
    m = Mesh()
    navy, steel, gold, light = (0.16, 0.24, 0.55), (0.70, 0.76, 0.86), (0.98, 0.76, 0.20), (0.55, 0.80, 1.00)
    t = math.pi / 8
    y = BASE_Y
    tiers = [(3.6, 3.3, 3.2, navy), (3.0, 2.7, 3.6, navy), (2.4, 2.1, 3.8, navy), (1.8, 1.6, 3.4, navy)]
    for r0, r1, h, c in tiers:
        m.frustum(8, r0, r1, y, y + h, c, turn=t, cap_colour=steel)
        m.frustum(8, r1 + 0.35, r1 + 0.35, y + h - 0.01, y + h + 0.45, steel, turn=t)
        y += h + 0.45
    m.ring(16, 2.2, 3.0, y + 0.3, y + 1.0, gold)
    m.frustum(8, 1.4, 0.0, y, y + 4.6, light, turn=t)
    m.emblem(0.0, BASE_Y + 1.6, 3.40, 1.25)
    return m.bytes()


def crown():
    """a round white tower with a wide teal crown of battlements at the top and the emblem on its face"""
    m = Mesh()
    white, teal, dark, orange = (0.92, 0.93, 0.95), (0.10, 0.62, 0.62), (0.15, 0.22, 0.30), (1.0, 0.55, 0.12)
    y = BASE_Y
    m.frustum(12, 3.4, 2.6, y, y + 11.0, white, cap_colour=dark)
    m.frustum(12, 3.6, 3.6, y + 11.0, y + 12.2, teal)
    for i in range(6):
        a = 2 * math.pi * i / 6
        cx, cz = 3.0 * math.sin(a), 3.0 * math.cos(a)
        pts = lambda yy: [(cx + 0.9 * math.sin(a + d), yy, cz + 0.9 * math.cos(a + d)) for d in (-math.pi / 2, 0, math.pi / 2, math.pi)]
        lo, hi = pts(y + 12.2), pts(y + 14.0)
        inside = (cx, y + 13.1, cz)
        for k in range(4):
            j = (k + 1) % 4
            m.face([lo[k], lo[j], hi[j], hi[k]], teal, inside)
        m.face(hi, teal, (cx, y + 12, cz))
    m.frustum(12, 1.2, 0.0, y + 12.2, y + 16.5, orange)
    m.emblem(0.0, BASE_Y + 6.0, 3.12, 1.6, top=orange)
    return m.bytes()


def obelisk():
    """a tall six-sided obelisk in purple with a tilted gold halo and a bright tip"""
    m = Mesh()
    purple, gold, pale = (0.42, 0.22, 0.62), (0.98, 0.80, 0.25), (0.95, 0.90, 1.0)
    y = BASE_Y
    m.frustum(6, 3.0, 1.9, y, y + 14.0, purple, turn=math.pi / 6, cap_colour=pale)
    m.frustum(6, 1.9, 0.0, y + 14.0, y + 17.5, pale, turn=math.pi / 6)
    m.ring(18, 3.0, 3.8, y + 10.0, y + 10.6, gold)
    m.ring(18, 3.4, 4.0, y + 1.0, y + 1.5, gold)
    m.emblem(0.0, BASE_Y + 5.0, 2.45, 1.45, top=(0.98, 0.80, 0.25))
    return m.bytes()


DESIGNS = {'spire': spire, 'crown': crown, 'obelisk': obelisk}

if __name__ == '__main__':
    out = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else 'spire'
    if name not in DESIGNS:
        sys.exit('design must be one of ' + ', '.join(DESIGNS))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, 'wb').write(DESIGNS[name]())
    print('wrote', out, '(' + name + ')')
