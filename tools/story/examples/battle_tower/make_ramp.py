"""The Battle Tower's walking surfaces for its staircases (battle_tower.py's climb between floors): a ramp under the steps of the game's
own staircase pieces, so the hero's feet follow the steps up (or down). Original geometry, no game data: a wedge with flat ends, written as a
glTF 2.0 binary (.glb) with vertex colours. Its triangles are walked on ("collide": "mesh", docs/modding/room-format.md); the steps of the
game's pieces cover it, so it is drawn in the steps' own cream colour in case an edge shows.

  python -I make_ramp.py <out.glb> <width> <length> <rise> [--landing L] [--foot F] [--no-end]

The ramp runs along -z from z = 0 (height 0) to z = -length (height rise), x from -width/2 to width/2; then a flat landing L long at the top
(dark: it lies in the opening beyond the stairs) and a flat foot F long before z = 0 at height 0. The model's origin is the foot of the slope."""
import json
import struct
import sys


def glb(path, positions, colors, indices):
    pos = b''.join(struct.pack('<3f', *p) for p in positions)
    col = b''.join(struct.pack('<4f', *c) for c in colors)
    idx = b''.join(struct.pack('<H', i) for i in indices)
    while len(idx) % 4:
        idx += b'\0'
    blob = pos + col + idx
    lo = [min(p[k] for p in positions) for k in range(3)]
    hi = [max(p[k] for p in positions) for k in range(3)]
    doc = {
        'asset': {'version': '2.0', 'generator': 'battle_tower make_ramp.py'},
        'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}],
        'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'COLOR_0': 1}, 'indices': 2, 'material': 0, 'mode': 4}]}],
        'materials': [{'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1]}}],
        'buffers': [{'byteLength': len(blob)}],
        'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': len(pos)},
                        {'buffer': 0, 'byteOffset': len(pos), 'byteLength': len(col)},
                        {'buffer': 0, 'byteOffset': len(pos) + len(col), 'byteLength': len(indices) * 2}],
        'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(positions), 'type': 'VEC3', 'min': lo, 'max': hi},
                      {'bufferView': 1, 'componentType': 5126, 'count': len(colors), 'type': 'VEC4'},
                      {'bufferView': 2, 'componentType': 5123, 'count': len(indices), 'type': 'SCALAR'}],
    }
    js = json.dumps(doc).encode()
    while len(js) % 4:
        js += b' '
    body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + blob
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 12 + len(body)) + body)


def main():
    a = sys.argv[1:]
    def opt(name, default):
        if name in a:
            i = a.index(name); v = float(a[i + 1]); del a[i:i + 2]; return v
        return default
    landing, foot = opt('--landing', 0.0), opt('--foot', 0.0)
    no_end = '--no-end' in a
    if no_end:
        a.remove('--no-end')
    out, w, length, rise = a[0], float(a[1]), float(a[2]), float(a[3])
    x0, x1 = -w / 2, w / 2
    P, C, I = [], [], []
    cream, dark = (0.84, 0.80, 0.72, 1.0), (0.05, 0.05, 0.05, 1.0)

    def quad(p, col):
        b = len(P)
        P.extend(p); C.extend([col] * 4)
        I.extend([b, b + 1, b + 2, b, b + 2, b + 3])


    zs = [(foot, 0.0, None), (0.0, 0.0, dark), (-length, rise, cream), (-length - landing, rise, dark)]
    pts = [z for z in zs if z[2] is not None or True]
    for (za, ya, _), (zb, yb, col) in zip(pts, pts[1:]):
        if abs(za - zb) < 1e-6:
            continue
        col = col or cream
        quad([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)], col)

    for (za, ya, _), (zb, yb, _) in zip(pts, pts[1:]):
        if abs(za - zb) < 1e-6 or max(ya, yb) < 1e-6:
            continue
        quad([(x0, 0, za), (x0, ya, za), (x0, yb, zb), (x0, 0, zb)], cream)
        quad([(x1, 0, zb), (x1, yb, zb), (x1, ya, za), (x1, 0, za)], cream)

    ze = -length - landing
    if rise > 0 and not no_end:
        quad([(x1, 0, ze), (x1, rise + 8, ze), (x0, rise + 8, ze), (x0, 0, ze)], dark)
    glb(out, P, C, I)
    print('wrote', out, len(I) // 3, 'triangles')


main()
