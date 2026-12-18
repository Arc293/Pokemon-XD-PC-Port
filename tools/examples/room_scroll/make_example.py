"""Makes the Room Scroll example mod: a creek across a room, with water that flows. Nothing of the game is used: the pictures are drawn here.

  python -I tools/examples/room_scroll/make_example.py --out <folder>

<folder>/ becomes a mod folder (mod.json, data/rooms.json, rooms/creek_room/room.json and rooms/creek_room/parts/creek.glb). Switch it on in the
mods list; the room "creek_room" comes after the rooms of the game (dev menu F9 -> warp, or enter_room("creek_room", 0) from a story script).
docs/modding/room-format.md "Moving water" explains the "scroll" field.

The model has four materials, so the test can see that ONLY the water moves:
  water  a 64 x 64 picture of waves, with "scroll": [0, 0.5] in the recipe: the picture slides half its height a second, along the creek
  pool   the same picture of waves on a pool at the creek's end, NOT in "scroll": it stands still
  bank   a 64 x 64 picture of pebbles, still
  grass  one flat colour (no picture), still
A picture that slides must be a power of two wide and high (16, 32, 64, 128, 256, 512) and must fit together at its edges (this one does: it is
drawn from waves that repeat after exactly 64 pixels), or the loop shows a seam."""
import argparse
import json
import math
import os
import shutil
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))


def png(w, h, rgb):
    raw = b''.join(b'\x00' + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h))

    def chunk(t, d):
        c = struct.pack('>I', len(d)) + t + d
        return c + struct.pack('>I', zlib.crc32(t + d) & 0xFFFFFFFF)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


def water_picture():
    """64 x 64, deep blue with light wave crests. Everything repeats after 64 pixels both ways (whole numbers of waves), so it tiles."""
    w = h = 64
    px = bytearray()
    for y in range(h):
        for x in range(w):
            wave = math.sin(2 * math.pi * (y / 16.0 + 0.25 * math.sin(2 * math.pi * x / 64.0))) + 0.5 * math.sin(2 * math.pi * (x / 32.0 + y / 64.0))
            t = max(0.0, min(1.0, 0.5 + 0.28 * wave))
            px += bytes((int(20 + 90 * t), int(90 + 110 * t), int(190 + 55 * t)))
    return png(w, h, px)


def bank_picture():
    """64 x 64 of pebbles: round grey-brown stones on dark earth."""
    w = h = 64
    px = bytearray()
    for y in range(h):
        for x in range(w):
            cx, cy = (x % 16) - 8, (y % 16) - 8
            stone = (cx * cx + cy * cy) < 40
            shade = 150 + ((x // 16) * 37 + (y // 16) * 61) % 50
            px += bytes((shade, shade - 25, shade - 55)) if stone else bytes((70, 55, 40))
    return png(w, h, px)


def glb(meshes, images):
    """meshes: [(material name, material dict, positions, uvs or None, triangles)]; images: {material name: PNG bytes}"""
    bin_ = bytearray()
    views, accessors, prims, materials, textures, imgs = [], [], [], [], [], []

    def add(data, count, ctype, atype, target=None, mn=None, mx=None):
        while len(bin_) % 4:
            bin_.append(0)
        views.append({'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(data), **({'target': target} if target else {})})
        bin_.extend(data)
        a = {'bufferView': len(views) - 1, 'componentType': ctype, 'count': count, 'type': atype}
        if mn is not None:
            a['min'], a['max'] = mn, mx
        accessors.append(a)
        return len(accessors) - 1

    for i, (name, mat, pos, uv, tris) in enumerate(meshes):
        flat = [c for p in pos for c in p]
        attrs = {'POSITION': add(struct.pack('<%df' % len(flat), *flat), len(pos), 5126, 'VEC3', 34962,
                                 [min(p[k] for p in pos) for k in range(3)], [max(p[k] for p in pos) for k in range(3)])}
        if uv:
            f = [c for u in uv for c in u]
            attrs['TEXCOORD_0'] = add(struct.pack('<%df' % len(f), *f), len(uv), 5126, 'VEC2', 34962)
        idx = [c for t in tris for c in t]
        ix = add(struct.pack('<%dH' % len(idx), *idx), len(idx), 5123, 'SCALAR', 34963)
        prims.append({'attributes': attrs, 'indices': ix, 'material': i})
        m = {'name': name, 'pbrMetallicRoughness': dict(mat), 'doubleSided': True}
        if name in images:
            while len(bin_) % 4:
                bin_.append(0)
            views.append({'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(images[name])})
            bin_.extend(images[name])
            imgs.append({'bufferView': len(views) - 1, 'mimeType': 'image/png'})
            textures.append({'source': len(imgs) - 1, 'sampler': 0})
            m['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(textures) - 1}
        materials.append(m)
    doc = {'asset': {'version': '2.0', 'generator': 'room scroll example'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': prims}], 'materials': materials, 'accessors': accessors, 'bufferViews': views,
           'buffers': [{'byteLength': 0}], 'images': imgs, 'textures': textures,
           'samplers': [{'magFilter': 9729, 'minFilter': 9729, 'wrapS': 10497, 'wrapT': 10497}]}
    while len(bin_) % 4:
        bin_.append(0)
    doc['buffers'][0]['byteLength'] = len(bin_)
    js = json.dumps(doc).encode()
    while len(js) % 4:
        js += b' '
    body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bin_), 0x004E4942) + bytes(bin_)
    return struct.pack('<4sII', b'glTF', 2, 12 + len(body)) + body


def strip(z0, z1, x0=-30, x1=30, y=0.0):
    """a flat rectangle seen from above; corners counter-clockwise seen from above (glTF's front side)"""
    return [(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)]


def creek():




    def water_mesh(name, x0, x1):
        wp = strip(-6, 6, x0, x1)
        return (name, {'baseColorFactor': [1, 1, 1, 1]}, wp, [((p[2] + 6) / 12.0, p[0] / 8.0) for p in wp], [(0, 1, 2), (0, 2, 3)])
    water = water_mesh('water', -26, -4)
    pool = water_mesh('pool', 4, 26)
    bank_pos, bank_uv, bank_tris = [], [], []
    for z0, z1, x0, x1 in ((6, 10, -26, 26), (-10, -6, -26, 26), (-6, 6, -4, 4)):
        base = len(bank_pos)
        p = strip(z0, z1, x0, x1, y=0.05)
        bank_pos += p
        bank_uv += [(q[0] / 8.0, q[2] / 8.0) for q in p]
        bank_tris += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    bank = ('bank', {'baseColorFactor': [1, 1, 1, 1]}, bank_pos, bank_uv, bank_tris)
    grass_pos, grass_tris = [], []
    for z0, z1 in ((10, 14), (-14, -10)):
        base = len(grass_pos)
        grass_pos += strip(z0, z1, -26, 26, y=0.05)
        grass_tris += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    grass = ('grass', {'baseColorFactor': [0.25, 0.6, 0.2, 1]}, grass_pos, None, grass_tris)
    return glb([water, pool, bank, grass], {'water': water_picture(), 'pool': water_picture(), 'bank': bank_picture()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    if os.path.isfile(os.path.join(a.out, 'rooms', 'creek_room', 'parts', 'creek.glb')):
        print('already made:', a.out)
        return 0
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    shutil.copytree(HERE, a.out, ignore=shutil.ignore_patterns('make_example.py', '__pycache__'))
    parts = os.path.join(a.out, 'rooms', 'creek_room', 'parts')
    os.makedirs(parts, exist_ok=True)
    open(os.path.join(parts, 'creek.glb'), 'wb').write(creek())
    print('made', a.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
