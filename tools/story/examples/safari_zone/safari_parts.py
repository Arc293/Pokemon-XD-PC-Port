"""The Safari Zone's own models (round 8): snow ground, frozen ponds and ice spires as glTF files (.glb) with pictures made here from
numbers (noise), so nothing of the game is in them. make_recipes.py describes WHERE they go (its layout); this file knows how to make
them. The game has no snow of its own: round 7 tinted the arena's sand blue, which read as "frosty sand"; these are real snow and ice
pictures, and the snow fades into the sand's colour over its outer edge so it has no hard border.

Only the standard library (zlib, struct, json, math, random): the mod builder runs it on the player's PC.
"""
import json
import math
import random
import struct
import zlib



def png_bytes(w, h, rgb):
    """an 8-bit RGB PNG (rgb: list of (r, g, b) rows first)"""
    raw = b''.join(b'\x00' + bytes(c for px in rgb[y * w:(y + 1) * w] for c in px) for y in range(h))
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xFFFFFFFF)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + \
        chunk(b'IEND', b'')


class TileNoise:
    """value noise that repeats every `size` pixels (so a picture tiles without a seam): octaves of a random lattice, smoothly blended"""

    def __init__(self, size, seed, periods=(4, 8, 16, 32), weights=None):
        rnd = random.Random(seed)
        self.size = size
        self.octaves = []
        weights = weights or [0.5 ** i for i in range(len(periods))]
        for p, wt in zip(periods, weights):
            self.octaves.append((p, wt, [[rnd.random() for _ in range(p)] for _ in range(p)]))
        self.total = sum(wt for _, wt, _ in self.octaves)

    def __call__(self, x, y):
        v = 0.0
        for p, wt, g in self.octaves:
            fx, fy = x * p / self.size, y * p / self.size
            ix, iy = int(math.floor(fx)), int(math.floor(fy))
            tx, ty = fx - ix, fy - iy
            tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
            a, b = g[iy % p][ix % p], g[iy % p][(ix + 1) % p]
            c, d = g[(iy + 1) % p][ix % p], g[(iy + 1) % p][(ix + 1) % p]
            v += wt * ((a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty)
        return v / self.total


def clamp8(v):
    return max(0, min(255, int(round(v))))


def snow_picture(size=128, seed=7):
    """soft snow: white with blue-grey hollows, a fine grain and a few glints"""
    big = TileNoise(size, seed, (2, 4, 8), (1.0, 0.6, 0.3))
    fine = TileNoise(size, seed + 1, (16, 32, 64), (1.0, 0.8, 0.6))
    rnd = random.Random(seed + 2)
    px = []
    for y in range(size):
        for x in range(size):
            s = (big(x, y) - 0.5) * 1.6 + (fine(x, y) - 0.5) * 0.7
            r, g, b = 234 + 24 * s, 241 + 17 * s, 252 + 5 * s
            if rnd.random() < 0.006:
                r, g, b = 255, 255, 255
            px.append((clamp8(r), clamp8(g), clamp8(b)))
    return png_bytes(size, size, px)


def ice_picture(size=64, seed=11):
    """clear ice for spires and crystals: pale cyan, streaks running up (v), lighter facets"""
    streak = TileNoise(size, seed, (8, 16, 32), (1.0, 0.7, 0.5))
    rnd = random.Random(seed + 1)
    px = []
    for y in range(size):
        for x in range(size):
            s = streak(x, (y // 6) * 6) - 0.5 + 0.3 * (streak(x * 3 % size, y) - 0.5)
            r, g, b = 178 + 70 * s, 214 + 46 * s, 242 + 14 * s
            if rnd.random() < 0.01:
                r, g, b = 250, 254, 255
            px.append((clamp8(r), clamp8(g), clamp8(b)))
    return png_bytes(size, size, px)


def pond_picture(size=128, seed=21):
    """a frozen pond: deep blue under clear ice, lighter clouds of frost and thin white cracks"""
    cloud = TileNoise(size, seed, (2, 4, 8, 16), (1.0, 0.7, 0.4, 0.2))
    rnd = random.Random(seed + 1)
    img = []
    for y in range(size):
        for x in range(size):
            c = cloud(x, y)
            f = max(0.0, c - 0.45) * 2.2
            img.append([96 + 60 * c + 90 * f, 150 + 40 * c + 70 * f, 214 + 20 * c + 30 * f])
    for _ in range(9):
        x, y = rnd.uniform(0, size), rnd.uniform(0, size)
        a = rnd.uniform(0, 2 * math.pi)
        for _ in range(rnd.randint(30, 70)):
            a += rnd.uniform(-0.5, 0.5)
            x, y = (x + math.cos(a)) % size, (y + math.sin(a)) % size
            p = img[int(y) * size + int(x)]
            for k in range(3):
                p[k] = p[k] * 0.35 + 255 * 0.65
    return png_bytes(size, size, [tuple(clamp8(v) for v in p) for p in img])



def _area2(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))


def _inside(poly, x, z):
    odd, j = False, len(poly) - 1
    for i in range(len(poly)):
        xi, zi, xj, zj = poly[i][0], poly[i][1], poly[j][0], poly[j][1]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi:
            odd = not odd
        j = i
    return odd


def _edge_dist(poly, x, z):
    best = 1e9
    for i in range(len(poly)):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % len(poly)]
        dx, dz = bx - ax, bz - az
        L = dx * dx + dz * dz or 1e-9
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L))
        best = min(best, math.hypot(x - ax - t * dx, z - az - t * dz))
    return best


def _clip_rect(poly, x0, z0, x1, z1):
    """Sutherland-Hodgman: the polygon cut to the rectangle"""
    def clip(pts, inside, cross):
        out = []
        for i in range(len(pts)):
            a, b = pts[i - 1], pts[i]
            ia, ib = inside(a), inside(b)
            if ib:
                if not ia:
                    out.append(cross(a, b))
                out.append(b)
            elif ia:
                out.append(cross(a, b))
        return out
    def cx(v):
        return lambda a, b: (v, a[1] + (b[1] - a[1]) * (v - a[0]) / ((b[0] - a[0]) or 1e-9))
    def cz(v):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (v - a[1]) / ((b[1] - a[1]) or 1e-9), v)
    pts = list(poly)
    for inside, cross in ((lambda p: p[0] >= x0, cx(x0)), (lambda p: p[0] <= x1, cx(x1)), (lambda p: p[1] >= z0, cz(z0)), (lambda p: p[1] <= z1, cz(z1))):
        if not pts:
            break
        pts = clip(pts, inside, cross)
    return pts


def _ears(poly):
    """ear clipping (any simple polygon): triangles as index triples, turning the same way as the polygon"""
    n = len(poly)
    if n < 3:
        return []
    idx = list(range(n))
    ccw = _area2(poly) > 0
    tris, guard = [], 0
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    while len(idx) > 3 and guard < 4 * n * n:
        guard += 1
        found = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            cr = cross(a, b, c)
            if (cr > 1e-9) != ccw or abs(cr) < 1e-9:
                continue
            if any(_inside([a, b, c], *poly[j]) for j in idx if j not in (i0, i1, i2)):
                continue
            tris.append((i0, i1, i2))
            idx.pop(k)
            found = True
            break
        if not found:
            break
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


