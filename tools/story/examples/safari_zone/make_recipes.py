"""Writes the Safari Zone's room recipes and object files (rooms/*.json, objects/*.json) from the numbers below, and the layout block of
scripts/safari_zone.luau (the grass patches and their biomes), so the grass you see and the grass where battles start stay one list.
Run it after changing a number:  python -I make_recipes.py

The rooms (all built from pieces of the game's own rooms, read from the player's disc by the room tool):
  safari_plaza  outdoors, where the world map drops you: a sandstone plaza in front of the lobby building (Phenac's sandstone house)
  safari_gate      the lobby: desk (fee, balls, steps), the guide (rules), the records keeper (your catches); the back gate into the area
  safari_field     the Safari area: six biomes, each with its own ground, scenery, tall-grass look and Pokemon (scripts/safari_zone.luau)
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


FERN = ("esaba_B", 2, 2)
SHRUB = ("D2_out", 0, 51)
SAPLING = ("esaba_B", 5, 0)
CLUMP = ("esaba_B", 2, 28)
TREE = ("M3_out", 6, 92)
ROOTS = ("M3_out", 6, 143)
RIDGE = ("esaba_A", 3, 5)
ROCKS = ("esaba_A", 3, 6)
SPIRE = ("S2_out_1", 1, 138)
SPIRE2 = ("S2_out_1", 1, 140)
BOULDER = ("S2_out_1", 1, 41)
BOULDER2 = ("S2_out_1", 1, 131)
ARCH = ("S2_out_1", 1, 135)
PALMS = ("esaba_B", 4, 12)
POOL = ("esaba_B", 9, 1)
SHORE = ("esaba_B", 8, 0)
STALAG = ("esaba_C", 2, 4)
CAVEPOOL = ("esaba_C", 2, 2)
SKY = [{"from": "esaba_B", "model": 3, "joint": 0, "at": [0, -3081, 0], "collide": "none"},
       {"from": "esaba_B", "model": 4, "joint": 4, "at": [0, -70, 0], "collide": "none"},
       {"from": "esaba_B", "model": 4, "joint": 5, "at": [0, -2, 0], "collide": "none"}]

def piece(p, at, scale=1.0, turn=0, collide="none", height=None):
    d = {"from": p[0], "model": p[1], "joint": p[2], "at": at, "collide": collide}
    if scale != 1.0:
        d["scale"] = scale
    if turn:
        d["turn"] = turn
    if height:
        d["height"] = height
    return d







GK = 2.5
B1 = "M1_gym_B1"


def g(x, z):
    """a place of the basement (its own x, z) -> the garden's: mirrored, turned 90 degrees, GK times bigger, moved to the middle"""
    return [round(GK * (z - 10), 1), round(GK * x, 1)]



GARDEN_HIDE = [{"model": 0, "joint": 0}, {"model": 1, "joint": 38}] + [{"model": 1, "joint": j} for j in range(2, 9)] + \
              [{"model": 2, "joint": j} for j in (1, 2, 3)]
GARDEN_EXIT = [0, 352, 14]
GW, GH = 280, 355



B1_TREE = [(34, 0.2, -2.8, -0.3), (35, 0.6, 1.9, 9.9), (36, 1.7, 3.8, 3.2), (37, -0.6, 0.9, 6.3)]


def b1_trees(spots, scale, mirror=False, leaves_only=False, lift=0.0):
    """the basement's tree at each (x, z): one patch per joint, so a whole wood costs four models (leaves_only: only the two leaf joints, without joint 34
    = the leaning trunk and without joint 36 = its bark limbs with the flared collar; lift: the leaves raised by that many units times the scale)"""
    skip = (34, 36) if leaves_only else ()
    return [{"from": B1, "model": 1, "joint": j, "at": [[round(x + dx * scale, 1), round(z + dz * scale, 1), 0] for x, z in spots],
             "y": round((y + lift) * scale, 2), "scale": scale, "turn": 0} for j, dx, dz, y in B1_TREE if j not in skip]


def ring(x0, z0, x1, z1, step, out):
    """places every `step` along a rectangle's edges, `out` units outside it"""
    pts = []
    for x in range(int(x0), int(x1) + 1, step):
        pts += [(x, z0 - out), (x, z1 + out)]
    for z in range(int(z0) + step, int(z1), step):
        pts += [(x0 - out, z), (x1 + out, z)]
    return pts


def jit(pts, k, seed):
    """the same small offsets every time (no randomness: the room is identical on every PC)"""
    return [(round(x + ((i * 37 + seed) % 23 - 11) * k, 1), round(z + ((i * 53 + seed) % 19 - 9) * k, 1)) for i, (x, z) in enumerate(pts)]


B1_ROCK = ("M1_gym_B1", 1, 24)




G_PATCHES = [
    ("meadow_w", "meadow", [-65, -250, 5, -150], FERN, 12, 1.4),
    ("meadow_c", "meadow", [-35, -100, 40, -30], FERN, 12, 1.4),
    ("meadow_s", "meadow", [30, 60, 110, 120], FERN, 12, 1.4),
    ("forest_n", "forest", [-265, -335, -150, -200], FERN, 15, 1.9),
    ("forest_w", "forest", [-265, -190, -200, -130], FERN, 15, 1.9),
    ("lake_w", "lake", [-8, -305, 22, -232], CLUMP, 11, 1.7),
    ("lake_s", "lake", [40, 15, 230, 45], CLUMP, 13, 1.7),
    ("desert_w", "desert", [-250, 170, -150, 320], PALMS, 34, 0.55),

    ("rocks_e", "rocks", [-130, 130, -60, 240], FERN, 14, 1.5),
    ("hot_rocks", "volcano", [100, 186, 252, 252], None, 0, 0),
    ("lake_e", "lake", [240, -200, 266, -70], CLUMP, 13, 1.7),
]


HOT_ASH = [66, 156, 272, 262]
HOT_SPOTS = [(52, 190, 14), (90, 276, 12), (184, 282, 16), (268, 206, 11), (150, 140, 13), (250, 150, 10)]
HOT_LAVA = [(132, 202, 22, 14), (214, 220, 18, 12), (172, 241, 12, 8), (246, 182, 10, 7)]



HOT_STEAM = [(cx + dx * w * 0.35, 1.2, cz + dz * d * 0.3) for cx, cz, w, d in HOT_LAVA for dx, dz in (((-1, -1), (1, 1)) if w >= 18 else ((0, 0),))]
G_GROTTO = [-40, 0, 34]
G_PATHS = [[-14, 60, 14, GH]]









POND_BANK_E, POND_BANK_END = 232, -210
POND_SHORE_SW = [(49.9, -351), (37.1, -310.1), (52.9, -294.8), (24.1, -263.3), (26.2, -216.1), (6.9, -187.2), (11.9, -144.2),
                 (32.7, -113.6), (65.2, -101.3), (77.7, -88.8), (87.7, -62.2), (114.2, -42.2), (120, -41.2), (167.3, -32.8), (192.8, -43.5)]
POND_WATER = POND_SHORE_SW + [(POND_BANK_E, -50), (POND_BANK_E, -351)]
POND_Y = -3
G_ROAM_ONLY = [("lawn_path", "meadow", [-50, 130, 50, 250]), ("lawn_gate", "meadow", [150, 60, 240, 120])]
POND_CUT_X = 120


def _orient_like_rect(pts):
    """the lawn rectangles' corner order (x0,z0),(x0,z1),(x1,z1),(x1,z0): the same turning for these outlines"""
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a < 0 else pts[::-1]


def lawn_round_pond():
    """the garden's lawn (0.6 below the ground) without the pond: two outlines, west and east of POND_CUT_X"""
    sw = POND_SHORE_SW
    k = sw.index((POND_CUT_X, -41.2))
    west = [(-GW + 4, -GH + 4), (-GW + 4, GH - 4), (POND_CUT_X, GH - 4)] + sw[k::-1]
    east = [(POND_BANK_E, -GH + 4), (POND_BANK_E, -50)] + sw[:k - 1:-1] + [(POND_CUT_X, GH - 4), (GW - 4, GH - 4), (GW - 4, -GH + 4)]
    return [_orient_like_rect(west), _orient_like_rect(east)]


def pond_walls():
    """the east bank's collision: the water's edge (both sides stop the hero), the bank's north end, the garden's edge behind the bank"""
    pts = [POND_SHORE_SW[-1], (POND_BANK_E, -50), (POND_BANK_E, POND_BANK_END), (275, POND_BANK_END), (275, -62.2)]
    lines = [[a[0], a[1], b[0], b[1]] for a, b in zip(pts, pts[1:])] + [[45, -351, 276, -351]]
    return [{"line": l, "y": -2, "height": 30, "flip": f} for l in lines for f in (False, True)]


def rough_blob(box, seed, n=40, rough=1.0):
    """like blob, but with a ragged edge (more and stronger waves): ground patches that should not read as a drawn shape"""
    import math as m
    cx, cz, rx, rz = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, abs(box[2] - box[0]) / 2, abs(box[3] - box[1]) / 2
    pts = []
    for i in range(n):
        a = 2 * m.pi * i / n
        r = 0.80 + rough * (0.11 * m.sin(3 * a + seed * 1.3) + 0.07 * m.sin(5 * a + seed * 2.1) + 0.05 * m.sin(9 * a + seed * 0.7) +
                            0.035 * m.sin(14 * a + seed * 1.9))
        pts.append([round(cx + rx * r * m.cos(a), 1), round(cz + rz * r * m.sin(a), 1)])
    return pts


def blob(box, seed, n=22):
    """a soft, uneven round shape filling most of a box [x0, z0, x1, z1] (the same every time: it depends on the seed only)"""
    import math as m
    cx, cz, rx, rz = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, abs(box[2] - box[0]) / 2, abs(box[3] - box[1]) / 2
    pts = []
    for i in range(n):
        a = 2 * m.pi * i / n
        r = 0.82 + 0.10 * m.sin(3 * a + seed * 1.3) + 0.08 * m.sin(5 * a + seed * 2.1)
        pts.append([round(cx + rx * r * m.cos(a), 1), round(cz + rz * r * m.sin(a), 1)])
    return pts





TRAILS = [

    [(0, 440), (2, 380), (-8, 290), (-22, 220), (-28, 150), (-22, 100), (-5, 70), (6, 50), (-12, 15), (-42, -22), (-62, -60), (-73, -120),
     (-84, -190), (-92, -260), (-90, -360)],

    [(-5, 72), (-45, 80), (-85, 74), (-125, 78), (-150, 74)],

    [(-5, 75), (35, 110), (85, 135), (145, 146), (205, 142), (290, 150)],
]


