"""Makes the Reading Room's own models (original: no game art): a flat-colour ramp and a textured crate, as .glb files.

  python -I make_parts.py <folder>      writes <folder>/ramp.glb and <folder>/crate.glb

Units are the game's (the hero is a ball of radius about 3.5). Triangles are counter-clockwise seen from outside (glTF's rule); y is up,
z points to the south in the game (toward you when the camera looks north), x to the east.
"""
import json
import os
import struct
import sys
import zlib


def png(w, h, pixels):
    raw = b''.join(b'\x00' + bytes(pixels[y * w * 4:(y + 1) * w * 4]) for y in range(h))

    def chunk(t, d):
        c = struct.pack('>I', len(d)) + t + d
        return c + struct.pack('>I', zlib.crc32(t + d) & 0xFFFFFFFF)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


def glb(positions, uvs, colors, indices, material, image=None):
    """one mesh, one material; image = PNG bytes or None"""
    bin_ = bytearray()
    views, accessors = [], []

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

    flat = [c for p in positions for c in p]
    attrs = {'POSITION': add(struct.pack('<%df' % len(flat), *flat), len(positions), 5126, 'VEC3', 34962,
                             [min(p[i] for p in positions) for i in range(3)], [max(p[i] for p in positions) for i in range(3)])}
    if uvs:
        f = [c for u in uvs for c in u]
        attrs['TEXCOORD_0'] = add(struct.pack('<%df' % len(f), *f), len(uvs), 5126, 'VEC2', 34962)
    if colors:
        f = [c for u in colors for c in u]
        attrs['COLOR_0'] = add(struct.pack('<%df' % len(f), *f), len(colors), 5126, 'VEC4', 34962)
    ix = add(struct.pack('<%dH' % len(indices), *indices), len(indices), 5123, 'SCALAR', 34963)
    doc = {'asset': {'version': '2.0', 'generator': 'reading room example'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': [{'attributes': attrs, 'indices': ix, 'material': 0}]}], 'materials': [material],
           'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength': 0}]}
    if image is not None:
        while len(bin_) % 4:
            bin_.append(0)
        views.append({'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(image)})
        bin_.extend(image)
        doc['images'] = [{'bufferView': len(views) - 1, 'mimeType': 'image/png'}]
        doc['textures'] = [{'source': 0, 'sampler': 0}]
        doc['samplers'] = [{'magFilter': 9729, 'minFilter': 9729, 'wrapS': 10497, 'wrapT': 10497}]
        material['pbrMetallicRoughness']['baseColorTexture'] = {'index': 0}
    while len(bin_) % 4:
        bin_.append(0)
    doc['buffers'][0]['byteLength'] = len(bin_)
    js = json.dumps(doc).encode()
    while len(js) % 4:
        js += b' '
    body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bin_), 0x004E4942) + bytes(bin_)
    return struct.pack('<4sII', b'glTF', 2, 12 + len(body)) + body


def quads_to_tris(quads):
    """quads of 4 corner indices (counter-clockwise from outside) -> triangle indices"""
    out = []
    for a, b, c, d in quads:
        out += [a, b, c, a, c, d]
    return out


def ramp():

    faces = [
        ([(-5, 4, 0), (-5, 0, 12), (5, 0, 12), (5, 4, 0)], (0.95, 0.55, 0.15, 1)),
        ([(-5, 0, 0), (-5, 4, 0), (5, 4, 0), (5, 0, 0)], (0.60, 0.30, 0.08, 1)),
        ([(-5, 0, 0), (-5, 0, 12), (-5, 4, 0), (-5, 4, 0)], (0.70, 0.35, 0.10, 1)),
        ([(5, 0, 0), (5, 4, 0), (5, 0, 12), (5, 0, 12)], (0.70, 0.35, 0.10, 1)),
        ([(-5, 0, 0), (5, 0, 0), (5, 0, 12), (-5, 0, 12)], (0.40, 0.20, 0.05, 1)),
    ]
    pos, col, idx = [], [], []
    for corners, colour in faces:
        base = len(pos)
        if corners[2] == corners[3]:
            pos += corners[:3]
            col += [colour] * 3
            idx += [base, base + 1, base + 2]
        else:
            pos += corners
            col += [colour] * 4
            idx += [base, base + 1, base + 2, base, base + 2, base + 3]
    return glb(pos, None, col, idx, {'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1]}, 'doubleSided': False})


def crate():

    w = h = 64
    px = bytearray()
    for y in range(h):
        for x in range(w):
            on = ((x // 8) + (y // 8)) % 2 == 0
            px += bytes((230, 190, 90, 255) if on else (120, 70, 30, 255))
            if x == 0 or y == 0 or x == w - 1 or y == h - 1:
                px[-4:] = bytes((40, 20, 10, 255))
    x0, x1, y0, y1, z0, z1 = -4, 4, 0, 6, -4, 4
    faces = [
        [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
        [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)],
        [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)],
        [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
        [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)],
        [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
    ]
    pos, uv, idx = [], [], []
    for f in faces:
        base = len(pos)
        pos += f
        uv += [(0, 1), (1, 1), (1, 0), (0, 0)]
        idx += [base, base + 1, base + 2, base, base + 2, base + 3]
    return glb(pos, uv, None, idx, {'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1]}, 'doubleSided': False}, png(w, h, px))


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'ramp.glb'), 'wb').write(ramp())
    open(os.path.join(out, 'crate.glb'), 'wb').write(crate())
    print('wrote', out)