class Model:
    """one glTF model: a list of meshes (one material each)"""

    def __init__(self, double_sided=False):
        self.parts = []
        self.double_sided = double_sided

    def mesh(self, picture):
        m = {"pic": picture, "pos": [], "uv": [], "col": [], "tri": []}
        self.parts.append(m)
        return m

    @staticmethod
    def vert(m, p, uv, col):
        m["pos"].append(p), m["uv"].append(uv), m["col"].append(col)
        return len(m["pos"]) - 1

    @staticmethod
    def tri(m, a, b, c):
        """a triangle that faces where its corners turn counter-clockwise from (glTF's front)"""
        m["tri"].append((a, b, c))

    def corners(self):
        return sum(len(m["tri"]) * 3 for m in self.parts)

    def glb(self):
        bins, views, accs, meshes, mats, texs, imgs = bytearray(), [], [], [], [], [], []
        def view(data, target=None):
            while len(bins) % 4:
                bins.append(0)
            views.append({"buffer": 0, "byteOffset": len(bins), "byteLength": len(data), **({"target": target} if target else {})})
            bins.extend(data)
            return len(views) - 1
        pics = {}
        prims = []
        for m in self.parts:
            if not m["tri"]:
                continue
            if m["pic"] not in pics:
                imgs.append({"bufferView": view(m["pic"]), "mimeType": "image/png"})
                texs.append({"source": len(imgs) - 1, "sampler": 0})
                mats.append({"pbrMetallicRoughness": {"baseColorTexture": {"index": len(texs) - 1}, "metallicFactor": 0, "roughnessFactor": 1},
                             **({"doubleSided": True} if self.double_sided else {})})
                pics[m["pic"]] = len(mats) - 1
            n = len(m["pos"])
            pos = struct.pack('<%df' % (3 * n), *[c for p in m["pos"] for c in p])
            lo = [min(p[k] for p in m["pos"]) for k in range(3)]
            hi = [max(p[k] for p in m["pos"]) for k in range(3)]
            accs.append({"bufferView": view(pos, 34962), "componentType": 5126, "count": n, "type": "VEC3", "min": lo, "max": hi})
            a_pos = len(accs) - 1
            accs.append({"bufferView": view(struct.pack('<%df' % (2 * n), *[c for p in m["uv"] for c in p]), 34962), "componentType": 5126, "count": n, "type": "VEC2"})
            a_uv = len(accs) - 1
            accs.append({"bufferView": view(struct.pack('<%df' % (3 * n), *[max(0.0, min(1.0, c)) for p in m["col"] for c in p]), 34962), "componentType": 5126,
                         "count": n, "type": "VEC3"})
            a_col = len(accs) - 1
            ind = [i for t in m["tri"] for i in t]
            accs.append({"bufferView": view(struct.pack('<%dI' % len(ind), *ind), 34963), "componentType": 5125, "count": len(ind), "type": "SCALAR"})
            prims.append({"attributes": {"POSITION": a_pos, "TEXCOORD_0": a_uv, "COLOR_0": a_col}, "indices": len(accs) - 1, "material": pics[m["pic"]]})
        meshes.append({"primitives": prims})
        doc = {"asset": {"version": "2.0", "generator": "safari_parts.py"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
               "meshes": meshes, "materials": mats, "textures": texs, "images": imgs, "samplers": [{"wrapS": 10497, "wrapT": 10497}],
               "buffers": [{"byteLength": len(bins)}], "bufferViews": views, "accessors": accs}
        js = json.dumps(doc, separators=(',', ':')).encode()
        js += b' ' * (-len(js) % 4)
        while len(bins) % 4:
            bins.append(0)
        body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bins), 0x004E4942) + bytes(bins)
        return struct.pack('<III', 0x46546C67, 2, 12 + len(body)) + body


def ground(model, picture, poly, y, tile, grid, colour, edge_colour=None, fade=0.0, fade_poly=None):
    """a flat ground piece over the polygon [[x, z], ...]: cut into `grid` squares (so its colours can vary), the picture repeated every
    `tile` units. colour(x, z) -> (r, g, b) 0..1; within `fade` of the edge the colour runs to `edge_colour` (the ground beside it). A
    piece cut out of a bigger polygon fades at that polygon's edge (`fade_poly`), not at its cuts"""
    fp = fade_poly or poly
    m = model.mesh(picture)
    xs, zs = [p[0] for p in poly], [p[1] for p in poly]
    seen = {}
    def v(x, z):
        key = (round(x, 2), round(z, 2))
        if key not in seen:
            c = colour(x, z)
            if fade > 0 and edge_colour is not None:
                f = min(1.0, _edge_dist(fp, x, z) / fade)
                f = f * f * (3 - 2 * f)
                c = tuple(edge_colour[k] + (c[k] - edge_colour[k]) * f for k in range(3))
            seen[key] = Model.vert(m, (x, y, z), (x / tile, z / tile), c)
        return seen[key]
    gx = math.floor(min(xs) / grid) * grid
    while gx < max(xs):
        gz = math.floor(min(zs) / grid) * grid
        while gz < max(zs):
            piece = _clip_rect(poly, gx, gz, gx + grid, gz + grid)
            if len(piece) >= 3 and abs(_area2(piece)) > 1e-3:
                ids = [v(x, z) for x, z in piece]
                for a, b, c in _ears(piece):


                    pa, pb, pc = piece[a], piece[b], piece[c]
                    cr = (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0])
                    Model.tri(m, ids[a], ids[c], ids[b]) if cr > 0 else Model.tri(m, ids[a], ids[b], ids[c])
            gz += grid
        gx += grid
    return m


SUN = (-0.45, 0.8, 0.4)


def _shade(n, lo=0.62, span=0.45):
    l = math.sqrt(sum(c * c for c in SUN))
    d = sum(n[k] * SUN[k] / l for k in range(3))
    return lo + span * max(0.0, d)


def spire(model, picture, cx, cz, r, h, sides=6, lean=(0.0, 0.0), turn=0.0, tint=(1.0, 1.0, 1.0), base_y=0.0, shoulder=0.68):
    """an ice spire: a many-sided column narrowing to a point, leaning by `lean`; painted light per corner (no room lights on own
    models). Corners are shared between faces (a room's size counts every corner)."""
    m = model.mesh(picture)
    a0 = math.radians(turn)
    ys = base_y + h * shoulder
    top = Model.vert(m, (cx + lean[0] * 1.15, base_y + h, cz + lean[1] * 1.15), (0.5, 0.0), tuple(min(1.0, _shade((0, 1, 0)) * t) for t in tint))
    lo, hi = [], []
    for i in range(sides + 1):
        a = a0 + 2 * math.pi * i / sides
        n = (math.cos(a), 0.25, math.sin(a))
        c = tuple(min(1.0, _shade(n) * t) for t in tint)
        c2 = tuple(min(1.0, (_shade(n) + 0.08) * t) for t in tint)
        lo.append(Model.vert(m, (cx + r * math.cos(a), base_y, cz + r * math.sin(a)), (i / sides, 1.0), c))
        hi.append(Model.vert(m, (cx + 0.28 * r * math.cos(a) + lean[0], ys, cz + 0.28 * r * math.sin(a) + lean[1]), (i / sides, 0.32), c2))
    for i in range(sides):
        Model.tri(m, lo[i], hi[i + 1], lo[i + 1]), Model.tri(m, lo[i], hi[i], hi[i + 1])
        Model.tri(m, hi[i], top, hi[i + 1])
    return m