L_ASHEDGE, L_SPOT, L_ASH, L_VERGE, L_TRAIL, L_LAVARIM, L_LAVA = 0.4, 0.55, 0.7, 0.3, 0.7, 1.0, 1.3



TRAIL_STEP = 0.12
TRAIL_W = 20


def _spline(pts, step=9.0):
    """a smooth line through the points (Catmull-Rom), about `step` units between samples"""
    import math as m
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(1, int(m.dist(p1, p2) / step))
        for k in range(n):
            s = k / n
            out.append(tuple(0.5 * (2 * p1[c] + (-p0[c] + p2[c]) * s + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * s * s +
                                    (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * s * s * s) for c in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


def verge_faces(line, width, y, surface, seed, edge):
    """(round 12) the trail's darker border as two strips BESIDE the trail (from its half width to `edge` more), not a wider piece under it: no two faces share
    a place at different heights, so nothing can flicker"""
    import math as m
    c = _spline(line)
    Li, Lo, Ri, Ro = [], [], [], []
    for i, (x, z) in enumerate(c):
        a, b = c[max(0, i - 1)], c[min(len(c) - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        l = m.hypot(dx, dz) or 1
        nx, nz = -dz / l, dx / l
        w = width / 2 * (1 + 0.12 * m.sin(i * 0.9 + seed) + 0.08 * m.sin(i * 2.3 + seed * 3))
        Li.append([round(x + nx * w, 1), y, round(z + nz * w, 1)])
        Lo.append([round(x + nx * (w + edge), 1), y, round(z + nz * (w + edge), 1)])
        Ri.append([round(x - nx * w, 1), y, round(z - nz * w, 1)])
        Ro.append([round(x - nx * (w + edge), 1), y, round(z - nz * (w + edge), 1)])
    fs = []
    for s in range(0, len(c) - 1, 29):
        e = min(len(c), s + 30)
        fs.append(face(surface, Lo[s:e] + Li[s:e][::-1], u=[1, 0, 0], out=[0, 1, 0], shade=1.0))
        fs.append(face(surface, Ri[s:e] + Ro[s:e][::-1], u=[1, 0, 0], out=[0, 1, 0], shade=1.0))
    return fs


def trail_faces(line, width, y, surface, seed, edge=0.0):
    """a winding path along `line` as flat faces (at most 30 samples each, overlapping by one), its width wavering a little"""
    import math as m
    c = _spline(line)
    L, R = [], []
    for i, (x, z) in enumerate(c):
        a, b = c[max(0, i - 1)], c[min(len(c) - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        l = m.hypot(dx, dz) or 1
        nx, nz = -dz / l, dx / l
        w = width / 2 * (1 + 0.12 * m.sin(i * 0.9 + seed) + 0.08 * m.sin(i * 2.3 + seed * 3)) + edge
        L.append([round(x + nx * w, 1), y, round(z + nz * w, 1)])
        R.append([round(x - nx * w, 1), y, round(z - nz * w, 1)])
    fs = []
    for s in range(0, len(c) - 1, 29):
        e = min(len(c), s + 30)
        pts = L[s:e] + R[s:e][::-1]
        fs.append(face(surface, pts, u=[1, 0, 0], out=[0, 1, 0], shade=1.0))
    return fs





GROUND_PATCHES = {
    "1": [("lawn", [-170, 70, -40, 160], 41), ("sand", [-190, -150, -90, -50], 42), ("lawn", [20, 160, 120, 250], 44)],
}
GROUND_PATCHES["2"] = GROUND_PATCHES["1"] + [("earth", [-150, -300, -60, -230], 45), ("sand", [180, 40, 270, 120], 46),
                                             ("lawn", [-260, 240, -170, 330], 47), ("sand", [-40, 230, 50, 300], 48)]
GROUND_OPTION = os.environ.get("SAFARI_GROUND", "")


CLUMP_ROCKS = [(-262, 70, 2.4, 30), (-250, 84, 1.6, 200), (-258, 150, 2.8, 110), (-262, 236, 2.2, 300), (-248, 250, 1.5, 60), (-236, 304, 2.6, 150),
               (-150, 312, 2.0, 20), (-162, 300, 1.4, 250), (112, 306, 2.5, 80), (196, 312, 2.0, 180), (250, 300, 2.7, 330), (262, 236, 1.8, 40),
               (258, 40, 2.4, 140), (244, 54, 1.5, 290)]
CLUMP_TREES = [(-268, 112), (-262, 196), (-120, 318), (92, 318), (150, 322), (226, 318), (268, 70), (264, 222)]
WAYOUT_POST = 21
WAYOUT_HUT_AT = (-56, 316)



RIDGE_TIP_ROCKS = [(-118, -86, 3.4, 40), (-130, -74, 2.8, 200), (-141, -64, 2.6, 300)]


RIDGE_BOULDERS = [(-292, 36, 3.4, 20), (-270, 24, 3.0, 100), (-247, 12, 3.3, 200), (-224, 0, 3.1, 300), (-199, -12, 3.5, 40), (-176, -26, 3.0, 140),
                  (-154, -40, 3.3, 240), (-146, -62, 3.1, 330), (-143, -86, 3.4, 60)]
RAMP_ROCKS = [(-55, 9, 2.6, 20), (-78, 4, 3.0, 140), (-102, 12, 2.8, 260), (-124, 6, 3.2, 80)]


def cbox(x, z, sx, sz=None, h=30):
    """(round 9) a collision box round a thing that stands: the hero stops at it instead of walking through"""
    return {"cx": round(x, 1), "cz": round(z, 1), "sx": round(sx, 1), "sz": round(sz if sz is not None else sx, 1), "y": 0, "height": h}


def tree_box(x, z, scale):

    return cbox(x + 0.4 * scale, z - 2.6 * scale, 8.5 * scale)





RIDGE_FOOT = [(-292, 42), (-250, 20), (-210, 0), (-175, -20), (-150, -35), (-143, -75)]


def ridge_walls():
    return [{"line": [a[0], a[1], b[0], b[1]], "y": -2, "height": 130, "flip": f} for a, b in zip(RIDGE_FOOT, RIDGE_FOOT[1:]) for f in (False, True)]


def garden_collision():
    out = [tree_box(x, z, 1.7) for x, z in CLUMP_TREES]
    out += [cbox(x, z, 8.5 * s) for x, z, s, tr in CLUMP_ROCKS]
    out += [cbox(x, z, 8.5 * s) for x, z, s, tr in RIDGE_TIP_ROCKS]
    out += [cbox(x, z, 8.5 * s) for x, z, s, tr in RIDGE_BOULDERS]
    return out


def scout_entrances(var="SAFARI_SCOUT"):
    """test only: SAFARI_SCOUT=<json file> = a list of [x, z, angle]: more entrances (5 up) of the garden, to warp to any spot for pictures"""
    f = os.environ.get(var)
    if not f:
        return []
    return [{"x": x, "y": 0, "z": z, "angle": a} for x, z, a in json.load(open(f))]


def garden():
    global WAYOUT_HUT
    WAYOUT_HUT = hut(WAYOUT_HUT_AT[0], WAYOUT_HUT_AT[1], 15, 13, 15, sides=12, door=90, door_w=8, door_h=11)
    trees_out =jit(ring(-GW, -GH, GW, GH, 46, 34), 1.2, 3)
    trees_out2 = jit(ring(-GW, -GH, GW, GH, 70, 90), 1.5, 7)


    gap = lambda pts: [(x, z) for x, z in pts if not (z > 0 and abs(x) < 55) and not (x > 0 and abs(z - GARDEN_GATE[1]) < 60)]
    trees_out, trees_out2 = gap(trees_out), gap(trees_out2)
    return {
        "format": "xd-room", "version": 1, "name": "safari_field",
        "comment": "The Safari area: the Pre Gym's basement garden made 2.5 times bigger, mirrored and turned, under a sky; a rock ridge with a "
                   "cave mouth, a sandy part, the pond, the dirt with its rocks, lawn and woods. Made by make_recipes.py.",
        "base": B1,
        "base_transform": {"mirror": True, "scale": GK, "turn": 90, "at": [-GK * 10, 0, 0]},
        "hide": GARDEN_HIDE,




        "solids": {"surfaces": {"grass": {"from": "M3_out", "model": 6, "joint": 117, "size": [120, 120], "color": [118, 148, 100]},


                                "trail": {"from": "esaba_A", "model": 3, "joint": 1, "mesh": 0, "size": [80, 80]},
                                "verge": {"from": "esaba_A", "model": 3, "joint": 1, "mesh": 0, "size": [80, 80], "color": [165, 150, 125]},
                                "ash": {"from": "esaba_A", "model": 3, "joint": 5, "mesh": 0, "size": [70, 70], "color": [150, 128, 118]},
                                "ashedge": {"from": "esaba_A", "model": 3, "joint": 5, "mesh": 0, "size": [70, 70], "color": [190, 160, 130]},
                                "lava": {"from": "D6_out_foot", "model": 2, "joint": 69, "mesh": 0, "size": [30, 30]},
                                "lavarim": {"from": "esaba_A", "model": 3, "joint": 5, "mesh": 0, "size": [40, 40], "color": [70, 52, 46]},
                                **{k: SOLID_SURFACES[k] for k in ("thatch", "wood", "beam", "dark")},
                                **({"lawn": {"from": "M3_out", "model": 6, "joint": 117, "size": [60, 60], "color": [160, 200, 110]},
                                    "sand": {"from": "esaba_B", "model": 2, "joint": 30, "mesh": 1, "uv": [0.0, 0.0, 1.0, 1.0], "size": [30, 30],
                                             "color": [222, 190, 128]},
                                    "earth": {"from": "esaba_A", "model": 3, "joint": 1, "mesh": 0, "size": [80, 80], "color": [150, 128, 100]}}
                                   if GROUND_OPTION else {})},
                   "faces": [{"surface": "grass", "points": [[x0, -0.6, z0], [x0, -0.6, z1], [x1, -0.6, z1], [x1, -0.6, z0]], "u": [1, 0, 0]}
                             for x0, z0, x1, z1 in ((-1500, -1500, 1500, -GH + 4), (-1500, GH - 4, 1500, 1500),
                                                    (-1500, -GH + 4, -GW + 4, GH - 4), (GW - 4, -GH + 4, 1500, GH - 4),
                                                    )] +
                            [{"surface": "grass", "points": [[x, -0.6, z] for x, z in poly], "u": [1, 0, 0]} for poly in lawn_round_pond()] +
                            [face(s, [[x, 0.1, z] for x, z in blob(box, seed, 28)], u=[1, 0, 0], out=[0, 1, 0], shade=1.0)
                             for s, box, seed in GROUND_PATCHES.get(GROUND_OPTION, [])] +


                            [face("ashedge", [[x, L_ASHEDGE, z] for x, z in rough_blob([HOT_ASH[0] - 22, HOT_ASH[1] - 16, HOT_ASH[2] + 22, HOT_ASH[3] + 16], 8, 44)],
                                  u=[1, 0, 0], out=[0, 1, 0], shade=1.0)] +
                            [face("ash", [[x, L_ASH, z] for x, z in rough_blob(HOT_ASH, 9, 44)], u=[1, 0, 0], out=[0, 1, 0], shade=1.0)] +
                            [face("ashedge", [[x, L_SPOT, z] for x, z in rough_blob([cx - r, cz - r * 0.7, cx + r, cz + r * 0.7], 30 + k, 18)], u=[1, 0, 0], out=[0, 1, 0],
                                  shade=1.0) for k, (cx, cz, r) in enumerate(HOT_SPOTS)] +
                            [face("lavarim", [[x, L_LAVARIM, z] for x, z in blob([cx - w - 4, cz - d - 3, cx + w + 4, cz + d + 3], 20 + k, 18)], u=[1, 0, 0],
                                  out=[0, 1, 0], shade=1.0) for k, (cx, cz, w, d) in enumerate(HOT_LAVA)] +
                            [face("lava", [[x, L_LAVA, z] for x, z in blob([cx - w, cz - d, cx + w, cz + d], 30 + k, 18)], u=[1, 0, 0], out=[0, 1, 0],
                                  shade=1.0) for k, (cx, cz, w, d) in enumerate(HOT_LAVA)] +
                            WAYOUT_HUT + [f for x in (-WAYOUT_POST, WAYOUT_POST) for f in box_faces("beam", x - 2, 0, GH - 18, x + 2, 17, GH - 14)] +
                            [f for z in (GARDEN_GATE[1] - 21, GARDEN_GATE[1] + 21) for f in box_faces("beam", GW - 16, 0, z - 2, GW - 12, 17, z + 2)] +
                            [f for i, tr in enumerate(TRAILS) for f in trail_faces(tr, TRAIL_W, L_VERGE + 0.03 * i, "verge", i + 1, 3.0)] +
                            [f for i, tr in enumerate(TRAILS) for f in trail_faces(tr, TRAIL_W, L_TRAIL + TRAIL_STEP * i, "trail", i + 1)]},
        "pieces": SKY[:2] + [


            *[piece(B1_ROCK, [x, 0, z], sc, tr) for x, z, sc, tr in RIDGE_BOULDERS]] +

            [{"gltf": "parts/ball.glb", "at": [x, 17 - 4.2 * 1.3, GH - 16], "scale": 1.3, "collide": "none"} for x in (-WAYOUT_POST, WAYOUT_POST)] +
            [{"gltf": "parts/ball.glb", "at": [GW - 14, 17 - 4.2 * 1.3, z], "scale": 1.3, "collide": "none"} for z in (GARDEN_GATE[1] - 21, GARDEN_GATE[1] + 21)] +


            [piece(B1_ROCK, [x, 0, z], s, tr) for x, z, s, tr in RAMP_ROCKS] +
            [piece(B1_ROCK, [x, 0, z], s, tr) for x, z, s, tr in RIDGE_TIP_ROCKS] +

            [piece(B1_ROCK, [x, 0, z], s, tr) for x, z, s, tr in CLUMP_ROCKS] +
            [{"gltf": "parts/ashgrass.glb", "at": [0, 0, 0], "collide": "none"}],


        "patches": [{"from": pl[0], "model": pl[1], "joint": pl[2], "outline": blob(box, i + 1), "spacing": sp, "jitter": 0.5, "scale": sc,
                     "scale_jitter": 0.2, "seed": i + 1, "y": (0.4 if pl == CLUMP else 0)} for i, (name, part, box, pl, sp, sc) in enumerate(G_PATCHES) if pl is not None] + b1_trees(trees_out, 2.2) + b1_trees(trees_out2, 2.8) +
                   b1_trees(CLUMP_TREES, 1.7),

        "walls": {"boxes": [{"cx": WAYOUT_HUT_AT[0], "cz": WAYOUT_HUT_AT[1], "sx": 32, "sz": 32, "y": 0, "height": 30}] +
                           [{"cx": x, "cz": GH - 16, "sx": 4, "sz": 4, "y": 0, "height": 20} for x in (-WAYOUT_POST, WAYOUT_POST)] +
                           [{"cx": GW - 14, "cz": z, "sx": 4, "sz": 4, "y": 0, "height": 20} for z in (GARDEN_GATE[1] - 21, GARDEN_GATE[1] + 21)] +
                           [{"cx": cx, "cz": cz, "sx": 2 * w + 2, "sz": 2 * d + 2, "y": 0, "height": 12} for cx, cz, w, d in HOT_LAVA] +
                           garden_collision() + [cbox(x, z, 8.5 * sc) for x, z, sc, tr in RAMP_ROCKS],


                  "add": pond_walls(),
                  "remove": [{"area": [-135, -30, -30, 25]}, {"area": [-300, -100, -100, 90]},
                             {"area": [190, -64, 277, -10]}]},
        "entrances": [{"x": 0, "y": 0, "z": GH - 110, "angle": 180}, {"x": 0, "y": 0, "z": 0, "angle": 180},
                      {"x": 0, "y": 0, "z": GH - 45, "angle": 0},
                      {"x": GARDEN_GATE[0] - 40, "y": 0, "z": GARDEN_GATE[1], "angle": 270},
                      {"x": 180, "y": 0, "z": 272, "angle": 180}] + scout_entrances(),

        "camera": [{"kind": 0, "x": 0, "y": 0, "z": 0, "radius": 3000, "distance": 110, "height": 130, "fov": 42}],
        "effects": [{"bank": "M2_out", "id": 0, "at": [round(x, 1), y, round(z, 1)]} for x, y, z in HOT_STEAM],
    }



ENTRANCE_LOOK = {"like": "M1_out", "name": "SAFARI ZONE", "text": "SAFARI ZONE\nCatch rare Pokemon in meadows,\nwoods, lakes, rocks and desert.",
                 "offset": [-74, 0, -56], "flag": "@safari_open", "marker": {"like": "M1_out", "model": "marker/safari.glb"},
                 "picture": {"camera": {"eye": [0, 60, 70], "at": [0, 18, -60], "fov": 55}}}



import math

SUN = (-0.45, 0.8, 0.4)


def _norm(v):
    l = math.sqrt(sum(c * c for c in v)) or 1
    return [c / l for c in v]


def face(surface, pts, u=None, out=None, shade=None):
    """one flat face; `out` = a direction it must face (its corners are turned round if they face the other way); shade from the sun"""
    n = [0.0, 0.0, 0.0]
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
    if out is not None and sum(n[k] * out[k] for k in range(3)) < 0:
        pts = pts[::-1]
        n = [-c for c in n]
    n = _norm(n)
    if shade is None:
        s = _norm(SUN)
        shade = 0.72 + 0.4 * max(0.0, sum(n[k] * s[k] for k in range(3)))
    f = {"surface": surface, "points": [[round(c, 2) for c in p] for p in pts], "shade": round(shade, 3)}
    if u is not None:
        f["u"] = [round(c, 3) for c in u]
    return f


def hut(cx, cz, r, wall_h, roof_h, y=0.0, sides=12, door=None, door_w=9, door_h=13, wall="wood", roof="thatch", frame="beam"):
    """a round hut: walls of `sides` panels, a two-tier thatched roof with an overhang, a door (angle in degrees: 0 = facing south)"""
    fs = []
    ang = [2 * math.pi * (i + 0.5) / sides for i in range(sides)]
    P = lambda a, rad, h: [cx + rad * math.sin(a), y + h, cz + rad * math.cos(a)]
    for i in range(sides):
        a, b = ang[i], ang[(i + 1) % sides]
        m = (a + b) / 2 if b > a else (a + b + 2 * math.pi) / 2
        outv = [math.sin(m), 0, math.cos(m)]
        tang = [math.cos(m), 0, -math.sin(m)]
        fs.append(face(wall, [P(a, r, 0), P(b, r, 0), P(b, r, wall_h), P(a, r, wall_h)], u=tang, out=outv))


        da, ro = 0.7 / r, 1.0
        fs.append(face(frame, [P(a - da, r + ro, 0), P(a + da, r + ro, 0), P(a + da, r + ro, wall_h), P(a - da, r + ro, wall_h)],
                       u=[0, 1, 0], out=[math.sin(a), 0, math.cos(a)]))
        for sg in (-1, 1):
            ta = [sg * math.cos(a), 0, -sg * math.sin(a)]
            fs.append(face(frame, [P(a + sg * da, r - 0.2, 0), P(a + sg * da, r + ro, 0), P(a + sg * da, r + ro, wall_h), P(a + sg * da, r - 0.2, wall_h)],
                           u=[0, 1, 0], out=ta))

    r1, h1, r2, h2 = r * 1.32, wall_h - 2.5, r * 0.78, wall_h + roof_h * 0.45
    top = [cx, y + wall_h + roof_h, cz]
    for i in range(sides):
        a, b = ang[i], ang[(i + 1) % sides]
        m = (a + b) / 2 if b > a else (a + b + 2 * math.pi) / 2
        outv = [math.sin(m), 0.6, math.cos(m)]
        tang = [math.cos(m), 0, -math.sin(m)]
        fs.append(face(roof, [P(a, r1, h1 - y + y), P(b, r1, h1), P(b, r2, h2), P(a, r2, h2)], u=tang, out=outv))
        fs.append(face(roof, [P(a, r2 * 1.04, h2 - 0.6), P(b, r2 * 1.04, h2 - 0.6), top], u=tang, out=outv))

        fs.append(face(roof, [P(a, r1, h1), P(b, r1, h1), P(b, r, wall_h), P(a, r, wall_h)], u=tang, out=[0, -1, 0], shade=0.45))
    if door is not None:
        a = math.radians(door)
        o = [math.sin(a), 0, math.cos(a)]
        t = [math.cos(a), 0, -math.sin(a)]
        d = r * math.cos(math.pi / sides) + 0.3
        c = [cx + o[0] * d, y, cz + o[2] * d]
        q = lambda s, h: [c[0] + t[0] * s, c[1] + h, c[2] + t[2] * s]
        fs.append(face("dark", [q(-door_w / 2, 0), q(door_w / 2, 0), q(door_w / 2, door_h), q(-door_w / 2, door_h)], u=t, out=o, shade=1))
        for s0, s1 in ((-door_w / 2 - 1.2, -door_w / 2), (door_w / 2, door_w / 2 + 1.2)):
            fs.append(face(frame, [q(s0, 0), q(s1, 0), q(s1, door_h + 1.2), q(s0, door_h + 1.2)], u=[0, 1, 0], out=o))
        fs.append(face(frame, [q(-door_w / 2 - 1.2, door_h), q(door_w / 2 + 1.2, door_h), q(door_w / 2 + 1.2, door_h + 1.2), q(-door_w / 2 - 1.2, door_h + 1.2)],
                       u=t, out=o))
    return fs


def box_faces(surface, x0, y0, z0, x1, y1, z1, top=None, sides=True):
    """a box: its top (surface `top` or the same) and four sides"""
    fs = [face(top or surface, [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]], u=[1, 0, 0], out=[0, 1, 0])]
    if sides:
        fs += [face(surface, [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], u=[1, 0, 0], out=[0, 0, 1]),
               face(surface, [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0]], u=[1, 0, 0], out=[0, 0, -1]),
               face(surface, [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], u=[0, 0, 1], out=[-1, 0, 0]),
               face(surface, [[x1, y0, z0], [x1, y0, z1], [x1, y1, z1], [x1, y1, z0]], u=[0, 0, 1], out=[1, 0, 0])]
    return fs


def steps(surface, x0, x1, z_from, z_to, y_from, y_to, n):
    """a straight stair of n steps from (z_from, y_from) to (z_to, y_to), x0..x1 wide: treads and risers"""
    fs = []
    dz, dy = (z_to - z_from) / n, (y_to - y_from) / n
    for i in range(n):
        z, yb = z_from + dz * i, y_from + dy * i
        fs.append(face(surface, [[x0, yb, z], [x1, yb, z], [x1, yb + dy, z], [x0, yb + dy, z]], u=[1, 0, 0], out=[0, 0, -math.copysign(1, dz)]))
        fs.append(face(surface, [[x0, yb + dy, z], [x1, yb + dy, z], [x1, yb + dy, z + dz], [x0, yb + dy, z + dz]], u=[1, 0, 0], out=[0, 1, 0]))
    return fs



SOLID_SURFACES = {


    "thatch": {"from": "M3_out", "model": 6, "joint": 91, "size": [12, 18], "color": [235, 200, 130]},
    "wood": {"from": "M3_out", "model": 6, "joint": 33, "size": [12, 16], "color": [170, 130, 90]},
    "plank": {"from": "M3_houseA_1F", "model": 1, "joint": 3, "size": [12, 12]},
    "beam": {"from": "M3_houseA_1F", "model": 1, "joint": 3, "size": [4, 12], "color": [120, 90, 60]},
    "dark": {"from": "M3_houseA_1F", "model": 1, "joint": 3, "size": [12, 12], "color": [40, 30, 22]},
    "stone": {"from": "D2_pc_1F", "model": 2, "joint": 3, "uv": [0.0, 0.0, 0.25, 0.25], "size": [12, 12]},
}







W2 = "safari_wilds"
WILDS_ENTRANCE = (760, 0)
WILDS_EXIT = [850, 0, 18]
WILDS_BOUND = [-500, -760, 1000, 760]







BIG_ROCKS = ((760, 300, 3.2, 120),)
SHRINE_AT = (500, 490)
ICE_AT = (470, -440)
GARDEN_GATE = [268, 150, 16]










import sys
import random
sys.path.insert(0, HERE)
import safari_parts as sp
from arena_boxes import ARENA_BOXES

SHRINE_AT = (640, 440)
POND_AT = (650, -420)
POND2_AT = (-170, -610)
MOUTH_AT = (660, -690)
ICE_AT = POND_AT


def _rough_line(pts, step, amp, seed):
    """a polygon's corners with more corners between them, each pushed out or in a little (a ragged, natural edge)"""
    out = []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n = max(1, int(math.dist(a, b) / step))
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1
        nx, nz = -dz / L, dx / L
        for k in range(n):
            s = k / n
            w = amp * (0.6 * math.sin((i * 7 + k) * 1.7 + seed) + 0.4 * math.sin((i * 3 + k) * 3.1 + seed * 2.3)) if 0 < k or True else 0
            out.append([round(a[0] + dx * s + nx * w, 1), round(a[1] + dz * s + nz * w, 1)])
    return out




BAND_INNER = [(1120, -130), (760, -118), (560, -112), (430, -150), (360, -260), (270, -380), (130, -445), (-40, -470), (-220, -455),
              (-380, -420), (-620, -410)]


def band_poly(inset, seed, south=False, far=False):
    pts = []
    for x, z in BAND_INNER:
        if x > 430:
            z -= inset
        else:
            r = math.hypot(x, z)
            x, z = x * (r + inset) / r, z * (r + inset) / r
        pts.append((x, z))
    pts += [(-1150, -1700), (1500, -1700)] if far else [(-620, -900), (1120, -900)]
    poly = _rough_line(pts, 26, 9, seed)
    return [[x, -z] for x, z in poly][::-1] if south else poly


ICE_POLY = band_poly(0, 3, far=True)
GROVE_POLY = band_poly(0, 8, south=True, far=True)


def big_faces(surface, poly, y):
    """a big flat polygon as faces of at most 64 corners (a face's limit): cut into squares"""
    out = []
    def cut(x0, z0, x1, z1):
        piece = sp._clip_rect(poly, x0, z0, x1, z1)
        if len(piece) < 3 or abs(sp._area2(piece)) < 1:
            return
        if len(piece) > 60:
            xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
            for q in ((x0, z0, xm, zm), (xm, z0, x1, zm), (x0, zm, xm, z1), (xm, zm, x1, z1)):
                cut(*q)
            return
        out.append(face(surface, [[round(x, 1), y, round(z, 1)] for x, z in piece], u=[1, 0, 0], out=[0, 1, 0], shade=1.0))
    xs, zs = [p[0] for p in poly], [p[1] for p in poly]
    X0, Z0 = math.floor(min(xs) / 300) * 300, math.floor(min(zs) / 300) * 300
    for gx in range(int(X0), int(max(xs)) + 1, 300):
        for gz in range(int(Z0), int(max(zs)) + 1, 300):
            cut(gx, gz, gx + 300, gz + 300)
    return out


ROAM_ONLY = [("ruins_arena", "ruins", [-110, -110, 200, 110])]
W_PATCHES = [
    ("ruins_ring_n", "ruins", [-60, -300, 120, -230], FERN, 15, 1.4),
    ("ruins_ring_s", "ruins", [-60, 230, 120, 300], FERN, 15, 1.4),
    ("ruins_avenue_s", "ruins", [420, 40, 640, 85], FERN, 15, 1.4),
    ("ruins_avenue_n", "ruins", [380, -85, 600, -40], FERN, 15, 1.4),
    ("shrine_nw", "shrine", [420, 260, 560, 380], FERN, 19, 1.6),
    ("shrine_ne", "shrine", [740, 250, 900, 380], FERN, 19, 1.6),
    ("shrine_sw", "shrine", [440, 520, 580, 680], FERN, 19, 1.6),
    ("shrine_se", "shrine", [720, 520, 900, 690], FERN, 19, 1.6),
    ("shrine_w", "shrine", [-260, 520, -60, 680], FERN, 19, 1.6),
    ("ice_s", "ice", [400, -320, 560, -180], None, 0, 0),
    ("ice_e", "ice", [780, -560, 950, -300], None, 0, 0),
    ("ice_n", "ice", [400, -680, 540, -540], None, 0, 0),
    ("ice_w", "ice", [-280, -700, -60, -540], None, 0, 0),
]


C_PATCHES = [("icecave_n", "icecave", [-55, -62, 52, 10], None, 0, 0), ("icecave_s", "icecave", [-58, 10, 50, 58], None, 0, 0)]

RELIC_TRUNK = ("M3_shrine_1F", 0, 19)
RELIC_SLAB = ("M3_shrine_1F", 0, 30)
RELIC_IVY = ("M3_shrine_1F", 0, 211)
MOSS_BLOCK = ("M3_out", 6, 18)
PALMS_ONE = ("esaba_B", 4, 12)
SPIRES = ("D7_out", 0, 15)
OUTCROPS = [(930, 160, 0.13, 30), (-460, 260, 0.16, 100), (-460, -250, 0.16, 300), (960, -150, 0.12, 200)]
SHRINE_STYLE = os.environ.get("SAFARI_SHRINE", "house")



SAND_EDGE = (0.95, 0.84, 0.62)
SNOW_GRASS = ((0.42, 0.56, 0.52), (0.96, 0.98, 1.0))
ASH_GRASS = ((0.22, 0.18, 0.16), (0.72, 0.7, 0.68))
SHRINE_BOXES = []
PINES, SPIRE_SPOTS = [], []
MOUTH_BOXES = []


def _snow_colour(seed):
    n = sp.TileNoise(1024, seed, (2, 4, 8, 16), (1.0, 0.8, 0.5, 0.25))
    def c(x, z):
        v = (n(x % 1024, z % 1024) - 0.5) * 2.0
        return (0.82 + 0.36 * v, 0.87 + 0.28 * v, 0.96 + 0.12 * v)
    return c


GROVE_LEAF_LIFT = 4.0
GROVE_TRUNK = (1.6, 1.05, 17.0)


def tree_spots():
    """the grove's trees: a ring west of the shrine (the camera looks west: never east of it), woods along the grove's west and south, and edge trees
    round the walkable sand where it is not ice: (ring_trees, grove_woods, edge_trees)"""
    sx, sz = SHRINE_AT
    x0, z0, x1, z1 = WILDS_BOUND
    ring_trees = jit([(sx + 175 * math.cos(a), sz + 150 * math.sin(a)) for a in [math.radians(d) for d in range(100, 290, 21)]], 1.6, 11)
    grove_woods = jit([(x, 735 + ((x * 13) % 31) - 15) for x in range(-520, 1000, 62)] + [(-540 + ((z * 7) % 23), z) for z in range(470, 760, 60)] +
                      [(380, 560), (330, 640), (250, 520), (120, 600), (60, 520), (-80, 470), (-200, 520), (-330, 600), (-420, 500),
                       (470, 690), (560, 720)], 1.4, 21)
    edge_trees = jit([(x1 + 40, z) for z in range(110, z1 + 1, 75)] + [(x0 - 40, z) for z in range(-380, 400, 75)], 1.8, 5)
    return ring_trees, grove_woods, edge_trees


def grove_trunk_model(spots_scales):
    """(round 18, a tester's note 12: the grove's trees leaned and seemed to float: the basement tree's own trunk and limbs lean about 16 degrees) upright trunks of
    our own under the tree's leaf layers: a tapered post of the wood picture where the old trunk stood (2.6 units times the scale north of the foot)"""
    m = sp.Model()
    mesh = m.mesh(sp.wood_picture())
    for spots, s in spots_scales:
        for x, z in spots:
            sp.column(mesh, round(x + 0.4 * s, 1), round(z - 2.6 * s, 1), GROVE_TRUNK[0] * s, 0.0, GROVE_TRUNK[2] * s, (0.86, 0.74, 0.64), sides=9, tile=14.0, cap=False, r_top=GROVE_TRUNK[1] * s)
    return m


def far_parts():
    """the far side's own models: {file name: Model}"""
    snow, ice, pond = sp.snow_picture(), sp.ice_picture(), sp.pond_picture()
    foliage = sp.foliage_picture()
    out = {}


    for name, x0, x1 in (("snow_e", 640, 1600), ("snow_m", 180, 640), ("snow_w", -1200, 180)):
        poly = sp._clip_rect(ICE_POLY, x0, -830, x1, 0)
        m = sp.Model()
        sp.ground(m, snow, poly, 0.9, 64, 26, _snow_colour(5), edge_colour=SAND_EDGE, fade=70, fade_poly=ICE_POLY)
        out[name] = m
    m = sp.Model()
    sp.ground(m, snow, sp._clip_rect(ICE_POLY, -1200, -1800, 1600, -830), 0.9, 64, 110, _snow_colour(5), edge_colour=SAND_EDGE, fade=70,
              fade_poly=ICE_POLY)
    out["snow_far"] = m

    m = sp.Model()
    rnd = random.Random(31)
    for k in range(70):
        i = rnd.randrange(len(ICE_POLY))
        x, z = ICE_POLY[i]
        if x > 1000 or x < -560 or z < -780:
            continue
        cx, cz = x + rnd.uniform(-10, 40) * (1 if z > -300 else 0.5), z + rnd.uniform(18, 70)
        r = rnd.uniform(9, 26)
        blobp = [[cx + r * (1 + 0.25 * math.sin(3 * a + k)) * math.cos(a), cz + r * 0.7 * (1 + 0.25 * math.sin(3 * a + k)) * math.sin(a)]
                 for a in [2 * math.pi * j / 10 for j in range(10)]]
        sp.ground(m, snow, blobp, 0.6, 64, 40, lambda x, z: (0.97, 0.95, 0.9), edge_colour=SAND_EDGE, fade=r * 0.8)
    out["snow_bits"] = m

    m = sp.Model()
    sp.disc(m, pond, POND_AT[0], POND_AT[1], 125, 85, 1.1, 90, 4, n=32, rough=0.9, colour=(1.0, 1.0, 1.0), rim_colour=(1.0, 1.0, 1.0), rim=0.0)
    sp.disc(m, pond, POND2_AT[0], POND2_AT[1], 70, 45, 1.1, 90, 9, n=24, rough=0.9)

    for k in range(18):
        a = 2 * math.pi * k / 18 + 0.11 * (k % 3)
        x, z = POND_AT[0] + 131 * math.cos(a), POND_AT[1] + 90 * math.sin(a)
        sp.spire(m, ice, x, z, 3.5 + (k % 3), 4.5 + (k * 7 % 5), sides=5, turn=k * 23, shoulder=0.55, tint=(0.95, 0.98, 1.0))
    out["ponds"] = m

    spots = [(POND_AT[0] - 170, POND_AT[1] - 90, 1.1), (POND_AT[0] + 175, POND_AT[1] - 60, 1.0), (POND_AT[0] + 150, POND_AT[1] - 200, 1.3),
             (POND_AT[0] - 120, POND_AT[1] + 120, 0.8), (POND_AT[0] + 200, POND_AT[1] + 130, 0.9), (330, -560, 1.2), (180, -650, 1.0),
             (20, -560, 0.8), (-330, -560, 1.1), (-420, -700, 1.3), (900, -700, 1.2), (980, -420, 0.9), (470, -420, 0.9), (60, -700, 0.9)]
    for part, keep in (("spires_e", lambda x: x >= 400), ("spires_w", lambda x: x < 400)):
        m = sp.Model()
        for k, (sx, sz, s) in enumerate(spots):
            if not keep(sx):
                continue
            for j, (ox, oz, h) in enumerate(((0, 0, 1.0), (8, 6, 0.65), (-7, 7, 0.55), (4, -8, 0.45))):
                hh = 46 * s * h
                sp.spire(m, ice, sx + ox * s, sz + oz * s, 5.0 * s * (0.6 + 0.4 * h), hh, sides=6,
                         lean=(((k * 7 + j * 3) % 5 - 2) * 1.0 * s, ((k * 3 + j * 5) % 5 - 2) * 1.0 * s), turn=(k * 37 + j * 19) % 60)
        out[part] = m

    on_pond = lambda x, z: any(((x - px_) / (rx + 8)) ** 2 + ((z - pz_) / (rz + 8)) ** 2 < 1 for px_, pz_, rx, rz in
                               ((POND_AT[0], POND_AT[1], 125, 85), (POND2_AT[0], POND2_AT[1], 70, 45)))
    grass_pic = sp.plain_picture((235, 238, 245), seed=61, grain=0.25)
    for i, (name, biome, box, pl, spc, sc) in enumerate(W_PATCHES):
        if pl is not None:
            continue
        m = sp.Model()

        sp.grass_tufts(m.mesh(grass_pic), blob(box, 100 + i), 100 + i, 12, 11, SNOW_GRASS[0], SNOW_GRASS[1], blades=5, skip=on_pond)
        _crystals(m, ice, blob(box, 100 + i), 100 + i, step=48)
        out["grass_" + name] = m

    if SHRINE_STYLE == "house":
        m = sp.Model(double_sided=True)
        ms = [m.mesh(pic) for pic in (sp.wood_picture(), sp.shingle_picture(), sp.stone_picture(), sp.rock_picture(),
                                      sp.plain_picture((120, 150, 90), seed=63, grain=0.3), sp.plain_picture((250, 250, 248), seed=65, grain=0.04),
                                      sp.plain_picture((214, 190, 140), seed=67, grain=0.3), sp.plain_picture((70, 58, 50), seed=69))]
        SHRINE_BOXES[:] = sp.shrine(*ms, SHRINE_AT[0], SHRINE_AT[1])
        out["shrine"] = m

    m = sp.Model(double_sided=True)
    MOUTH_BOXES[:] = sp.cave_mouth_model(m.mesh(sp.rock_picture(seed=71)), m.mesh(sp.plain_picture((20, 20, 26), seed=73)), m.mesh(ice), MOUTH_AT[0], MOUTH_AT[1])
    out["cavemouth"] = m

    pines = [(x, -820 + ((x * 7) % 37) - 18) for x in range(-560, 1100, 64)] + [(-640 + ((z * 3) % 29), z) for z in range(-780, -420, 70)] + \
            [(-560, -470), (-520, -520), (-500, -600), (-420, -760), (-300, -740), (-250, -780), (140, -760), (200, -720), (250, -780),
             (330, -760), (420, -780), (800, -760), (860, -730), (930, -780), (990, -740), (60, -500), (-90, -520), (130, -520)]
    rt, gw, et = tree_spots()
    out["grove_trunks"] = grove_trunk_model([(rt + gw, 2.6), (et, 2.8)])
    PINES[:] = [(x, z, 70 + (k * 37 % 50)) for k, (x, z) in enumerate(pines)]
    SPIRE_SPOTS[:] = spots
    for part, keep in (("pines_e", lambda x: x >= 300), ("pines_w", lambda x: x < 300)):
        m = sp.Model()
        for k, (x, z) in enumerate(pines):
            if keep(x):
                sp.pine(m, foliage, x, z, 70 + (k * 37 % 50), seed=k, sides=6)
        out[part] = m
    return out


def _crystals(m, pic, poly, seed, step=16):
    """small ice crystals over an encounter patch of the ice (its "tall grass"): one to three in a clump"""
    rnd = random.Random(seed)
    xs, zs = [p[0] for p in poly], [p[1] for p in poly]
    x = min(xs)
    while x < max(xs):
        z = min(zs)
        while z < max(zs):
            px, pz = x + rnd.uniform(-6, 6), z + rnd.uniform(-6, 6)
            if sp._inside(poly, px, pz):
                h = rnd.uniform(7, 13)
                for k in range(rnd.choice((1, 2, 2, 3))):
                    ox, oz = ((0, 0), (2.8, 1.5), (-2.0, 2.4))[k]
                    sp.spire(m, pic, px + ox, pz + oz, 1.8 * (1.0, 0.75, 0.6)[k], h * (1.0, 0.6, 0.45)[k], sides=5,
                             lean=(rnd.uniform(-1, 1) + ox * 0.4, rnd.uniform(-1, 1) + oz * 0.4), turn=rnd.uniform(0, 70))
            z += step
        x += step


def cave_mouth(cx, cz, w=36, h=32):
    """the frosty cave's mouth (its opening faces south): a dark arch in a frosted rock face, icicles along its top"""
    fs = []
    n = 12
    arch = [[cx - w / 2 + w * (0.5 - 0.5 * math.cos(math.pi * i / n)), round(h * 0.55 + h * 0.45 * math.sin(math.pi * i / n), 2) if 0 < i < n else 0.0]
            for i in range(n + 1)]
    pts = [[cx - w / 2, 0, cz]] + [[x, max(y, h * 0.55), cz] for x, y in arch[1:-1]] + [[cx + w / 2, 0, cz]]
    fs.append(face("dark", pts, u=[1, 0, 0], out=[0, 0, 1], shade=1.0))
    W, H = w * 2.7, h * 2.3
    rim = [[cx - W, 0, cz - 2], [cx - W * 0.85, H * 0.7, cz - 8], [cx - W * 0.35, H, cz - 14], [cx + W * 0.3, H * 1.05, cz - 14],
           [cx + W * 0.9, H * 0.65, cz - 8], [cx + W, 0, cz - 2]]
    inner = [[cx - w / 2 - 1, 0, cz + 0.4]] + [[x, max(y, h * 0.55) + 1.2, cz + 0.4] for x, y in arch[1:-1]] + [[cx + w / 2 + 1, 0, cz + 0.4]]
    for i in range(len(rim) - 1):
        a, b = rim[i], rim[i + 1]
        ia = inner[min(len(inner) - 1, round(i * (len(inner) - 1) / (len(rim) - 1)))]
        ib = inner[min(len(inner) - 1, round((i + 1) * (len(inner) - 1) / (len(rim) - 1)))]
        fs.append(face("rockice", [a, b, ib, ia], u=[1, 0, 0], out=[0, 0.3, 1]))
    return fs


def shrine_house(cx, cz):
    """a small old shrine house (the Safari's own shape, drawn with the looks of the game's huts): a stone base with three steps, a
    wooden house with a dark doorway, a thatched gable roof with a ridge beam, an offering box in front; its door faces east"""
    fs = []

    fs += box_faces("stone", cx - 26, 0, cz - 22, cx + 26, 6, cz + 22)
    for k in range(3):
        fs += box_faces("stone", cx + 26 + 4 * k, 0, cz - 10, cx + 30 + 4 * k, 6 - 1.6 * (k + 1), cz + 10)

    x0, x1, z0, z1, h = cx - 16, cx + 14, cz - 14, cz + 14, 22
    fs += box_faces("wood", x0, 6, z0, x1, 6 + h, z1, top="beam")
    for px, pz in ((x0, z0), (x0, z1), (x1, z0), (x1, z1)):
        fs += box_faces("beam", px - 1.6, 6, pz - 1.6, px + 1.6, 6 + h + 1, pz + 1.6)

    fs.append(face("dark", [[x1 + 0.3, 6, cz - 6], [x1 + 0.3, 6, cz + 6], [x1 + 0.3, 6 + 15, cz + 6], [x1 + 0.3, 6 + 15, cz - 6]], u=[0, 0, 1], out=[1, 0, 0], shade=1))
    fs += box_faces("beam", x1 + 0.2, 6 + 15, cz - 8, x1 + 1.4, 6 + 17, cz + 8)

    e, ry, ey = 7, 6 + h + 15, 6 + h - 3
    fs.append(face("thatch", [[x0 - e, ey, z0 - e], [x1 + e, ey, z0 - e], [x1 + e, ry, cz], [x0 - e, ry, cz]], u=[1, 0, 0], out=[0, 0.6, -1]))
    fs.append(face("thatch", [[x0 - e, ey, z1 + e], [x1 + e, ey, z1 + e], [x1 + e, ry, cz], [x0 - e, ry, cz]], u=[1, 0, 0], out=[0, 0.6, 1]))
    fs.append(face("thatch", [[x0 - e, ey - 0.2, z0 - e], [x1 + e, ey - 0.2, z0 - e], [x1 + e, ry - 1.6, cz], [x0 - e, ry - 1.6, cz]], u=[1, 0, 0], out=[0, -1, 0], shade=0.45))
    fs.append(face("thatch", [[x0 - e, ey - 0.2, z1 + e], [x1 + e, ey - 0.2, z1 + e], [x1 + e, ry - 1.6, cz], [x0 - e, ry - 1.6, cz]], u=[1, 0, 0], out=[0, -1, 0], shade=0.45))
    for gx, o in ((x0, -1), (x1, 1)):
        fs.append(face("wood", [[gx, 6 + h, z0], [gx, 6 + h, z1], [gx, ry - 2, cz]], u=[0, 0, 1], out=[o, 0, 0]))
    fs += box_faces("beam", x0 - e - 2, ry - 1, cz - 1.6, x1 + e + 2, ry + 1.8, cz + 1.6)

    fs += box_faces("beam", x1 + 5, 6, cz - 5, x1 + 10, 11, cz + 5, top="dark")

    for lz in (cz - 24, cz + 24):
        lx = cx + 40
        fs += box_faces("stone", lx - 4, 0, lz - 4, lx + 4, 2, lz + 4) + box_faces("stone", lx - 1.6, 2, lz - 1.6, lx + 1.6, 11, lz + 1.6)
        fs += box_faces("stone", lx - 3.4, 11, lz - 3.4, lx + 3.4, 17, lz + 3.4)
        fs.append(face("dark", [[lx + 3.5, 12.5, lz - 1.8], [lx + 3.5, 12.5, lz + 1.8], [lx + 3.5, 15.5, lz + 1.8], [lx + 3.5, 15.5, lz - 1.8]], u=[0, 0, 1], out=[1, 0, 0], shade=1))
        fs += box_faces("stone", lx - 5, 17, lz - 5, lx + 5, 18.5, lz + 5) + box_faces("stone", lx - 2.5, 18.5, lz - 2.5, lx + 2.5, 21, lz + 2.5)
    return fs


def wilds_collision(trees):
    """(round 9: the scenery stops the hero) boxes round the far side's trees, pines, ice spires, rocks, palms, rock outcrops, the shrine
    and the cave mouth's hill; only what stands inside the walkable sand"""
    x0, z0, x1, z1 = WILDS_BOUND
    inside = lambda x, z, m=0: x0 - m < x < x1 + m and z0 - m < z < z1 + m
    out = [tree_box(x, z, 2.6) for x, z in trees if inside(x, z, 20)]
    out += [cbox(x, z, max(10, 0.24 * h)) for x, z, h in PINES if inside(x, z, 10)]
    out += [cbox(sx_, sz_, 22 * s) for sx_, sz_, s in SPIRE_SPOTS if inside(sx_, sz_)]
    out += [cbox(x, z, 9 * s) for x, z, s, tr in BIG_ROCKS]
    out += [cbox(x, z, 18) for x, z in [(700, 230), (742, 252), (930, 300), (905, 120), (950, 60), (940, -80), (700, 170), (380, 140), (-420, -120),
                                        (-395, 160), (-440, 300)]]
    out += [cbox(x, z, 1153 * s * 0.55, 846 * s * 0.55, 60) for x, z, s, tr in OUTCROPS if inside(x, z)]
    out += [cbox(x, z, a, b, 40) for x, z, a, b in SHRINE_BOXES + MOUTH_BOXES]

    out += [cbox(x, z, 18) for x in (779, 705, 624) for z in (50, -41)] + [cbox(587, 48, 16), cbox(513, 52, 18), cbox(513, -45, 18)]



    out += [cbox(x, z, sx, sz) for x, z, sx, sz in ARENA_BOXES if (x, z, sx, sz) != (432, 0, 32, 48)]
    return out


def wilds():
    sx, sz = SHRINE_AT
    px, pz = POND_AT
    x0, z0, x1, z1 = WILDS_BOUND
    mouth = MOUTH_AT


    ring_trees, grove_woods, edge_trees = tree_spots()
    shrine_path = [(615, 62), (612, 120), (606, 200), (620, 290), (sx + 80, sz - 30), (sx + 46, sz)]
    ice_path = [(615, -62), (612, -120), (600, -200), (px - 20, pz + 95)]
    cave_path = [(px - 80, pz - 70), (px - 60, pz - 160), (mouth[0] + 70, mouth[1] + 20), (mouth[0] + 14, mouth[1])]

    rings = [("grass0", 0.2, 0), ("grass1", 0.4, 20), ("grass2", 0.6, 42), ("grass3", 0.8, 66)]
    faces = []
    for k, (s, y, inset) in enumerate(rings):
        faces += big_faces(s, band_poly(inset, 8 + 5 * k, south=True, far=k == 0), y)
    faces += [face("moss", [[x, 1.0, z] for x, z in rough_blob([sx - 110, sz - 95, sx + 110, sz + 95], 54, 32)], u=[1, 0, 0], out=[0, 1, 0], shade=1.0)]

    faces += verge_faces(shrine_path, 34, 1.2, "trodden", 20, 3.0) + trail_faces(shrine_path, 34, 1.2, "trodden", 20) + trail_faces(shrine_path, 20, 1.5, "flags", 21)
    faces += trail_faces(ice_path[:3], 30, 1.2, "trodden", 22)

    dunes = [("dune", [700, 150, 900, 300], 1), ("dune_dark", [780, -300, 960, -170], 2), ("dune", [-480, -360, -300, -180], 5),
             ("dune_dark", [-480, 180, -300, 360], 6), ("dune", [860, -90, 990, -20], 9), ("dune_dark", [860, 30, 990, 110], 10),
             ("dune", [-500, -120, -400, 120], 11), ("dune_dark", [360, 100, 520, 180], 12), ("dune", [380, -190, 520, -110], 13)]
    faces = [face(s, [[x, 0.1, z] for x, z in rough_blob(b, k, 34, 0.9)], u=[1, 0, 0], out=[0, 1, 0], shade=1.0) for s, b, k in dunes] + faces
    faces += [f for z in (-WAYOUT_POST, WAYOUT_POST) for f in box_faces("beam", WILDS_EXIT[0] - 30, 0, z - 2, WILDS_EXIT[0] - 26, 17, z + 2)]
    if SHRINE_STYLE == "house":
        pass
    else:
        y = 10.3 if SHRINE_STYLE == "cross" else 0
        faces += box_faces("stone", sx - 12, y, sz - 8, sx + 12, y + 9, sz + 8) + box_faces("stone", sx - 15, y + 9, sz - 11, sx + 15, y + 11, sz + 11)
        faces += [f for dz in (-14, 14) for f in box_faces("stone", sx - 3, y, sz + dz - 3, sx + 3, y + 16, sz + dz + 3)]


    D7 = lambda j, mesh, size, color: {"from": "D7_out", "model": 1, "joint": j, "mesh": mesh, "size": size, "color": color, "opaque": True}
    G = lambda col, size=120: {"from": "M3_out", "model": 6, "joint": 117, "size": [size, size], "color": col, "opaque": True}
    shrine_pieces = []
    if SHRINE_STYLE == "cross":
        shrine_pieces = [piece(("M3_shrine_1F", 1, 1), [sx, 0.3, sz + 10], 1.0)]
    elif SHRINE_STYLE == "ring":
        shrine_pieces = [piece(B1_ROCK, [round(sx + 50 * math.cos(a), 1), 0, round(sz + 44 * math.sin(a), 1)], 1.7 + 0.3 * (k % 3), (k * 53) % 360)
                         for k, a in enumerate([2 * math.pi * k / 8 + 0.2 for k in range(8)])]
    return {
        "format": "xd-room", "version": 1, "name": W2,
        "comment": "The Safari Zone's far side: snow and ice in the north (frozen ponds, ice spires, snowy pines, a cliff with a cave mouth), a "
                   "grassy grove round an old shrine in the south, the sand and ruins of an old arena between them. The snow, ice and pines are "
                   "the mod's own models (safari_parts.py). Made by make_recipes.py.",
        "base": "D7_out",
        "hide": [{"model": 3, "joint": 0}, {"model": 0, "joint": 15}, {"model": 0, "joint": 8}],

        "move": [{"model": 3, "joint": 0, "by": [0, -500, 0], "collision": {"record": 3}}, {"model": 3, "joint": 0, "by": [0, -500, 0], "collision": {"record": 1}}],
        "solids": {"surfaces": {"grass0": G([214, 200, 140]), "grass1": G([186, 196, 124]), "grass2": G([164, 192, 116]), "grass3": G([150, 186, 112]),
                                "moss": G([138, 176, 104], 70),
                                "dune": D7(1, 1, [150, 150], [255, 252, 240]), "dune_dark": D7(1, 1, [130, 130], [240, 228, 200]),
                                "trodden": D7(1, 1, [90, 90], [238, 220, 186]), "flags": D7(2, 1, [44, 44], [190, 182, 160]),
                                "rockice": {"from": "D7_out", "model": 0, "joint": 15, "mesh": 1, "size": [60, 60], "color": [128, 136, 152]},


                                "dark": D7(1, 1, [60, 60], [8, 9, 13]), "stone": D7(2, 1, [30, 30], [168, 164, 150]),
                                "beam": dict(SOLID_SURFACES["wood"], color=[105, 78, 52]),
                                **{k: SOLID_SURFACES[k] for k in ("wood", "thatch")}},
                   "faces": faces},
        "pieces": [{"gltf": "parts/ball.glb", "at": [WILDS_EXIT[0] - 28, 15.5, z], "scale": 1.3, "collide": "none"} for z in (-WAYOUT_POST, WAYOUT_POST)] +
                  [{"gltf": "parts/%s.glb" % n, "at": [0, 0, 0], "collide": "none"} for n in sorted(FAR_PARTS)] +
                  [piece(B1_ROCK, [x, 0, z], s, tr) for x, z, s, tr in BIG_ROCKS] +
                  shrine_pieces +
                  [piece(SPIRES, [x, -4, z], s, tr) for x, z, s, tr in OUTCROPS],
        "patches": [{"from": pl[0], "model": pl[1], "joint": pl[2], "outline": blob(box, 100 + i), "spacing": spc, "jitter": 0.5, "scale": sc,
                     "scale_jitter": 0.2, "seed": 100 + i} for i, (name, part, box, pl, spc, sc) in enumerate(W_PATCHES) if pl is not None] +
                   b1_trees(ring_trees + grove_woods, 2.6, leaves_only=True, lift=GROVE_LEAF_LIFT) + b1_trees(edge_trees, 2.8, leaves_only=True, lift=GROVE_LEAF_LIFT) +
                   [{"from": B1_ROCK[0], "model": B1_ROCK[1], "joint": B1_ROCK[2], "at": [[x, z, (i * 67) % 360] for i, (x, z) in enumerate(
                       [(700, 230), (742, 252), (930, 300), (905, 120), (950, 60), (940, -80), (700, 170), (380, 140), (-420, -120), (-395, 160), (-440, 300)])],
                     "scale": 2.2, "scale_jitter": 0.35, "seed": 71},
                    {"from": FERN[0], "model": FERN[1], "joint": FERN[2], "at": [[x, z, (i * 41) % 360] for i, (x, z) in enumerate(
                        [(712, 216), (735, 238), (958, 86), (928, -76), (690, 186), (400, 150), (-405, -140), (-405, 140), (380, -150), (520, 120)])],
                     "scale": 1.3, "scale_jitter": 0.3, "seed": 72}],



        "walls": {"remove": [{"area": [320, -27, 324, 29]}],
                  "add": [{"line": l, "y": -2, "height": 40, "flip": f} for l in ([x0, z0, x1, z0], [x1, z0, x1, z1], [x1, z1, x0, z1], [x0, z1, x0, z0])
                          for f in (False, True)],
                  "boxes": ([] if SHRINE_STYLE == "house" else [{"cx": sx, "cz": sz, "sx": 56, "sz": 48, "y": 0, "height": 30}]) +
                           [{"cx": px, "cz": pz, "sx": 230, "sz": 150, "y": 0, "height": 12},
                            {"cx": POND2_AT[0], "cz": POND2_AT[1], "sx": 125, "sz": 80, "y": 0, "height": 12}] +
                           wilds_collision(ring_trees + grove_woods) +
                           [{"cx": WILDS_EXIT[0] - 28, "cz": z, "sx": 4, "sz": 4, "y": 0, "height": 20} for z in (-WAYOUT_POST, WAYOUT_POST)]},


        "exits": [{"exit": 0, "to": "safari_wilds", "entrance": 0}],
        "entrances": [{"x": WILDS_ENTRANCE[0], "y": 0, "z": WILDS_ENTRANCE[1], "angle": 270}, {"x": 0, "y": 0, "z": 0, "angle": 180},
                      {"x": sx + 110, "y": 0, "z": sz, "angle": 270}, {"x": px + 40, "y": 0, "z": pz + 140, "angle": 180},
                      {"x": mouth[0] + 40, "y": 0, "z": mouth[1], "angle": 90},

                      {"x": sx + 70, "y": 0, "z": sz, "angle": 270}, {"x": px + 170, "y": 0, "z": pz + 20, "angle": 270},
                      {"x": mouth[0] + 80, "y": 0, "z": mouth[1] + 30, "angle": 270}, {"x": 60, "y": 0, "z": -600, "angle": 270},
                      {"x": 100, "y": 0, "z": 600, "angle": 270}] + scout_entrances("SAFARI_SCOUT_WILDS"),
    }


FAR_PARTS = far_parts()
ICECAVE_MOUTH = MOUTH_AT


def icecave_parts():
    """the frosty cave's own models: snow over its floor, a frozen pool in the lit circle, spires against its walls, crystals"""
    snow, ice, pond = sp.snow_picture(), sp.ice_picture(), sp.pond_picture()
    m = sp.Model()
    sp.ground(m, snow, rough_blob([-70, -78, 66, 98], 81, 40, 0.8), 0.25, 40, 12, _snow_colour(9), edge_colour=(0.55, 0.62, 0.75), fade=22)
    sp.disc(m, pond, 0, 0, 26, 20, 0.45, 60, 83, n=26, rough=0.7)
    spires = [(-48, -40, 0.8), (-52, 20, 0.7), (45, -45, 0.9), (48, 10, 0.75), (-20, -60, 0.6), (20, -62, 0.7), (-40, 60, 0.55), (35, 55, 0.6)]
    for k, (x, z, s) in enumerate(spires):
        for j, (ox, oz, h) in enumerate(((0, 0, 1.0), (5, 4, 0.6), (-4, 5, 0.5))):
            sp.spire(m, ice, x + ox * s, z + oz * s, 3.6 * s * (0.6 + 0.4 * h), 30 * s * h, sides=6,
                     lean=(((k * 7 + j * 3) % 5 - 2) * 0.7, ((k * 3 + j * 5) % 5 - 2) * 0.7), turn=(k * 37 + j * 19) % 60, tint=(0.8, 0.86, 0.95))
    grass_pic = sp.plain_picture((235, 238, 245), seed=61, grain=0.25)
    for i, (name, biome, box, pl, spc, sc) in enumerate(C_PATCHES):

        poly = [q for q in blob(box, 200 + i)]
        g = sp.Model()
        sp.grass_tufts(m.mesh(grass_pic), poly, 200 + i, 8, 9, SNOW_GRASS[0], SNOW_GRASS[1])
        _crystals(m, ice, poly, 200 + i, step=30)
    CAVE_SPIRES[:] = spires
    return {"icecave": m}


CAVE_SPIRES = []


ICECAVE_PARTS = icecave_parts()


def icecave():
    """the frosty cave (round 7; round 8: real snow and ice, the Safari's own models): the Cave Poke Spot's cave (esaba_C) frosted over;
    its own way out leads back to the cave mouth"""
    return {
        "format": "xd-room", "version": 1, "name": "safari_icecave",
        "comment": "The Safari Zone's frosty cave: the Cave Poke Spot's cave with snow, a frozen pool, ice spires and crystals (the mod's own "
                   "models, safari_parts.py). Its way out leads back to the ice. Made by make_recipes.py.",
        "base": "esaba_C",
        "pieces": [{"gltf": "parts/icecave.glb", "at": [0, 0, 0], "collide": "none"}],
        "walls": {"boxes": [cbox(x, z, 13 * s) for x, z, s in CAVE_SPIRES]},
        "exits": [{"exit": 0, "to": W2, "entrance": 4}],
        "entrances": [{"x": 0, "y": 0, "z": 78, "angle": 180}, {"x": 0, "y": 0, "z": 40, "angle": 0}],
    }


def field_parts():
    """(round 9) the garden's own models: the hot rocks' ash grass (the disc has none)"""
    m = sp.Model()
    pic = sp.plain_picture((200, 196, 192), seed=75, grain=0.3)
    for i, (name, biome, box, pl, spc, sc) in enumerate(G_PATCHES):
        if pl is None:

            lava = lambda x, z: any(abs(x - cx) < w + 8 and abs(z - cz) < d + 8 for cx, cz, w, d in HOT_LAVA)
            sp.grass_tufts(m.mesh(pic), blob(box, i + 1), i + 1, 9, 10, ASH_GRASS[0], ASH_GRASS[1], skip=lava)
    return {"ashgrass": m}


def write_parts(rooms_dir):
    """the Safari's own models into <mod>/rooms/<room>/parts/"""
    for room, parts in (("safari_wilds", FAR_PARTS), ("safari_icecave", ICECAVE_PARTS), ("safari_field", field_parts())):
        d = os.path.join(rooms_dir, room, "parts")
        os.makedirs(d, exist_ok=True)
        for name, m in parts.items():
            open(os.path.join(d, name + ".glb"), "wb").write(m.glb())



def prism(surface, cx, cz, r, y0, y1, sides=8, cap=None, lean=(0.0, 0.0), turn=0.0, shade_top=1.0):
    """an upright many-sided column (a broken pillar, an ice spire with cap = its tip height, leaning by `lean` at the top)"""
    fs = []
    a0 = math.radians(turn)
    P = lambda a, rad, y, t: [cx + rad * math.cos(a) + lean[0] * t, y, cz + rad * math.sin(a) + lean[1] * t]
    for i in range(sides):
        a, b = a0 + 2 * math.pi * i / sides, a0 + 2 * math.pi * (i + 1) / sides
        m = (a + b) / 2
        outv = [math.cos(m), 0, math.sin(m)]
        top_r = r if cap is None else r * 0.25
        fs.append(face(surface, [P(a, r, y0, 0), P(b, r, y0, 0), P(b, top_r, y1, 1), P(a, top_r, y1, 1)], u=[-math.sin(m), 0, math.cos(m)], out=outv))
        if cap is not None:
            fs.append(face(surface, [P(a, top_r, y1, 1), P(b, top_r, y1, 1), [cx + lean[0] * 1.15, cap, cz + lean[1] * 1.15]], u=[-math.sin(m), 0, math.cos(m)],
                           out=[math.cos(m), 0.5, math.sin(m)]))
    if cap is None:
        fs.append(face(surface, [P(2 * math.pi * i / sides + a0, r, y1, 1) for i in range(sides)], u=[1, 0, 0], out=[0, 1, 0], shade=shade_top))
    return fs



D2HIDE = [{"model": 0, "joint": 21}, {"model": 1, "joint": 12}, {"model": 1, "joint": 13}, {"model": 0, "joint": 1}, {"model": 0, "joint": 2},
          {"model": 0, "joint": 3}]


def plaza_room():


    lodge = hut(0, -186, 34, 26, 30, y=20, sides=14, door=0, door_w=12, door_h=16)


    deck = box_faces("plank", -42, 17, -230, 42, 20, -148, top="plank")
    for px in (-40, -20, 0, 20, 40):
        for pz in (-228, -208, -188, -168, -150):
            if abs(px) == 40 or pz in (-228, -150):
                deck += box_faces("beam", px - 2, 0, pz - 2, px + 2, 17, pz + 2)
    stairs = steps("plank", -12, 12, -113, -148, 4, 20, 6) + steps("plank", -12, 12, -98, -113, 0, 4, 2)
    small = hut(-70, -105, 15, 13, 15, door=60) + hut(70, -105, 15, 13, 15, door=-60)

    pedestal = box_faces("stone", -60, 0, 13, -36, 3, 37) + box_faces("stone", -55, 3, 18, -41, 7, 32)
    return {
        "format": "xd-room", "version": 1, "name": "safari_plaza",
        "comment": "Safari Zone entrance: Mt. Battle's approach with its building, sign and people hidden; a thatched lodge (the lobby's door), two "
                   "huts, a SAFARI BALL statue and two big trees as the gate. South edge: the world map. Made by make_recipes.py.",
        "base": "D2_out",
        "hide": D2HIDE,
        "solids": {"surfaces": SOLID_SURFACES, "faces": lodge + deck + stairs + small + pedestal},


        "pieces": [{"gltf": "parts/ball.glb", "at": [-48, 7 - 4.2 * 1.6, 25], "scale": 1.6, "collide": "none"}],
        "walls": {"boxes": [{"cx": -70, "cz": -105, "sx": 32, "sz": 32, "y": 0, "height": 30}, {"cx": 70, "cz": -105, "sx": 32, "sz": 32, "y": 0, "height": 30},
                            {"cx": -48, "cz": 25, "sx": 26, "sz": 26, "y": 0, "height": 20}]},
        "exits": [{"exit": 0, "to": "safari_gate", "entrance": 0}, {"exit": 1, "to": "world_map"}],
        "world_map": dict(ENTRANCE_LOOK, picture={"camera": {"eye": [0, 70, 40], "at": [0, 25, -120], "fov": 55}}),
        "entrances": [{"x": 0, "y": 0, "z": 60, "angle": 180}, {"x": 0, "y": 20, "z": -140, "angle": 0}],
    }


def lobby_room():

    return {
        "format": "xd-room", "version": 1, "name": "safari_gate",
        "comment": "Safari Zone lobby: a copy of Agate's Pokemon Center (warm wood), its healing machine hidden and a SAFARI BALL on a stand in its place; "
                   "the desk clerk, the guide and the records keeper. Front door: out to the huts. Made by make_recipes.py.",
        "base": "M3_pc_1F",
        "hide": [{"model": 3, "joint": 0}],
        "pieces": [{"gltf": "parts/ball.glb", "at": [-17, 10.6, -30], "scale": 0.5, "collide": "none"}],
        "exits": [{"exit": 0, "to": "safari_plaza", "entrance": 1}],
        "entrances": [{"x": 0, "y": 0, "z": 26, "angle": 180}, {"x": 0, "y": 0, "z": 0, "angle": 180}],
    }


field = garden()
gate = lobby_room()
wild = wilds()
icecave_room = icecave()
entrance = plaza_room()


def save(path, data):
    with open(os.path.join(HERE, path), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=1)


def lua_layout():
    """the layout block of scripts/safari_zone.luau (between its LAYOUT lines)"""
    q = lambda v: '{ %s }' % ', '.join('%g' % x for x in v)
    out = ['-- LAYOUT BEGIN (written by make_recipes.py: do not edit by hand)']
    out.append('local PATCHES = {')
    for i, (name, biome, box, *_) in enumerate(G_PATCHES):
        poly = [c for p in blob(box, i + 1) for c in p]
        out.append('  { name = "%s", biome = "%s", room = 1, box = %s, poly = %s },' % (name, biome, q(box), q(poly)))
    for i, (name, biome, box, *_) in enumerate(W_PATCHES):
        poly = [c for p in blob(box, 100 + i) for c in p]
        out.append('  { name = "%s", biome = "%s", room = 2, box = %s, poly = %s },' % (name, biome, q(box), q(poly)))
    for name, biome, box in G_ROAM_ONLY:
        out.append('  { name = "%s", biome = "%s", room = 1, box = %s, roam_only = true, lawn = true },' % (name, biome, q(box)))
    for name, biome, box in ROAM_ONLY:
        out.append('  { name = "%s", biome = "%s", room = 2, box = %s, roam_only = true },' % (name, biome, q(box)))
    for i, (name, biome, box, *_) in enumerate(C_PATCHES):
        out.append('  { name = "%s", biome = "%s", room = 3, box = %s },' % (name, biome, q(box)))
    out.append('}')

    nogo = [(1, cx - w - 6, cz - d - 6, cx + w + 6, cz + d + 6) for cx, cz, w, d in HOT_LAVA] +            [(2, POND_AT[0] - 130, POND_AT[1] - 90, POND_AT[0] + 130, POND_AT[1] + 90), (2, POND2_AT[0] - 75, POND2_AT[1] - 50, POND2_AT[0] + 75, POND2_AT[1] + 50)]
    out.append('local NOGO = { %s }' % ', '.join('{ %d, %g, %g, %g, %g }' % n for n in nogo))

    out.append('local POND = { room = 1, y = %g, poly = %s }' % (POND_Y, q([c for p in POND_WATER for c in p])))
    out.append('local GROTTO = %s' % q(G_GROTTO))
    out.append('local PATHS = {')
    for p in G_PATHS:
        out.append('  %s,' % q(p))
    out.append('}')
    out.append('-- LAYOUT END')
    return '\n'.join(out)


if '--parts' in sys.argv:
    write_parts(sys.argv[sys.argv.index('--parts') + 1])
    sys.exit(0)
os.makedirs(os.path.join(HERE, 'rooms'), exist_ok=True)
os.makedirs(os.path.join(HERE, 'objects'), exist_ok=True)
save('rooms/safari_gate.json', gate)
save('rooms/safari_field.json', field)
save('rooms/safari_plaza.json', entrance)
save('rooms/safari_wilds.json', wild)
save('rooms/safari_icecave.json', icecave_room)
save('objects/safari_gate.json', {"replace_people": True, "people": [
    {"name": "desk_clerk", "model": 80, "x": 0, "y": 0, "z": -30, "angle": 0, "solid": True, "talk": "desk_clerk_talk", "behavior": "stand",
     "talk_through_walls": True},
    {"name": "guide", "model": 152, "x": -24, "y": 0, "z": 8, "angle": 90, "solid": True, "talk": "guide_talk", "behavior": "stand",
     "talk_through_walls": True},
    {"name": "records", "model": 123, "x": 24, "y": 0, "z": 8, "angle": 270, "solid": True, "talk": "records_talk", "behavior": "stand",
     "talk_through_walls": True}], "music": {"like": "M3_pc_1F"}})

save('objects/safari_field.json', {"replace_people": True, "people": [], "zones": [{"name": "exit", "area": {"x": GARDEN_EXIT[0], "y": 0, "z": GARDEN_EXIT[1], "radius": GARDEN_EXIT[2]}},
                                                                                   {"name": "to_wilds", "area": {"x": GARDEN_GATE[0], "y": 0, "z": GARDEN_GATE[1], "radius": GARDEN_GATE[2]}}], "music": {"like": "M3_out"}})
save('objects/safari_wilds.json', {"replace_people": True, "people": [], "zones": [{"name": "back", "area": {"x": WILDS_EXIT[0], "y": 0, "z": WILDS_EXIT[1], "radius": WILDS_EXIT[2]}},
                                                                                  {"name": "to_icecave", "area": {"x": ICECAVE_MOUTH[0] - 10, "y": 0, "z": ICECAVE_MOUTH[1], "radius": 12}}], "music": {"like": "M3_out"}})

save('objects/safari_icecave.json', {"replace_people": True, "people": [], "music": {"like": "esaba_C"}})
save('objects/safari_plaza.json', {"replace_people": True, "people": [], "music": {"like": "D2_out"}})
lua = os.path.join(HERE, 'scripts', 'safari_zone.luau')
text = open(lua, encoding='utf-8').read()
a, b = text.index('-- LAYOUT BEGIN'), text.index('-- LAYOUT END') + len('-- LAYOUT END')
text = text[:a] + lua_layout() + text[b:]


def lua_habitat():
    """the HABITAT block of scripts/safari_zone.luau from species_biomes.tsv (dex, name, places best first, rarity, source): where every
    species lives. "cave" is the garden's cave mouth (grotto), "icecave" the frosty cave (round 24), "lab" a place the Safari has not got
    (power plant, lab: never met here)."""
    rows = []
    with open(os.path.join(HERE, 'species_biomes.tsv'), encoding='utf-8') as f:
        for line in f.read().splitlines()[1:]:
            if not line.strip():
                continue
            dex, name, places, tier = line.split('\t')[:4]
            places = ['grotto' if b == 'cave' else b for b in places.replace(' ', '').split(',') if b]
            name = name.replace('\\', '').replace('"', '')
            rows.append('  { "%s", { %s }, "%s" },  -- %s' % (name, ', '.join('"%s"' % b for b in places), tier.strip(), dex))
    return '\n'.join(['-- HABITAT BEGIN (written by make_recipes.py from species_biomes.tsv: do not edit by hand)', 'local HABITAT = {'] + rows +
                     ['}', '-- HABITAT END'])


a, b = text.index('-- HABITAT BEGIN'), text.index('-- HABITAT END') + len('-- HABITAT END')
text = text[:a] + lua_habitat() + text[b:]
open(lua, 'w', encoding='utf-8', newline='\n').write(text)
print('wrote recipes, the Lua layout and the habitat table')
