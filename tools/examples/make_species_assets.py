"""Fills the example mod add-species-assets with the files it needs, on YOUR PC. Nothing of the game is stored in the repository.

  python tools/examples/make_species_assets.py <mod folder> [--disc <XD disc image>]

- models/quillfox.pkx   the Absol model of your own disc, written out under another name (the stand-in "model of its own": a mod that ships
                        its own model gives the game a pkx file in this place; this one just happens to be Absol's, so the new Pokemon,
                        which copies Eevee, visibly has a different body). Needs --disc.
- sounds/quillfox.wav   a made-up 1.2 second "yip" (a falling tone), no game sound.
- textures/faces/quillfox.png   a made-up 84 x 168 face picture (the normal face on top, the shiny one below), no game picture.
"""
import argparse, math, os, struct, sys, wave, zlib

HERE = os.path.dirname(os.path.abspath(__file__))


def png(path, w, h, pixel):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw += bytes(pixel(x, y))
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))


def face(x, y):
    shiny = y >= 84
    yy = y % 84
    d = math.hypot(x - 42, yy - 42)
    if d > 38:
        return (0, 0, 0, 0)
    base = (70, 150, 230) if not shiny else (230, 170, 60)
    ring = d > 33
    eye = math.hypot(x - 30, yy - 36) < 5 or math.hypot(x - 54, yy - 36) < 5
    if eye:
        return (20, 20, 30, 255)
    if ring:
        return (20, 20, 40, 255)
    shade = int(40 * (yy / 84.0))
    return (min(255, base[0] + shade), min(255, base[1] + shade), min(255, base[2] + shade), 255)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mod')
    ap.add_argument('--disc')
    a = ap.parse_args()
    os.makedirs(os.path.join(a.mod, 'sounds'), exist_ok=True)
    os.makedirs(os.path.join(a.mod, 'textures', 'faces'), exist_ok=True)
    os.makedirs(os.path.join(a.mod, 'models'), exist_ok=True)
    rate = 22050
    n = int(rate * 1.2)
    with wave.open(os.path.join(a.mod, 'sounds', 'quillfox.wav'), 'wb') as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        ph = 0.0
        frames = bytearray()
        for i in range(n):
            t = i / rate
            f = 900 - 500 * t / 1.2 + 60 * math.sin(2 * math.pi * 9 * t)
            ph += 2 * math.pi * f / rate
            env = min(1.0, t * 40) * math.exp(-2.2 * t)
            frames += struct.pack('<h', int(14000 * env * math.sin(ph)))
        w.writeframes(bytes(frames))
    png(os.path.join(a.mod, 'textures', 'faces', 'quillfox.png'), 84, 168, face)
    if a.disc:
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'pbr_survey'))
        import noddisc
        d = noddisc.Disc(a.disc)
        arc = d.file('pkx_absol.fsys')
        e = noddisc.fsys_entries(arc)[0]
        open(os.path.join(a.mod, 'models', 'quillfox.pkx'), 'wb').write(noddisc.extract(arc, e))
        print('wrote models/quillfox.pkx (Absol\'s model of your disc, under its own name)')
    else:
        print('no --disc: models/quillfox.pkx not written (give the mod a pkx file of your own)')
    print('done')


if __name__ == '__main__':
    main()