def disc(model, picture, cx, cz, rx, rz, y, tile, seed, n=28, rough=0.5, colour=(1.0, 1.0, 1.0), rim_colour=None, rim=0.0):
    """a flat ragged disc (a frozen pond): a ring of corners round a middle, lighter towards its rim when asked"""
    m = model.mesh(picture)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1 + rough * (0.08 * math.sin(3 * a + seed) + 0.05 * math.sin(5 * a + seed * 2.1) + 0.03 * math.sin(9 * a + seed * 0.7))
        pts.append((cx + rx * r * math.cos(a), cz + rz * r * math.sin(a)))
    mid = Model.vert(m, (cx, y, cz), (cx / tile, cz / tile), colour)
    inner = []
    if rim > 0 and rim_colour is not None:
        for x, z in pts:
            inner.append(Model.vert(m, (cx + (x - cx) * (1 - rim), y, cz + (z - cz) * (1 - rim)), ((cx + (x - cx) * (1 - rim)) / tile, (cz + (z - cz) * (1 - rim)) / tile), colour))
    outer = [Model.vert(m, (x, y, z), (x / tile, z / tile), rim_colour if rim_colour else colour) for x, z in pts]
    ring = inner if inner else outer
    for i in range(n):
        j = (i + 1) % n

        Model.tri(m, mid, ring[j], ring[i])
        if inner:
            Model.tri(m, inner[i], outer[j], outer[i]), Model.tri(m, inner[i], inner[j], outer[j])
    return m


def foliage_picture(size=64, seed=31):
    """needles: a grey picture (the colour comes from the corners: green, or white where snow lies)"""
    n = TileNoise(size, seed, (8, 16, 32), (1.0, 0.8, 0.7))
    rnd = random.Random(seed)
    px = []
    for y in range(size):
        for x in range(size):
            v = 0.72 + 0.5 * (n(x, y) - 0.5) + (0.12 if rnd.random() < 0.05 else 0.0)
            px.append((clamp8(255 * v),) * 3)
    return png_bytes(size, size, px)


def pine(model, picture, cx, cz, h, seed=0, sides=7):
    """a snowy pine: a short trunk and three tiers of branches (cones), snow lying on the upper part of each tier"""
    m = model.mesh(picture)
    rnd = random.Random(seed)
    turn = rnd.uniform(0, 1)
    snow, green, under, bark = (0.93, 0.96, 1.0), (0.20, 0.36, 0.26), (0.09, 0.17, 0.12), (0.42, 0.30, 0.22)
    def col(c, n):
        s = _shade(n, 0.7, 0.4)
        return tuple(min(1.0, c[k] * s) for k in range(3))

    r = h * 0.035
    for i in range(5):
        a, b = 2 * math.pi * i / 5, 2 * math.pi * (i + 1) / 5
        n = (math.cos((a + b) / 2), 0, math.sin((a + b) / 2))
        c = col(bark, n)
        p = [(cx + r * math.cos(a), 0, cz + r * math.sin(a)), (cx + r * math.cos(b), 0, cz + r * math.sin(b)),
             (cx + r * math.cos(b), h * 0.3, cz + r * math.sin(b)), (cx + r * math.cos(a), h * 0.3, cz + r * math.sin(a))]
        ids = [Model.vert(m, q, (i / 5, 1 - k // 2), c) for k, q in enumerate(p)]
        Model.tri(m, ids[0], ids[2], ids[1]), Model.tri(m, ids[0], ids[3], ids[2])

    for k, (y0, y1, rr) in enumerate(((0.18, 0.62, 0.30), (0.42, 0.84, 0.23), (0.64, 1.0, 0.15))):
        Y0, Y1, R = h * y0, h * y1, h * rr * rnd.uniform(0.9, 1.1)
        ym, rm = Y0 + (Y1 - Y0) * 0.5, R * 0.5
        A = Model.vert(m, (cx + rnd.uniform(-0.5, 0.5), Y1, cz + rnd.uniform(-0.5, 0.5)), (0.5, 0), col(snow, (0, 1, 0)))
        MA, RA, UA, TA = [], [], [], []
        for i in range(sides + 1):
            a = 2 * math.pi * (i + turn) / sides
            n = (math.cos(a), 0.6, math.sin(a))
            droop = 0.06 * h * (1 if i % 2 else 0.6)
            MA.append(Model.vert(m, (cx + rm * math.cos(a), ym, cz + rm * math.sin(a)), (i / sides, 0.5), col(snow, n)))
            RA.append(Model.vert(m, (cx + R * math.cos(a), Y0 - droop, cz + R * math.sin(a)), (i / sides, 1), col(green, n)))
            UA.append(Model.vert(m, (cx + R * math.cos(a), Y0 - droop, cz + R * math.sin(a)), (i / sides, 1), under))
            TA.append(Model.vert(m, (cx + r * 1.2 * math.cos(a), Y0 + (Y1 - Y0) * 0.15, cz + r * 1.2 * math.sin(a)), (i / sides, 0.8), under))
        for i in range(sides):
            Model.tri(m, A, MA[i + 1], MA[i])
            Model.tri(m, MA[i], RA[i + 1], RA[i]), Model.tri(m, MA[i], MA[i + 1], RA[i + 1])
            Model.tri(m, UA[i], UA[i + 1], TA[i + 1]), Model.tri(m, UA[i], TA[i + 1], TA[i])
    return m







def _pic(size, fn):
    return png_bytes(size, size, [tuple(clamp8(c) for c in fn(x, y)) for y in range(size) for x in range(size)])


def wood_picture(size=64, seed=41):
    """weathered planks running up the picture (v): warm brown, fine grain, each plank a little different; the seam between planks only a
    shade darker (round 8's planks had black gaps)"""
    grain = TileNoise(size, seed, (2, 4, 32, 64), (0.4, 0.3, 0.8, 0.5))
    rnd = random.Random(seed)
    planks = [rnd.uniform(0.86, 1.1) for _ in range(4)]
    def f(x, y):
        k = x * 4 // size
        g = grain(x, (y // 3) * 3 % size) - 0.5
        v = planks[k] * (1 + 0.35 * g)
        if x % (size // 4) == 0:
            v *= 0.8
        return (148 * v, 104 * v, 66 * v)
    return _pic(size, f)


def shingle_picture(size=64, seed=43):
    """cypress-bark shingles in rows (v down the roof): grey-brown, each row's lower edge a little darker"""
    n = TileNoise(size, seed, (4, 8, 32), (1.0, 0.7, 0.5))
    def f(x, y):
        row = y % (size // 8)
        shift = (y // (size // 8)) * 5
        v = 0.85 + 0.35 * (n((x + shift) % size, y) - 0.5) - (0.18 if row >= size // 8 - 2 else 0.0) - (0.08 if (x + shift) % 11 == 0 else 0)
        return (118 * v, 98 * v, 82 * v)
    return _pic(size, f)


def stone_picture(size=64, seed=47):
    """dressed stone blocks: light grey with a warm tint, soft joints (not black), a little weathering"""
    n = TileNoise(size, seed, (4, 8, 16, 32), (1.0, 0.7, 0.5, 0.3))
    def f(x, y):
        bh = size // 4
        off = (size // 4) if (y // bh) % 2 else 0
        j = (y % bh < 2) or ((x + off) % (size // 2) < 2)
        v = 0.9 + 0.3 * (n(x, y) - 0.5) - (0.12 if j else 0.0)
        return (184 * v, 178 * v, 164 * v)
    return _pic(size, f)


def rock_picture(size=64, seed=53):
    """rough rock: grey with darker cracks and lighter crusts (for boulders, standing stones, the cave's hill)"""
    n = TileNoise(size, seed, (2, 4, 8, 16, 32), (1.0, 0.8, 0.6, 0.4, 0.3))
    c = TileNoise(size, seed + 3, (8, 16), (1.0, 0.6))
    def f(x, y):
        v = 0.8 + 0.5 * (n(x, y) - 0.5)
        v *= 0.7 if abs(c(x, y) - 0.5) < 0.025 else 1.0
        return (205 * v, 203 * v, 200 * v)
    return _pic(size, f)


def plain_picture(rgb, size=16, seed=59, grain=0.12):
    """a nearly even colour with a light grain (paper, rope, moss, dark wood): the corners give the rest of the colour"""
    n = TileNoise(size, seed, (4, 8), (1.0, 0.5))
    return _pic(size, lambda x, y: tuple(c * (1 + grain * (n(x, y) - 0.5) * 2) for c in rgb))


def _n(a, b, c):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
    l = math.sqrt(sum(k * k for k in n)) or 1
    return tuple(k / l for k in n)


def quad(m, pts, uvs, col, shade=True):
    """one flat face (3 or 4 corners, counter-clockwise seen from the side that shows), its light painted in from its normal"""
    n = _n(pts[0], pts[1], pts[2])
    s = _shade(n, 0.58, 0.5) if shade else 1.0
    c = col if callable(col) else (lambda p, _c=col: _c)
    ids = [Model.vert(m, p, uv, tuple(min(1.0, k * s) for k in c(p))) for p, uv in zip(pts, uvs)]
    Model.tri(m, ids[0], ids[1], ids[2])
    if len(ids) == 4:
        Model.tri(m, ids[0], ids[2], ids[3])


def box(m, x0, y0, z0, x1, y1, z1, col, tile=16.0, top=True, bottom=False, sides=True, top_col=None):
    """a box whose pictures are laid on in world units (so neighbouring boxes line up); `top_col` = another colour for the top (moss)"""
    U = lambda a: a / tile
    if top:
        quad(m, [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], [(U(x0), U(z0)), (U(x0), U(z1)), (U(x1), U(z1)), (U(x1), U(z0))], top_col or col)
    if bottom:
        quad(m, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)], col)
    if sides:
        quad(m, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(U(x0), U(-y0)), (U(x1), U(-y0)), (U(x1), U(-y1)), (U(x0), U(-y1))], col)
        quad(m, [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], [(U(-x1), U(-y0)), (U(-x0), U(-y0)), (U(-x0), U(-y1)), (U(-x1), U(-y1))], col)
        quad(m, [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], [(U(z1), U(-y0)), (U(z0), U(-y0)), (U(z0), U(-y1)), (U(z1), U(-y1))], col)
        quad(m, [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], [(U(z0), U(-y0)), (U(z1), U(-y0)), (U(z1), U(-y1)), (U(z0), U(-y1))], col)


def _c(col, p):
    return col(p) if callable(col) else col


def column(m, cx, cz, r, y0, y1, col, sides=8, tile=8.0, cap=True, r_top=None, turn=0.0):
    """an upright many-sided post (round when sides is high), a cap on top"""
    rt = r if r_top is None else r_top
    a0 = math.radians(turn)
    ring = [(math.cos(a0 + 2 * math.pi * i / sides), math.sin(a0 + 2 * math.pi * i / sides)) for i in range(sides + 1)]
    for i in range(sides):
        (ca, sa), (cb, sb) = ring[i], ring[i + 1]
        quad(m, [(cx + r * ca, y0, cz + r * sa), (cx + rt * ca, y1, cz + rt * sa), (cx + rt * cb, y1, cz + rt * sb), (cx + r * cb, y0, cz + r * sb)],
             [(i / sides * 2, y0 / tile), (i / sides * 2, y1 / tile), ((i + 1) / sides * 2, y1 / tile), ((i + 1) / sides * 2, y0 / tile)], col)
    if cap:
        lit = lambda p: tuple(min(1.0, k * _shade((0, 1, 0), 0.58, 0.5)) for k in _c(col, p))
        mid = Model.vert(m, (cx, y1, cz), (0.5, 0.5), lit((cx, y1, cz)))
        ids = [Model.vert(m, (cx + rt * c, y1, cz + rt * s), (0.5 + 0.5 * c, 0.5 + 0.5 * s), lit((cx + rt * c, y1, cz + rt * s))) for c, s in ring]
        for i in range(sides):
            Model.tri(m, mid, ids[i + 1], ids[i])


def blob_rock(m, cx, cy, cz, rx, ry, rz, seed, col, snow=None, rough=0.22, rings=7, segs=12, flat_bottom=True, avoid=None, snow_from=0.45):
    """a boulder: a sphere pushed in and out by noise, flattened where it meets the ground. `snow` = the colour of faces that look up
    (snow lying on it; or moss). `avoid(x, y, z)` may move a corner (the cave's opening is kept free)."""
    rnd = random.Random(seed)
    bumps = [(rnd.uniform(0, 6.3), rnd.uniform(0, 6.3), rnd.uniform(0.5, 1.0)) for _ in range(5)]
    def radius(th, ph):
        v = 1.0
        for k, (a, b, w) in enumerate(bumps):
            v += rough * w * math.sin((k + 2) * th + a) * math.sin((k + 1) * ph + b) / (k + 1) ** 0.5
        return v
    grid = []
    for i in range(rings + 1):
        ph = math.pi * i / rings
        row = []
        for j in range(segs):
            th = 2 * math.pi * j / segs
            k = radius(th, ph)
            x, y, z = cx + rx * k * math.sin(ph) * math.cos(th), cy + ry * k * math.cos(ph), cz + rz * k * math.sin(ph) * math.sin(th)
            if flat_bottom and y < 0:
                y = -0.5
            if avoid is not None:
                x, y, z = avoid(x, y, z)
            row.append((x, y, z))
        grid.append(row)
    def colour(n):
        s = _shade(n, 0.55, 0.55)
        c = col
        if snow is not None and n[1] > snow_from:
            t = min(1.0, (n[1] - snow_from) / 0.3)
            c = tuple(col[q] + (snow[q] - col[q]) * t for q in range(3))
        return tuple(min(1.0, q * s) for q in c)

    acc = {}
    faces = []
    for i in range(rings):
        for j in range(segs):
            q = [(i, j), (i, (j + 1) % segs), (i + 1, (j + 1) % segs), (i + 1, j)]
            for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                pa, pb, pc = (grid[u][v] for u, v in t)
                if pa == pb or pb == pc or pa == pc:
                    continue
                n = _n(pa, pb, pc)
                faces.append(t)
                for key in t:
                    k = acc.setdefault(grid[key[0]][key[1]], [0.0, 0.0, 0.0])
                    for e in range(3):
                        k[e] += n[e]
    ids = {}
    for t in faces:
        out = []
        for u, v in t:
            p = grid[u][v]
            if p not in ids:
                nn = acc[p]
                l = math.sqrt(sum(e * e for e in nn)) or 1
                ids[p] = Model.vert(m, p, (p[0] / 24 + p[1] / 48, p[2] / 24 + p[1] / 48), colour(tuple(e / l for e in nn)))
            out.append(ids[p])
        if len(set(out)) == 3:
            Model.tri(m, out[0], out[1], out[2])


def _slab_quad(m, pts, col, uv_scale=1.0):
    quad(m, pts, [(0, 0), (uv_scale, 0), (uv_scale, uv_scale), (0, uv_scale)], col)


def shrine(mw, mr, ms, mk, mm, mp, mo, md, cx, cz, seed=5):
    """the Safari's shrine (round 9: option A + option B, more elaborate): a wooden shrine house on a two-step stone terrace with
    steps to the east, a long front roof over a veranda, crossed beams and logs on the ridge, a sacred rope with paper streamers, an
    offering box; two stone lanterns and a stone altar with offerings before the steps; a ring of mossy standing stones round it all, open
    to the east (the stone way); moss on the ground; a flagstone path. mw wood, mr roof shingles, ms dressed stone, mk rough rock, mm moss,
    mp paper (and other plain colours), mo rope, md dark. Answers the collision boxes [cx, cz, sx, sz] of what stands."""
    rnd = random.Random(seed)
    wood, beam, deck = (1.0, 0.95, 0.92), (0.74, 0.64, 0.58), (0.92, 0.88, 0.82)
    stone, mossy = (1.0, 1.0, 1.0), (0.62, 0.78, 0.48)
    boxes = []
    X = lambda x: cx + x
    Z = lambda z: cz + z

    box(ms, X(-38), 0, Z(-34), X(32), 4.5, Z(34), stone, tile=16, top_col=lambda p: mossy if (abs(p[2] - cz) > 30 or p[0] < cx - 34) else stone)
    box(ms, X(-31), 4.5, Z(-27), X(25), 9, Z(27), stone, tile=16)
    for k in range(4):
        y = 9 - 2.25 * (k + 1)
        box(ms, X(25 + 5.5 * k), 0, Z(-11), X(30.5 + 5.5 * k), y + 0.01, Z(11), stone, tile=16)
    boxes.append([cx - 3, cz, 72, 70])
    boxes.append([cx + 36, cz, 26, 24])
    y0 = 9.0

    hx0, hx1, hz0, hz1, hh = -24, 12, -16, 16, 20
    box(mw, X(hx0), y0, Z(hz0), X(hx1), y0 + hh, Z(hz1), wood, tile=12, top=False)
    for px, pz in ((hx0, hz0), (hx0, hz1), (hx1, hz0), (hx1, hz1), (hx0, 0), (hx1 + 0.3, -9.5), (hx1 + 0.3, 9.5)):
        column(mw, X(px), Z(pz), 1.9, y0, y0 + hh + 1.5, beam, sides=10)
    box(mw, X(hx0 - 1), y0 + hh - 2.5, Z(hz0 - 1), X(hx1 + 1), y0 + hh, Z(hz1 + 1), beam, tile=12)
    box(mw, X(hx0 - 1), y0, Z(hz0 - 1), X(hx1 + 1), y0 + 1.6, Z(hz1 + 1), beam, tile=12, top=False)

    dz0, dz1, dy1 = -7, 7, y0 + 15
    quad(md, [(X(hx1 + 0.05), y0 + 1.6, Z(dz1)), (X(hx1 + 0.05), y0 + 1.6, Z(dz0)), (X(hx1 + 0.05), dy1, Z(dz0)), (X(hx1 + 0.05), dy1, Z(dz1))],
         [(0, 0), (1, 0), (1, 1), (0, 1)], (0.2, 0.16, 0.13), shade=False)
    for k in range(6):
        z = dz0 + 1 + k * 2.4
        box(mw, X(hx1 + 0.1), y0 + 8, Z(z), X(hx1 + 0.8), dy1, Z(z + 0.8), beam, tile=12, top=False)
    box(mw, X(hx1 + 0.1), dy1, Z(dz0 - 1), X(hx1 + 1.0), dy1 + 1.6, Z(dz1 + 1), beam, tile=12)

    box(mw, X(hx1), y0 + 1.2, Z(hz0), X(hx1 + 11), y0 + 2.2, Z(hz1), deck, tile=12)
    for pz in (hz0 + 1.5, hz1 - 1.5):
        column(mw, X(hx1 + 10), Z(pz), 1.6, y0 + 2.2, y0 + hh + 3, beam, sides=10)
    box(mw, X(hx1 + 8.5), y0 + hh + 1, Z(hz0 - 1), X(hx1 + 11.5), y0 + hh + 3, Z(hz1 + 1), beam, tile=12)

    box(mw, X(hx1 + 3), y0 + 2.2, Z(-6), X(hx1 + 8), y0 + 6.5, Z(6), (0.7, 0.55, 0.45), tile=8)
    for k in range(5):
        box(md, X(hx1 + 3.2), y0 + 6.5, Z(-5.5 + k * 2.4), X(hx1 + 7.8), y0 + 6.9, Z(-4.5 + k * 2.4), (0.3, 0.24, 0.2), tile=8, sides=False)


    ry = y0 + hh + 17
    ridge_x = (hx0 + hx1) / 2 - 2
    over = 6.0
    ze0, ze1 = Z(hz0 - over), Z(hz1 + over)
    def slope(sign, length):
        prof = [(0.0, 0.0), (0.4, 0.45), (0.75, 0.78), (1.0, 0.92)]
        drop = ry - (y0 + hh - 2)
        pts = [(X(ridge_x + sign * length * a), ry - drop * b) for a, b in prof]
        for k in range(len(pts) - 1):
            (xa, ya), (xb, yb) = pts[k], pts[k + 1]
            v0, v1 = k * 1.2, (k + 1) * 1.2
            top = [(xa, ya, ze0), (xa, ya, ze1), (xb, yb, ze1), (xb, yb, ze0)]
            under = [(xa, ya - 1.3, ze0), (xb, yb - 1.3, ze0), (xb, yb - 1.3, ze1), (xa, ya - 1.3, ze1)]
            if sign < 0:
                top, under = top[::-1], under[::-1]
            quad(mr, top, [(0, v0), (3, v0), (3, v1), (0, v1)] if sign > 0 else [(0, v1), (3, v1), (3, v0), (0, v0)], (1, 1, 1))
            quad(md, under, [(0, 0), (1, 0), (1, 1), (0, 1)], (0.42, 0.34, 0.28), shade=False)
            for zz in (ze0, ze1):
                e = [(xa, ya, zz), (xb, yb, zz), (xb, yb - 1.3, zz), (xa, ya - 1.3, zz)]
                if (zz == ze1) == (sign > 0):
                    e = e[::-1]
                quad(mw, e, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], beam)
        xe, ye = pts[-1]
        f = [(xe, ye, ze0), (xe, ye, ze1), (xe, ye - 1.3, ze1), (xe, ye - 1.3, ze0)]
        quad(mw, f if sign > 0 else f[::-1], [(0, 0), (4, 0), (4, 0.2), (0, 0.2)], beam)
    slope(-1, (ridge_x - hx0) + over + 2)
    slope(1, (hx1 + 11 - ridge_x) + over)

    for zz, o in ((Z(hz0), -1), (Z(hz1), 1)):
        tri = [(X(hx0), y0 + hh, zz), (X(ridge_x), ry - 1.5, zz), (X(hx1), y0 + hh, zz)]
        quad(mw, tri if o < 0 else tri[::-1], [(0, 1), (0.5, 0), (1, 1)], wood)
    box(mw, X(ridge_x - 2), ry - 1, ze0 - 1, X(ridge_x + 2), ry + 2.2, ze1 + 1, beam, tile=12)
    for k in range(4):
        z = hz0 + 3 + k * (hz1 - hz0 - 6) / 3
        box(mw, X(ridge_x - 4), ry + 2.0, Z(z - 1.1), X(ridge_x + 4), ry + 3.8, Z(z + 1.1), beam, tile=8)
    for zz in (ze0 - 1, ze1 + 1):
        for s in (-1, 1):
            bx = X(ridge_x)
            for side in (-0.6, 0.6):
                pts = [(bx - s * 0.9, ry, zz + side), (bx + s * 5.5, ry + 8.5, zz + side), (bx + s * 7.0, ry + 7.6, zz + side), (bx + s * 0.6, ry - 1.0, zz + side)]
                if (s > 0) != (side > 0):
                    pts = pts[::-1]
                quad(mw, pts, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], beam)

    n = 12
    rope = []
    for k in range(n + 1):
        t = k / n
        rope.append((X(hx1 + 10.9), y0 + hh + 0.6 - 3.2 * 4 * t * (1 - t), Z(hz0 + 1.5 + (hz1 - hz0 - 3) * t)))
    for k in range(n):
        a, b = rope[k], rope[k + 1]
        r = 1.15 - 0.55 * abs(k / n - 0.5)
        for q in range(6):
            t0, t1 = 2 * math.pi * q / 6, 2 * math.pi * (q + 1) / 6
            P = lambda p, t: (p[0] + r * math.cos(t), p[1] + r * math.sin(t), p[2])
            quad(mo, [P(a, t0), P(b, t0), P(b, t1), P(a, t1)], [(q / 6, k / 2), (q / 6, (k + 1) / 2), ((q + 1) / 6, (k + 1) / 2), ((q + 1) / 6, k / 2)], (1, 0.95, 0.82))
    for k in (3, 6, 9):
        x, y, z = rope[k]
        for j in range(3):
            yy, dz = y - 1.1 - j * 1.3, (0.35 if j % 2 else -0.35)
            p = [(x + 0.3, yy, z - 0.55 + dz), (x + 0.3, yy, z + 0.55 + dz), (x + 0.3, yy - 1.3, z + 0.55 - dz), (x + 0.3, yy - 1.3, z - 0.55 - dz)]
            quad(mp, p[::-1], [(0, 0), (1, 0), (1, 1), (0, 1)], (1, 1, 1), shade=False)
            quad(mp, [(x - 0.1, q[1], q[2]) for q in p], [(0, 0), (1, 0), (1, 1), (0, 1)], (0.88, 0.88, 0.88), shade=False)

    for lz in (-24, 24):
        lx = 56
        column(ms, X(lx), Z(lz), 4.2, 0, 2.0, stone, sides=6)
        column(ms, X(lx), Z(lz), 1.7, 2.0, 12, stone, sides=8)
        column(ms, X(lx), Z(lz), 3.6, 12, 13.2, stone, sides=6)
        box(ms, X(lx - 2.6), 13.2, Z(lz - 2.6), X(lx + 2.6), 18.5, Z(lz + 2.6), stone, tile=8)
        for ox, oz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            x0, z0 = X(lx + ox * 2.7), Z(lz + oz * 2.7)
            w = 1.5
            pts = [(x0 + oz * w, 14.3, z0 - ox * w), (x0 - oz * w, 14.3, z0 + ox * w), (x0 - oz * w, 17.4, z0 + ox * w), (x0 + oz * w, 17.4, z0 - ox * w)]
            quad(mp, pts, [(0, 0), (1, 0), (1, 1), (0, 1)], (1.0, 0.82, 0.5), shade=False)
        column(ms, X(lx), Z(lz), 5.2, 18.5, 21.5, stone, sides=6, r_top=1.2)
        column(ms, X(lx), Z(lz), 1.1, 21.5, 23.5, stone, sides=6, r_top=0.4)
        boxes.append([cx + lx, cz + lz, 9, 9])

    ax = 64
    box(ms, X(ax - 3), 0, Z(-10), X(ax + 3), 6, Z(-6), stone, tile=8)
    box(ms, X(ax - 3), 0, Z(6), X(ax + 3), 6, Z(10), stone, tile=8)
    box(ms, X(ax - 5), 6, Z(-12.5), X(ax + 5), 8.2, Z(12.5), stone, tile=8, top_col=lambda p: mossy if abs(p[2] - cz) > 10 else stone)
    column(mw, X(ax), Z(0), 3.2, 8.2, 9.8, (0.55, 0.38, 0.26), sides=10, r_top=4.0)
    for k in range(9):
        a = 2 * math.pi * k / 9
        r = 0 if k == 0 else 2.0
        col = ((0.95, 0.25, 0.2), (0.98, 0.6, 0.18), (0.62, 0.28, 0.72))[k % 3]
        blob_rock(mp, X(ax + r * math.cos(a)), 10.4 + (0.8 if k == 0 else 0), Z(r * math.sin(a)), 1.1, 1.0, 1.1, 300 + k, col, rough=0.05, rings=4,
                  segs=6, flat_bottom=False)
    for jz in (-7.5, 7.5):
        column(mp, X(ax), Z(jz), 1.3, 8.2, 11.5, (0.96, 0.96, 0.93), sides=8, r_top=0.7)
        column(mp, X(ax), Z(jz), 0.7, 11.5, 12.6, (0.96, 0.96, 0.93), sides=8, r_top=1.0)
    boxes.append([cx + ax, cz, 12, 27])

    for k in range(11):
        a = math.radians(30 + k * 22)
        r = 84 + rnd.uniform(-4, 4)
        sx, sz = r * math.cos(a) - 6, r * 0.92 * math.sin(a)
        h = rnd.uniform(20, 32)
        w = rnd.uniform(6.5, 9.5)
        blob_rock(mk, X(sx), h * 0.42, Z(sz), w * 0.8, h * 0.5, w * 0.55, 400 + k, (1.0, 0.98, 0.93), snow=(0.56, 0.72, 0.4), rough=0.12, rings=6, segs=9,
                  snow_from=0.55)
        boxes.append([cx + sx, cz + sz, w * 1.4, w * 1.2])

    for k in range(9):
        a = math.radians(rnd.uniform(30, 250))
        r = rnd.uniform(64, 100)
        bx, bz = r * math.cos(a) - 6, r * 0.92 * math.sin(a)
        s = rnd.uniform(3, 5.5)
        blob_rock(mk, X(bx), s * 0.3, Z(bz), s * 1.3, s * 0.8, s, 500 + k, (0.8, 0.8, 0.76), snow=(0.48, 0.64, 0.36), rough=0.2, rings=5, segs=8)
        boxes.append([cx + bx, cz + bz, s * 2, s * 1.8])

    for k in range(12):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(40, 64)
        mx, mz = X(r * math.cos(a) - 4), Z(r * math.sin(a))
        if mx > cx + 30 and abs(mz - cz) < 34:
            continue
        rr = rnd.uniform(5, 11)
        mid = Model.vert(mm, (mx, 0.55, mz), (0.5, 0.5), (0.5, 0.64, 0.34))
        ring = [Model.vert(mm, (mx + rr * (1 + 0.25 * math.sin(3 * t + k)) * math.cos(t), 0.5, mz + rr * (1 + 0.25 * math.sin(3 * t + k)) * math.sin(t)),
                           (0.5 + 0.5 * math.cos(t), 0.5 + 0.5 * math.sin(t)), (0.66, 0.76, 0.46)) for t in [2 * math.pi * j / 10 for j in range(11)]]
        for j in range(10):
            Model.tri(mm, mid, ring[j + 1], ring[j])
    return boxes


def cave_mouth_model(mk, md, mi, wx, wz, seed=9, face_east=True):
    """the frosty cave's mouth (round 9: a real opening, not a flat rock face): a rocky hill on the north edge with snow lying on it,
    an arched tunnel going in (its walls darker the deeper they go, black at its end), an overhanging lip over the opening with icicles
    hanging under it. The opening faces south (+z) at (cx, cz). mk rock, md dark, mi ice / snow. Answers collision boxes [cx, cz, sx, sz]
    (the tunnel stays walkable up to where the room changes)."""
    rnd = random.Random(seed)

    cx, cz = 0.0, 0.0
    start = [len(m["pos"]) for m in (mk, md, mi)]
    W, H, D = 34.0, 30.0, 70.0
    rock, snow = (0.62, 0.64, 0.7), (1.0, 1.0, 1.0)
    arch = [(-W / 2 * math.cos(math.pi * i / 10), H * 0.62 + H * 0.38 * math.sin(math.pi * i / 10)) for i in range(11)]
    prof = [(-W / 2, 0)] + arch + [(W / 2, 0)]
    steps = 6
    for s in range(steps):
        z0, z1 = cz + 2 - D * s / steps, cz + 2 - D * (s + 1) / steps
        k0, k1 = 0.34 * (1 - s / steps) ** 2.2 + 0.02, 0.34 * (1 - (s + 1) / steps) ** 2.2 + 0.02
        n0, n1 = 1 - 0.18 * s / steps, 1 - 0.18 * (s + 1) / steps
        for i in range(len(prof) - 1):
            (xa, ya), (xb, yb) = prof[i], prof[i + 1]
            pts = [(cx + xa * n0, ya * n0, z0), (cx + xa * n1, ya * n1, z1), (cx + xb * n1, yb * n1, z1), (cx + xb * n0, yb * n0, z0)]
            cols = [tuple(q * k for q in rock) for k in (k0, k1, k1, k0)]
            ids = [Model.vert(mk, p, (p[0] / 20 + p[2] / 30, p[1] / 20), c) for p, c in zip(pts, cols)]
            Model.tri(mk, ids[0], ids[1], ids[2]), Model.tri(mk, ids[0], ids[2], ids[3])
        pts = [(cx - W / 2 * n0, 0.95, z0), (cx + W / 2 * n0, 0.95, z0), (cx + W / 2 * n1, 0.95, z1), (cx - W / 2 * n1, 0.95, z1)]
        f0, f1 = tuple(q * min(1, k0 * 1.3 + 0.05) for q in (0.88, 0.9, 0.96)), tuple(q * min(1, k1 * 1.3 + 0.03) for q in (0.88, 0.9, 0.96))
        ids = [Model.vert(mi, p, (p[0] / 30, p[2] / 30), c) for p, c in zip(pts, (f0, f0, f1, f1))]
        Model.tri(mi, ids[0], ids[1], ids[2]), Model.tri(mi, ids[0], ids[2], ids[3])
    zb = cz + 2 - D

    zv = cz - 26
    vm = Model.vert(md, (cx, H * 0.45, zv), (0.5, 0.5), (0.02, 0.02, 0.03))
    vr = [Model.vert(md, (cx + x * 0.94, y * 0.94, zv), (0, 0), (0.02, 0.02, 0.03)) for x, y in prof]
    for i in range(len(vr) - 1):
        Model.tri(md, vm, vr[i + 1], vr[i])
    Model.tri(md, vm, vr[0], vr[-1])
    back = [(cx + x * 0.82, y * 0.82, zb) for x, y in prof]
    mid = Model.vert(md, (cx, H * 0.4, zb), (0.5, 0.5), (0.03, 0.03, 0.04))
    ids = [Model.vert(md, p, (0, 0), (0.03, 0.03, 0.04)) for p in back]
    for i in range(len(ids) - 1):
        Model.tri(md, mid, ids[i + 1], ids[i])
    Model.tri(md, mid, ids[0], ids[-1])
    def avoid(x, y, z):
        if z > zb - 4 and z < cz + 16 and abs(x - cx) < W / 2 + 3 and y < H + 4:
            if y > H * 0.72:
                return x, H + 4, z
            return (cx - W / 2 - 3 if x < cx else cx + W / 2 + 3), y, z
        return x, y, z
    hill = [(-48, 17, -16, 30, 27, 28), (48, 15, -14, 30, 25, 26), (0, 44, -30, 46, 22, 40), (-84, 11, -26, 32, 21, 32), (86, 10, -28, 34, 19, 30),
            (-32, 32, -56, 42, 27, 36), (36, 30, -58, 42, 27, 36), (0, 56, -74, 52, 22, 40), (-124, 7, -36, 32, 15, 30), (124, 7, -40, 32, 14, 30),
            (-66, 6, 6, 15, 10, 13), (68, 5, 8, 14, 9, 12)]
    for k, (ox, oy, oz, rx, ry, rz) in enumerate(hill):
        blob_rock(mk, cx + ox, oy, cz + oz, rx, ry, rz, 600 + k, rock, snow=snow, rough=0.2, rings=7, segs=13, avoid=avoid, snow_from=0.25)

    blob_rock(mk, cx, H + 6, cz + 5, W * 0.9, 6.5, 13, 690, rock, snow=snow, rough=0.12, rings=7, segs=14, flat_bottom=False)


    def half_width(y):
        if y <= H * 0.62:
            return W / 2
        t = min(1.0, (y - H * 0.62) / (H * 0.38))
        return W / 2 * math.sqrt(max(0.0, 1 - t * t))
    def keep_open(x, y, z):
        if z < cz + 14 and y < H - 0.5:
            hw = half_width(y) - 1.2
            if abs(x - cx) < hw:
                return (cx - hw if x < cx else cx + hw), y, z
        return x, y, z
    rim = [(-W / 2 - 1.5, 3.5, 7.5, 6.5), (-W / 2 - 2.0, 11.0, 6.5, 7.0), (-W / 2 - 1.0, 18.0, 6.0, 6.0), (-W * 0.36, H * 0.88, 6.5, 5.5),
           (W / 2 + 1.5, 4.0, 8.0, 6.0), (W / 2 + 2.0, 12.0, 6.0, 7.5), (W / 2 + 0.5, 19.5, 6.5, 5.5), (W * 0.36, H * 0.9, 6.0, 5.5),
           (-W / 2 + 0.5, 14.5, 7.5, 6.0), (W / 2 - 0.5, 15.5, 7.0, 6.5), (-W * 0.44, H * 0.76, 6.0, 5.0), (W * 0.44, H * 0.78, 6.0, 5.0)]
    for k, (ox, oy, r, ry) in enumerate(rim):
        blob_rock(mk, cx + ox, oy, cz + 3.5 + rnd.uniform(-0.8, 0.8), r, ry, r * 0.8, 720 + k, rock, snow=snow, rough=0.3, rings=5, segs=8,
                  flat_bottom=True, avoid=keep_open, snow_from=0.3)

    for k, (ox, oz, r) in enumerate([(-W / 2 - 7, 11, 6.0), (W / 2 + 8, 12, 5.0), (-W / 2 - 15, 6, 4.0), (W / 2 + 15, 7, 4.5)]):
        blob_rock(mk, cx + ox, r * 0.45, cz + oz, r, r * 0.8, r * 0.9, 740 + k, rock, snow=snow, rough=0.28, rings=5, segs=8, snow_from=0.3)
    for k, (ox, oz, rx, ry, rz) in enumerate([(-W / 2 - 3, 8, 11, 5.0, 8), (W / 2 + 3, 9, 12, 4.6, 8), (0, 9, W * 0.62, 1.1, 7), (-W / 2 - 12, 14, 8, 3.4, 6),
                                              (W / 2 + 13, 15, 8, 3.0, 6)]):
        blob_rock(mi, cx + ox, 0.0, cz + oz, rx, ry, rz, 760 + k, snow, rough=0.18, rings=4, segs=10)

    for k in range(19):
        x = cx - W * 0.75 + W * 1.5 * k / 18 + rnd.uniform(-0.8, 0.8)
        f = max(0.0, 1 - ((x - cx) / (W * 0.9)) ** 2)
        zz = cz + 5 + 12 * math.sqrt(f) * 0.92 + rnd.uniform(-1.2, 0.3)
        top = H + 6 - 6.5 * math.sqrt(f) * 0.75 + 0.6
        ln = rnd.uniform(4, 11) * (0.5 + 0.6 * f)
        r = rnd.uniform(0.7, 1.3)
        tip = Model.vert(mi, (x + rnd.uniform(-0.3, 0.3), top - ln, zz), (0.5, 1.0), (0.86, 0.94, 1.0))
        ring = []
        for i in range(6):
            a = 2 * math.pi * i / 6
            ring.append(Model.vert(mi, (x + r * math.cos(a), top, zz + r * math.sin(a)), (i / 6, 0),
                                   tuple(min(1, q * _shade((math.cos(a), -0.2, math.sin(a)), 0.72, 0.4)) for q in (0.86, 0.94, 1.0))))
        for i in range(6):
            Model.tri(mi, ring[i], ring[(i + 1) % 6], tip)
    boxes = [[cx - W / 2 - 42, cz - 28, 84, 64], [cx + W / 2 + 42, cz - 28, 84, 64], [cx - 124, cz - 36, 64, 56], [cx + 124, cz - 40, 64, 56],
             [cx, cz - D - 6, W + 24, 30], [cx - W / 2 - 8, cz + 10, 14, 12], [cx + W / 2 + 9, cz + 11, 13, 11]]
    for m, n0 in zip((mk, md, mi), start):
        for i in range(n0, len(m["pos"])):
            x, y, z = m["pos"][i]
            m["pos"][i] = (wx + z, y, wz - x) if face_east else (wx + x, y, wz + z)
    return [[wx + bz, wz - bx, sz, sx] if face_east else [wx + bx, wz + bz, sx, sz] for bx, bz, sx, sz in boxes]


def grass_tufts(m, poly, seed, step, height, base, tip, blades=6, lean=0.35, skip=None):
    """tall grass of the Safari's own (round 9: the disc has no snowy or ashen grass): tufts of thin blades over a patch (its soft outline),
    `base` colour at the foot, `tip` at the top (frost white for the snow, grey ash for the hot rocks); both sides of a blade drawn"""
    rnd = random.Random(seed)
    xs, zs = [p[0] for p in poly], [p[1] for p in poly]
    x = min(xs)
    while x < max(xs):
        z = min(zs)
        while z < max(zs):
            px, pz = x + rnd.uniform(-step * 0.45, step * 0.45), z + rnd.uniform(-step * 0.45, step * 0.45)
            if _inside(poly, px, pz) and not (skip is not None and skip(px, pz)):
                for b in range(blades):
                    a = rnd.uniform(0, 2 * math.pi)
                    r0 = rnd.uniform(0.2, 1.8)
                    h = height * rnd.uniform(0.6, 1.15)
                    w = rnd.uniform(0.55, 0.85)
                    bx, bz = px + r0 * math.cos(a), pz + r0 * math.sin(a)
                    la = a + rnd.uniform(-0.6, 0.6)
                    tx, tz = bx + lean * h * math.cos(la), bz + lean * h * math.sin(la)
                    ca, sa = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
                    s = rnd.uniform(0.85, 1.1)
                    cb, ct = tuple(min(1, q * s) for q in base), tuple(min(1, q * s) for q in tip)
                    i0 = Model.vert(m, (bx - w * ca, 0.2, bz - w * sa), (0, 1), cb)
                    i1 = Model.vert(m, (bx + w * ca, 0.2, bz + w * sa), (1, 1), cb)
                    i2 = Model.vert(m, (tx, h, tz), (0.5, 0), ct)
                    Model.tri(m, i0, i1, i2), Model.tri(m, i0, i2, i1)
            z += step
        x += step
